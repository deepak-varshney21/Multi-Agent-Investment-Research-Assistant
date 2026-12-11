"""Pydantic schemas for Agent 2: Financial Analyst Agent."""

from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field


class FinancialAnalystOutput(BaseModel):
    revenue: Dict[str, Optional[float]] = Field(default_factory=dict)
    net_income: Dict[str, Optional[float]] = Field(default_factory=dict)
    eps: Dict[str, Optional[float]] = Field(default_factory=dict)
    revenue_growth: Optional[float] = None
    net_profit_growth: Optional[float] = None
    profit_margin: Optional[float] = None
    roe: Optional[float] = None
    roa: Optional[float] = None
    debt_to_equity: Optional[float] = None
    cash_flow_analysis: Dict[str, Any] = Field(default_factory=dict)
    balance_sheet_summary: Dict[str, Any] = Field(default_factory=dict)
    financial_health: str = "Insufficient Data"
    key_findings: List[str] = Field(default_factory=list)
    data_period: str = ""
    currency: str = "USD"
    data_timestamp: str = ""
    limitations: List[str] = Field(default_factory=list)
