"""Pydantic schemas for Agent 7: Report Generator Agent."""

from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field

from backend.schemas.research_schema import SourceItem


class FinalReportOutput(BaseModel):
    company_name: str
    ticker: str
    research_type: str
    executive_summary: str = ""
    company_overview: str = ""
    business_model_analysis: str = ""
    financial_performance: str = ""
    news_sentiment_analysis: str = ""
    risk_assessment: str = ""
    valuation_analysis: str = ""
    portfolio_analysis: Optional[str] = None
    bullish_scenario: str = ""
    bearish_scenario: str = ""
    key_findings: List[str] = Field(default_factory=list)
    conflicting_conclusions: List[str] = Field(default_factory=list)
    research_limitations: List[str] = Field(default_factory=list)
    sources: List[SourceItem] = Field(default_factory=list)
    key_metrics_snapshot: Dict[str, Any] = Field(default_factory=dict)
    partial_report: bool = False
    generated_at: str = ""
