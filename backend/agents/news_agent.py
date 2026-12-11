"""Agent 3: News & Sentiment Agent — Financial News Intelligence Specialist."""

from datetime import datetime, timezone
import json
import logging
import time
from typing import Any, Dict, List, Optional, Tuple

from backend.agents.base import invoke_structured_llm, make_agent_meta
from backend.llm.llm_manager import LLMManager
from backend.schemas.news_schema import NewsSentimentOutput
from backend.schemas.research_schema import SourceItem
from backend.tools.news_tool import NewsTool

logger = logging.getLogger(__name__)

NEWS_SYSTEM_PROMPT = """You are a Financial News & Sentiment Intelligence Specialist.
Analyze ONLY the provided deduplicated recent news articles.
Responsibilities:
1. Classify each article into Positive, Negative, or Neutral sentiment based on fundamental/market relevance.
2. Extract headline, source, publication_date, url, sentiment, concise summary, and potential_impact.
3. Identify market-moving events, regulatory announcements, and industry developments in important_events.
4. Determine overall_sentiment (Positive, Negative, Mixed, or Neutral) and write a balanced sentiment_summary.
Strict Rules:
- Do not fabricate articles, headlines, dates, or URLs.
- Do not treat old news as current.
- Never claim positive news guarantees stock price appreciation."""


class NewsSentimentAgent:
    """Agent 3: Aggregates recent company news and performs LLM sentiment classification."""

    def __init__(
        self,
        llm_manager: LLMManager,
        news_tool: Optional[NewsTool] = None,
    ):
        self.llm_manager = llm_manager
        self.news_tool = news_tool or NewsTool()

    async def run(
        self,
        *,
        company_name: str,
        ticker: str,
    ) -> Tuple[Dict[str, Any], Dict[str, Any]]:
        start = time.perf_counter()
        clean_ticker = ticker.strip().upper()
        timestamp = datetime.now(timezone.utc).isoformat()

        news_payload = await self.news_tool.fetch_company_news(company_name, clean_ticker)
        articles = news_payload.get("articles") or []
        limitations: List[str] = list(news_payload.get("limitations") or [])

        raw_sources = [
            SourceItem(
                title=art.get("headline") or "News Article",
                url=art.get("url") or "",
                source_type="news",
                published_at=art.get("publication_date"),
            )
            for art in articles
            if art.get("url")
        ]

        if not articles:
            elapsed = time.perf_counter() - start
            output = NewsSentimentOutput(
                overall_sentiment="Neutral",
                sentiment_summary=f"No recent verified news articles were retrieved for {company_name} ({clean_ticker}).",
                sources=raw_sources,
                data_timestamp=timestamp,
                limitations=limitations,
            ).model_dump()
            return (
                output,
                make_agent_meta(status="Completed", execution_time=elapsed),
            )

        llm_input = {
            "company_name": company_name,
            "ticker": clean_ticker,
            "current_utc_time": timestamp,
            "articles": articles,
        }

        try:
            structured, llm_meta = await invoke_structured_llm(
                llm_manager=self.llm_manager,
                system_prompt=NEWS_SYSTEM_PROMPT,
                user_prompt=json.dumps(llm_input, default=str),
                schema_cls=NewsSentimentOutput,
                temperature=0.15,
                max_tokens=2400,
            )
            structured.data_timestamp = timestamp
            if not structured.sources:
                structured.sources = raw_sources
            for lim in limitations:
                if lim not in structured.limitations:
                    structured.limitations.append(lim)

            elapsed = time.perf_counter() - start
            return (
                structured.model_dump(),
                make_agent_meta(status="Completed", execution_time=elapsed, llm_meta=llm_meta),
            )
        except Exception as exc:
            elapsed = time.perf_counter() - start
            logger.error("NewsSentimentAgent LLM step failed for %s: %s", clean_ticker, exc)
            limitations.append(f"LLM sentiment classification failed ({type(exc).__name__}).")
            partial = NewsSentimentOutput(
                overall_sentiment="Neutral",
                sentiment_summary="Automated sentiment classification failed; raw article sources preserved.",
                sources=raw_sources,
                data_timestamp=timestamp,
                limitations=limitations,
            ).model_dump()
            return (
                partial,
                make_agent_meta(status="Failed", execution_time=elapsed, error=str(exc)),
            )
