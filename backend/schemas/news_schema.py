"""Pydantic schemas for Agent 3: News & Sentiment Agent."""

from typing import List, Optional
from pydantic import BaseModel, Field

from backend.schemas.research_schema import SourceItem


class NewsArticleItem(BaseModel):
    headline: str
    source: str = ""
    publication_date: Optional[str] = None
    url: str = ""
    sentiment: str = "Neutral"  # Positive | Negative | Neutral
    summary: str = ""
    potential_impact: str = ""


class NewsSentimentOutput(BaseModel):
    overall_sentiment: str = "Neutral"
    positive_news: List[NewsArticleItem] = Field(default_factory=list)
    negative_news: List[NewsArticleItem] = Field(default_factory=list)
    neutral_news: List[NewsArticleItem] = Field(default_factory=list)
    important_events: List[str] = Field(default_factory=list)
    sentiment_summary: str = ""
    sources: List[SourceItem] = Field(default_factory=list)
    data_timestamp: str = ""
    limitations: List[str] = Field(default_factory=list)
