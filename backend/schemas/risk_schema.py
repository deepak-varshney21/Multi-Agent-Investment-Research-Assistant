"""Pydantic schemas for Agent 4: Risk Analyst Agent."""

from typing import List
from pydantic import BaseModel, Field


class RiskItem(BaseModel):
    risk_type: str  # Financial, Market, Business, Competitive, Regulatory, Geopolitical, Operational, Valuation
    severity: str   # Low | Medium | High | Critical
    confidence_status: str = "potential"  # confirmed | potential
    description: str
    evidence: List[str] = Field(default_factory=list)
    potential_impact: str = ""
    source: List[str] = Field(default_factory=list)


class RiskAnalystOutput(BaseModel):
    overall_risk_level: str = "Medium"
    risk_summary: str = ""
    risks: List[RiskItem] = Field(default_factory=list)
    uncertainties: List[str] = Field(default_factory=list)
    data_timestamp: str = ""
    limitations: List[str] = Field(default_factory=list)
