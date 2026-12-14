"""Pydantic schemas for Agent 3: News & Sentiment Agent with strict validation."""

from typing import List, Literal, Optional
from pydantic import BaseModel, ConfigDict, Field

from backend.schemas.research_schema import SourceItem

SentimentLiteral = Literal["Positive", "Negative", "Neutral"]
OverallSentimentLiteral = Literal["Positive", "Negative", "Mixed", "Neutral", "Unavailable"]
NewsAnalysisStatusLiteral = Literal["success", "partial", "security_warning", "failed", "unavailable"]


class NewsArticleItem(BaseModel):
    model_config = ConfigDict(extra="forbid")

    headline: str = Field(..., min_length=1, max_length=500)
    source: str = Field(default="", max_length=200)
    publication_date: Optional[str] = None
    url: str = Field(default="", max_length=600)
    sentiment: SentimentLiteral
    summary: str = Field(..., max_length=1500)
    potential_impact: str = Field(..., max_length=1000)
    evidence: List[str] = Field(default_factory=list)
    untrusted_source: bool = True
    suspicious_content: bool = False
    security_note: Optional[str] = None


class NewsSentimentOutput(BaseModel):
    model_config = ConfigDict(extra="forbid")

    overall_sentiment: OverallSentimentLiteral
    analysis_status: NewsAnalysisStatusLiteral = "success"
    positive_news: List[NewsArticleItem] = Field(default_factory=list)
    negative_news: List[NewsArticleItem] = Field(default_factory=list)
    neutral_news: List[NewsArticleItem] = Field(default_factory=list)
    important_events: List[str] = Field(default_factory=list)
    sentiment_summary: str = Field(..., min_length=1, max_length=3000)
    sources: List[SourceItem] = Field(default_factory=list)
    data_timestamp: str = ""
    limitations: List[str] = Field(default_factory=list)
    security_warnings: List[str] = Field(default_factory=list)
    suspicious_headlines_detected: int = 0
    preserved_headlines: List[str] = Field(default_factory=list)
