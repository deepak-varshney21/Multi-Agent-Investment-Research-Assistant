"""Pydantic schemas for Agent 1: Research Agent."""

from typing import List, Optional
from pydantic import BaseModel, Field


class SourceItem(BaseModel):
    title: str = Field(default="Source")
    url: str = Field(default="")
    source_type: str = Field(default="web")
    published_at: Optional[str] = Field(default=None)


class ResearchAgentOutput(BaseModel):
    company_name: str
    ticker: str
    business_overview: str = ""
    business_model: str = ""
    products: List[str] = Field(default_factory=list)
    revenue_segments: List[str] = Field(default_factory=list)
    industry: str = ""
    competitors: List[str] = Field(default_factory=list)
    competitive_advantages: List[str] = Field(default_factory=list)
    growth_opportunities: List[str] = Field(default_factory=list)
    recent_developments: List[str] = Field(default_factory=list)
    sources: List[SourceItem] = Field(default_factory=list)
    data_timestamp: str = ""
    limitations: List[str] = Field(default_factory=list)
