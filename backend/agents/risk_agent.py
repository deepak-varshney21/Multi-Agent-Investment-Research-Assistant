"""Agent 4: Risk Analyst Agent — Evidence-Grounded 8-Category Risk Audit."""

from datetime import datetime, timezone
import json
import logging
import time
from typing import Any, Dict, List, Tuple

from backend.agents.base import invoke_structured_llm, make_agent_meta
from backend.llm.llm_manager import LLMManager
from backend.schemas.risk_schema import RiskAnalystOutput

logger = logging.getLogger(__name__)

RISK_SYSTEM_PROMPT = """You are an Institutional Investment Risk Analyst.
Synthesize risks strictly from the supplied Research, Financial, and News Agent findings.
Evaluate across applicable categories:
- Financial Risk
- Market Risk
- Business Risk
- Competitive Risk
- Regulatory Risk
- Geopolitical Risk
- Operational Risk
- Valuation Risk

Severity levels MUST be one of: Low, Medium, High, Critical.
Confidence status MUST be one of: confirmed, potential.
Strict Rules:
- Do NOT generate generic boilerplate risks without supporting evidence from the inputs.
- Cite concrete evidence strings and source URLs/references from the provided findings.
- Clearly distinguish confirmed risks (evidenced in current filings/news/ratios) from potential risks.
- Highlight key uncertainties and data limitations."""


class RiskAnalystAgent:
    """Agent 4: Evaluates multi-dimensional company risks grounded in upstream findings."""

    def __init__(self, llm_manager: LLMManager):
        self.llm_manager = llm_manager

    async def run(
        self,
        *,
        company_name: str,
        ticker: str,
        research_findings: Dict[str, Any],
        financial_findings: Dict[str, Any],
        news_findings: Dict[str, Any],
    ) -> Tuple[Dict[str, Any], Dict[str, Any]]:
        start = time.perf_counter()
        timestamp = datetime.now(timezone.utc).isoformat()

        research_compact = {
            "business_overview": str(research_findings.get("business_overview") or "")[:600],
            "business_model": str(research_findings.get("business_model") or "")[:400],
            "industry": research_findings.get("industry"),
            "competitors": (research_findings.get("competitors") or [])[:5],
            "recent_developments": (research_findings.get("recent_developments") or [])[:4],
            "source_urls": [
                s.get("url")
                for s in (research_findings.get("sources") or [])[:4]
                if isinstance(s, dict) and s.get("url")
            ],
        }

        context = {
            "company_name": company_name,
            "ticker": ticker,
            "research_findings": research_compact,
            "financial_findings": {
                k: financial_findings.get(k)
                for k in (
                    "financial_health",
                    "revenue_growth",
                    "profit_margin",
                    "roe",
                    "debt_to_equity",
                    "limitations",
                )
            }
            | {"key_findings": (financial_findings.get("key_findings") or [])[:4]},
            "news_findings": {
                "overall_sentiment": news_findings.get("overall_sentiment"),
                "analysis_status": news_findings.get("analysis_status"),
                "sentiment_summary": str(news_findings.get("sentiment_summary") or "")[:400],
                "negative_news": [
                    {
                        "headline": item.get("headline"),
                        "summary": str(item.get("summary") or "")[:180],
                        "url": item.get("url"),
                    }
                    for item in (news_findings.get("negative_news") or [])[:4]
                    if isinstance(item, dict)
                ],
                "important_events": (news_findings.get("important_events") or [])[:4],
                "security_warnings": (news_findings.get("security_warnings") or [])[:3],
                "limitations": (news_findings.get("limitations") or [])[:3],
            },
        }

        try:
            structured, llm_meta = await invoke_structured_llm(
                llm_manager=self.llm_manager,
                system_prompt=RISK_SYSTEM_PROMPT,
                user_prompt=json.dumps(context, default=str),
                schema_cls=RiskAnalystOutput,
                temperature=0.2,
                max_tokens=1400,
            )
            structured.data_timestamp = timestamp
            elapsed = time.perf_counter() - start
            return (
                structured.model_dump(),
                make_agent_meta(status="Completed", execution_time=elapsed, llm_meta=llm_meta),
            )
        except Exception as exc:
            elapsed = time.perf_counter() - start
            logger.error("RiskAnalystAgent failed for %s: %s", ticker, exc)
            partial = RiskAnalystOutput(
                overall_risk_level="Medium",
                risk_summary="Risk Analyst Agent failed to synthesize structured risk matrix.",
                uncertainties=[f"Agent execution failed: {type(exc).__name__}"],
                data_timestamp=timestamp,
                limitations=[str(exc)],
            ).model_dump()
            return (
                partial,
                make_agent_meta(status="Failed", execution_time=elapsed, error=str(exc)),
            )
