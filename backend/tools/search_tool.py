"""Tavily Search API & Company Website Search Tool (Async)."""

from datetime import datetime, timezone
import logging
from typing import Any, Dict, List, Optional
from urllib.parse import urlparse

import httpx

from backend.core.config import Settings, get_settings

logger = logging.getLogger(__name__)

TAVILY_SEARCH_URL = "https://api.tavily.com/search"


class TavilySearchTool:
    """Async wrapper for Tavily web & company website search."""

    def __init__(self, settings: Optional[Settings] = None, timeout: float = 12.0):
        self.settings = settings or get_settings()
        self.timeout = timeout

    @property
    def is_configured(self) -> bool:
        return self.settings.has_valid_key("TAVILY_API_KEY")

    async def search(
        self,
        query: str,
        *,
        max_results: int = 6,
        topic: str = "general",
        days: Optional[int] = None,
        include_domains: Optional[List[str]] = None,
    ) -> Dict[str, Any]:
        """Run an async Tavily search returning normalized results or an explicit error."""
        timestamp = datetime.now(timezone.utc).isoformat()
        if not self.is_configured or self.settings.TAVILY_API_KEY is None:
            return {
                "results": [],
                "error": "TAVILY_API_KEY is not configured.",
                "timestamp": timestamp,
            }

        payload: Dict[str, Any] = {
            "api_key": self.settings.TAVILY_API_KEY.get_secret_value(),
            "query": query,
            "max_results": max_results,
            "topic": topic,
            "search_depth": "basic",
            "include_answer": False,
        }
        if days is not None:
            payload["days"] = days
        if include_domains:
            payload["include_domains"] = include_domains

        try:
            async with httpx.AsyncClient(timeout=self.timeout) as client:
                response = await client.post(TAVILY_SEARCH_URL, json=payload)

            if response.status_code == 429:
                return {
                    "results": [],
                    "error": "Tavily API rate limit reached.",
                    "timestamp": timestamp,
                }
            if response.status_code != 200:
                return {
                    "results": [],
                    "error": f"Tavily API returned HTTP {response.status_code}.",
                    "timestamp": timestamp,
                }

            data = response.json()
            raw_results = data.get("results") or []
            normalized = [
                {
                    "title": str(item.get("title") or "Web Source").strip(),
                    "url": str(item.get("url") or "").strip(),
                    "content": str(item.get("content") or "").strip(),
                    "published_date": item.get("published_date"),
                    "score": item.get("score"),
                }
                for item in raw_results
                if item.get("url")
            ]
            return {
                "results": normalized,
                "error": None,
                "timestamp": timestamp,
            }
        except httpx.TimeoutException:
            return {
                "results": [],
                "error": "Tavily search request timed out.",
                "timestamp": timestamp,
            }
        except Exception:
            logger.warning("Tavily search failed for query='%s'", query)
            return {
                "results": [],
                "error": "Tavily search is currently unavailable.",
                "timestamp": timestamp,
            }

    async def search_company_website(
        self,
        company_name: str,
        website_url: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Search official company investor relations / corporate website if domain is known."""
        domains: Optional[List[str]] = None
        if website_url:
            parsed = urlparse(website_url)
            domain = parsed.netloc.replace("www.", "").strip()
            if domain:
                domains = [domain]

        query = f"{company_name} business segments products investor relations"
        return await self.search(
            query,
            max_results=4,
            topic="general",
            include_domains=domains,
        )
