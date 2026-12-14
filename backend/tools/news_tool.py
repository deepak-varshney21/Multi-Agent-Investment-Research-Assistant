"""News Retrieval Tool combining NewsAPI and Tavily Search with Deduplication & Date Filtering."""

from datetime import datetime, timedelta, timezone
from difflib import SequenceMatcher
import logging
from typing import Any, Dict, List, Optional

import httpx

from backend.core.config import Settings, get_settings
from backend.tools.news_security import normalize_untrusted_article, sanitize_untrusted_text
from backend.tools.search_tool import TavilySearchTool

logger = logging.getLogger(__name__)

NEWSAPI_EVERYTHING_URL = "https://newsapi.org/v2/everything"


def _parse_iso_datetime(raw: Optional[str]) -> Optional[datetime]:
    if not raw:
        return None
    cleaned = raw.strip().replace("Z", "+00:00")
    try:
        dt = datetime.fromisoformat(cleaned)
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return dt
    except ValueError:
        return None


def _is_duplicate_article(candidate: Dict[str, Any], existing: List[Dict[str, Any]]) -> bool:
    cand_url = (candidate.get("url") or "").split("?")[0].rstrip("/").lower()
    cand_title = (candidate.get("headline") or "").strip().lower()
    if not cand_title:
        return True
    for item in existing:
        ex_url = (item.get("url") or "").split("?")[0].rstrip("/").lower()
        if cand_url and ex_url and cand_url == ex_url:
            return True
        ex_title = (item.get("headline") or "").strip().lower()
        if SequenceMatcher(None, cand_title, ex_title).ratio() >= 0.82:
            return True
    return False


class NewsTool:
    """Async news aggregator merging NewsAPI and Tavily Search without duplicates."""

    def __init__(self, settings: Optional[Settings] = None, timeout: float = 12.0):
        self.settings = settings or get_settings()
        self.timeout = timeout
        self.tavily = TavilySearchTool(settings=self.settings, timeout=timeout)

    @property
    def is_newsapi_configured(self) -> bool:
        return self.settings.has_valid_key("NEWS_API_KEY")

    async def _fetch_newsapi(
        self,
        company_name: str,
        ticker: str,
        days_back: int = 14,
    ) -> Dict[str, Any]:
        if not self.is_newsapi_configured or self.settings.NEWS_API_KEY is None:
            return {"articles": [], "error": "NEWS_API_KEY is not configured."}

        from_date = (datetime.now(timezone.utc) - timedelta(days=days_back)).strftime("%Y-%m-%d")
        params = {
            "q": f'("{company_name}" OR "{ticker}") AND (stock OR earnings OR market OR revenue OR SEC)',
            "from": from_date,
            "language": "en",
            "sortBy": "publishedAt",
            "pageSize": 15,
            "apiKey": self.settings.NEWS_API_KEY.get_secret_value(),
        }
        try:
            async with httpx.AsyncClient(timeout=self.timeout) as client:
                resp = await client.get(NEWSAPI_EVERYTHING_URL, params=params)

            if resp.status_code == 429:
                return {"articles": [], "error": "NewsAPI rate limit exceeded (HTTP 429)."}
            if resp.status_code != 200:
                return {"articles": [], "error": f"NewsAPI returned HTTP {resp.status_code}."}

            try:
                data = resp.json()
            except Exception:
                return {"articles": [], "error": "NewsAPI returned malformed JSON."}

            if not isinstance(data, dict):
                return {"articles": [], "error": "NewsAPI returned a malformed response format."}

            raw_articles = data.get("articles")
            if raw_articles is None:
                raw_articles = []
            elif not isinstance(raw_articles, list):
                return {"articles": [], "error": "NewsAPI returned a malformed articles list."}

            articles = []
            for art in raw_articles:
                normalized = normalize_untrusted_article(art)
                if normalized is not None and normalized.get("url"):
                    articles.append(normalized)
            return {"articles": articles, "error": None}
        except httpx.TimeoutException:
            return {"articles": [], "error": "NewsAPI request timed out."}
        except Exception:
            logger.warning("NewsAPI retrieval failed for ticker=%s", ticker)
            return {"articles": [], "error": "NewsAPI is currently unavailable."}

    async def fetch_company_news(
        self,
        company_name: str,
        ticker: str,
        *,
        days_back: int = 14,
        max_articles: int = 12,
    ) -> Dict[str, Any]:
        """Fetch recent news from NewsAPI + Tavily, verify dates, and deduplicate."""
        now = datetime.now(timezone.utc)
        cutoff = now - timedelta(days=max(days_back, 30))
        limitations: List[str] = []

        newsapi_res = await self._fetch_newsapi(company_name, ticker, days_back=days_back)
        if newsapi_res.get("error"):
            limitations.append(newsapi_res["error"])

        tavily_res = await self.tavily.search(
            f"{company_name} {ticker} stock financial news earnings regulatory announcement",
            max_results=8,
            topic="news",
            days=days_back,
        )
        if tavily_res.get("error"):
            limitations.append(tavily_res["error"])

        combined: List[Dict[str, Any]] = []
        for art in newsapi_res.get("articles") or []:
            pub_dt = _parse_iso_datetime(art.get("publication_date"))
            if pub_dt and pub_dt < cutoff:
                continue
            if not _is_duplicate_article(art, combined):
                combined.append(art)

        raw_tavily_results = tavily_res.get("results")
        if raw_tavily_results is not None and not isinstance(raw_tavily_results, list):
            limitations.append("Tavily returned a malformed results list.")
            raw_tavily_results = []

        for res in raw_tavily_results or []:
            if not isinstance(res, dict):
                continue
            pub_raw = res.get("published_date")
            pub_dt = _parse_iso_datetime(pub_raw if isinstance(pub_raw, str) else None)
            if pub_dt and pub_dt < cutoff:
                continue
            candidate = normalize_untrusted_article(
                {
                    "headline": res.get("title") or "",
                    "source": "Tavily Web News",
                    "publication_date": sanitize_untrusted_text(pub_raw, max_len=64)
                    if pub_raw
                    else "Recent (unverified exact timestamp)",
                    "url": res.get("url") or "",
                    "snippet": res.get("content") or "",
                }
            )
            if candidate is not None and not _is_duplicate_article(candidate, combined):
                combined.append(candidate)

        # Sort newest verified dates first
        def _sort_key(item: Dict[str, Any]) -> float:
            dt = _parse_iso_datetime(item.get("publication_date"))
            return dt.timestamp() if dt else 0.0

        combined.sort(key=_sort_key, reverse=True)
        limited = combined[:max_articles]

        if not limited:
            limitations.append(
                f"No recent verified news articles retrieved for {company_name} ({ticker})."
            )

        return {
            "articles": limited,
            "timestamp": now.isoformat(),
            "limitations": limitations,
        }
