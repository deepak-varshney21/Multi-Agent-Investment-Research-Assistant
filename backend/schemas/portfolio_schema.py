"""Pydantic schemas for Agent 6: Portfolio Analyst Agent."""

from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field


class PortfolioHoldingInput(BaseModel):
    ticker: str = Field(..., min_length=1, max_length=15)
    quantity: float = Field(..., gt=0)
    average_price: float = Field(..., gt=0)


class PortfolioHoldingAnalysis(BaseModel):
    ticker: str
    company_name: str = ""
    sector: str = "Unknown"
    quantity: float
    average_price: float
    current_price: Optional[float] = None
    market_value: Optional[float] = None
    weight_pct: Optional[float] = None
    unrealized_return_pct: Optional[float] = None


class PortfolioAnalysisOutput(BaseModel):
    available: bool = False
    status_message: str = "Portfolio holdings were not provided; portfolio analysis skipped."
    total_value: Optional[float] = None
    total_cost_basis: Optional[float] = None
    total_return_pct: Optional[float] = None
    asset_allocation: Dict[str, float] = Field(default_factory=dict)
    sector_concentration: Dict[str, float] = Field(default_factory=dict)
    annualized_return_pct: Optional[float] = None
    annualized_volatility_pct: Optional[float] = None
    sharpe_ratio: Optional[float] = None
    correlation_matrix: Dict[str, Dict[str, float]] = Field(default_factory=dict)
    diversification_issues: List[str] = Field(default_factory=list)
    concentration_risks: List[str] = Field(default_factory=list)
    holdings: List[PortfolioHoldingAnalysis] = Field(default_factory=list)
    data_timestamp: str = ""
    limitations: List[str] = Field(default_factory=list)
