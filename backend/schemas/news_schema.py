"""Pydantic schemas for Agent 3: News & Sentiment Agent with strict validation."""

from typing import Any, Dict, List, Literal, Optional
from pydantic import BaseModel, ConfigDict, Field, field_validator

from backend.schemas.research_schema import SourceItem

SentimentLiteral = Literal["Positive", "Negative", "Neutral"]
OverallSentimentLiteral = Literal["Positive", "Negative", "Mixed", "Neutral", "Unavailable"]
NewsAnalysisStatusLiteral = Literal["success", "partial", "security_warning", "failed", "unavailable"]

_SENTIMENT_CASE_MAP = {
    "positive": "Positive",
    "negative": "Negative",
    "neutral": "Neutral",
}
_OVERALL_CASE_MAP = {
    "positive": "Positive",
    "negative": "Negative",
    "mixed": "Mixed",
    "neutral": "Neutral",
    "unavailable": "Unavailable",
}


class NewsArticleItem(BaseModel):
    model_config = ConfigDict(extra="forbid")

    headline: str = Field(..., min_length=1, max_length=500)
    source: str = Field(default="", max_length=200)
    publication_date: Optional[str] = None
    url: str = Field(default="", max_length=600)
    sentiment: SentimentLiteral
    summary: str = Field(..., max_length=1500)
    potential_impact: str = Field(default="", max_length=1000)
    evidence: List[str] = Field(default_factory=list)
    untrusted_source: bool = True
    suspicious_content: bool = False
    security_note: Optional[str] = None

    @field_validator("source", "url", "potential_impact", mode="before")
    @classmethod
    def _coerce_null_optional_strings(cls, value: Any) -> Any:
        if value is None:
            return ""
        return value

    @field_validator("sentiment", mode="before")
    @classmethod
    def _normalize_sentiment_case(cls, value: Any) -> Any:
        if isinstance(value, str):
            mapped = _SENTIMENT_CASE_MAP.get(value.strip().lower())
            if mapped:
                return mapped
        return value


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

    @field_validator("overall_sentiment", mode="before")
    @classmethod
    def _normalize_overall_case(cls, value: Any) -> Any:
        if isinstance(value, str):
            mapped = _OVERALL_CASE_MAP.get(value.strip().lower())
            if mapped:
                return mapped
        return value

    @classmethod
    def llm_prompt_schema(cls) -> Dict[str, Any]:
        """
        Return a compact JSON Schema for LLM prompting that omits Python-computed
        telemetry fields (sources, preserved_headlines, security flags, timestamps),
        preventing token waste and mid-JSON truncation while preserving NewsSentimentOutput title.
        """
        full = cls.model_json_schema()
        omitted_top = {
            "analysis_status",
            "sources",
            "data_timestamp",
            "limitations",
            "security_warnings",
            "suspicious_headlines_detected",
            "preserved_headlines",
        }
        props = {k: v for k, v in (full.get("properties") or {}).items() if k not in omitted_top}
        required = [r for r in (full.get("required") or []) if r not in omitted_top]
        defs = dict(full.get("$defs") or {})
        defs.pop("SourceItem", None)
        if "NewsArticleItem" in defs:
            art = dict(defs["NewsArticleItem"])
            omitted_art = {"untrusted_source", "suspicious_content", "security_note", "evidence", "url", "publication_date"}
            art["properties"] = {
                k: v for k, v in (art.get("properties") or {}).items() if k not in omitted_art
            }
            art["required"] = [r for r in (art.get("required") or []) if r not in omitted_art]
            defs["NewsArticleItem"] = art
        compact = {
            "title": full.get("title", "NewsSentimentOutput"),
            "type": "object",
            "properties": props,
            "required": required,
            "additionalProperties": False,
        }
        if defs:
            compact["$defs"] = defs
        return compact
