"""Agent 1: Research Agent — Company Research Specialist."""

from datetime import datetime, timezone
import json
import logging
import time
from typing import Any, Dict, List, Optional, Tuple

from backend.agents.base import invoke_structured_llm, make_agent_meta
from backend.llm.llm_manager import LLMManager
from backend.schemas.research_schema import ResearchAgentOutput, SourceItem
from backend.tools.company_info_tool import CompanyInfoTool
from backend.tools.search_tool import TavilySearchTool

logger = logging.getLogger(__name__)

RESEARCH_SYSTEM_PROMPT = """You are the Company Research Specialist at an institutional investment research desk.
Analyze ONLY the verified facts provided in the Yahoo Finance company profile and Tavily search results.
Responsibilities:
1. Summarize company overview and business model.
2. Identify core products, services, and revenue-generating segments.
3. Describe the industry context and identify primary competitors.
4. Highlight competitive advantages, growth opportunities, and recent developments.
Strict Rules:
- Never fabricate facts, products, competitors, or URLs not supported by the supplied context.
- Preserve exact source URLs in the sources array.
- Clearly note missing information in limitations."""


class ResearchAgent:
    """Agent 1: Collects and synthesizes company overview, business model, and competitive landscape."""

    def __init__(
        self,
        llm_manager: LLMManager,
        search_tool: Optional[TavilySearchTool] = None,
        company_info_tool: Optional[CompanyInfoTool] = None,
    ):
        self.llm_manager = llm_manager
        self.search_tool = search_tool or TavilySearchTool()
        self.company_info_tool = company_info_tool or CompanyInfoTool()

    async def run(
        self,
        *,
        company_name: str,
        ticker: str,
    ) -> Tuple[Dict[str, Any], Dict[str, Any], Dict[str, Any]]:
        """
        Execute Research Agent.
        Returns: (research_output_dict, company_info_raw_dict, agent_meta_dict)
        """
        start = time.perf_counter()
        clean_ticker = ticker.strip().upper()
        timestamp = datetime.now(timezone.utc).isoformat()
        limitations: List[str] = []

        company_info = await self.company_info_tool.get_company_info(clean_ticker)
        if not company_info.get("is_valid"):
            limitations.append(company_info.get("error") or f"Invalid or unknown ticker '{clean_ticker}'.")

        resolved_name = company_info.get("company_name") or company_name.strip() or clean_ticker
        website = company_info.get("website") or ""

        # Execute web & company website searches concurrently
        general_search = await self.search_tool.search(
            f"{resolved_name} {clean_ticker} business model competitors revenue segments growth",
            max_results=6,
        )
        if general_search.get("error"):
            limitations.append(general_search["error"])

        website_search = await self.search_tool.search_company_website(
            resolved_name,
            website_url=website or None,
        )
        if website_search.get("error") and website_search["error"] != general_search.get("error"):
            limitations.append(website_search["error"])

        raw_sources: List[SourceItem] = []
        if company_info.get("is_valid") and company_info.get("source_url"):
            raw_sources.append(
                SourceItem(
                    title=f"Yahoo Finance Profile — {clean_ticker}",
                    url=company_info["source_url"],
                    source_type="market_data",
                    published_at=company_info.get("timestamp"),
                )
            )
        seen_urls = {s.url for s in raw_sources}
        for res in (general_search.get("results") or []) + (website_search.get("results") or []):
            url = res.get("url") or ""
            if url and url not in seen_urls:
                seen_urls.add(url)
                raw_sources.append(
                    SourceItem(
                        title=res.get("title") or "Web Reference",
                        url=url,
                        source_type="web_search",
                        published_at=res.get("published_date"),
                    )
                )

        # If ticker is invalid AND no web results were found, fail gracefully without calling LLM
        if not company_info.get("is_valid") and not (general_search.get("results") or []):
            elapsed = time.perf_counter() - start
            fallback_output = ResearchAgentOutput(
                company_name=resolved_name,
                ticker=clean_ticker,
                business_overview=f"Unable to retrieve verified company data for ticker '{clean_ticker}'.",
                sources=raw_sources,
                data_timestamp=timestamp,
                limitations=limitations,
            ).model_dump()
            return (
                fallback_output,
                company_info,
                make_agent_meta(
                    status="Failed",
                    execution_time=elapsed,
                    error=company_info.get("error") or "Company profile unavailable.",
                ),
            )

        context_payload = {
            "requested_company_name": company_name,
            "ticker": clean_ticker,
            "yfinance_profile": {
                k: company_info.get(k)
                for k in (
                    "company_name",
                    "sector",
                    "industry",
                    "country",
                    "website",
                    "exchange",
                    "employees",
                    "business_summary",
                )
            }
            if company_info.get("is_valid")
            else {"error": company_info.get("error")},
            "tavily_search_results": general_search.get("results") or [],
            "company_website_results": website_search.get("results") or [],
            "collected_sources": [s.model_dump() for s in raw_sources],
        }

        try:
            structured, llm_meta = await invoke_structured_llm(
                llm_manager=self.llm_manager,
                system_prompt=RESEARCH_SYSTEM_PROMPT,
                user_prompt=json.dumps(context_payload, default=str),
                schema_cls=ResearchAgentOutput,
                temperature=0.2,
                max_tokens=2200,
            )
            structured.company_name = structured.company_name or resolved_name
            structured.ticker = clean_ticker
            structured.data_timestamp = timestamp
            if raw_sources and not structured.sources:
                structured.sources = raw_sources
            else:
                # Ensure collected verified sources are preserved
                existing_urls = {s.url for s in structured.sources}
                for src in raw_sources:
                    if src.url not in existing_urls:
                        structured.sources.append(src)
            for lim in limitations:
                if lim not in structured.limitations:
                    structured.limitations.append(lim)

            elapsed = time.perf_counter() - start
            return (
                structured.model_dump(),
                company_info,
                make_agent_meta(status="Completed", execution_time=elapsed, llm_meta=llm_meta),
            )
        except Exception as exc:
            elapsed = time.perf_counter() - start
            logger.error("ResearchAgent LLM step failed for %s: %s", clean_ticker, exc)
            limitations.append(f"LLM synthesis failed; returning raw retrieved summary ({type(exc).__name__}).")
            partial = ResearchAgentOutput(
                company_name=resolved_name,
                ticker=clean_ticker,
                business_overview=company_info.get("business_summary") or "",
                industry=company_info.get("industry") or "",
                sources=raw_sources,
                data_timestamp=timestamp,
                limitations=limitations,
            ).model_dump()
            return (
                partial,
                company_info,
                make_agent_meta(status="Failed", execution_time=elapsed, error=str(exc)),
            )
