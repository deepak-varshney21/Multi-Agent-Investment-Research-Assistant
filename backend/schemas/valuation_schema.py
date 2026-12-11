"""Pydantic schemas for Agent 5: Valuation Agent."""

from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field


class ValuationOutput(BaseModel):
    current_price: Optional[float] = None
    pe_ratio: Optional[float] = None
    pb_ratio: Optional[float] = None
    ev_ebitda: Optional[float] = None
    dcf_intrinsic_value: Optional[float] = None
    implied_upside_pct: Optional[float] = None
    valuation_status: str = "Unavailable"
    assumptions: Dict[str, Any] = Field(default_factory=dict)
    sensitivity_analysis: Dict[str, Any] = Field(default_factory=dict)
    peer_comparison: List[Dict[str, Any]] = Field(default_factory=list)
    bullish_scenario: str = ""
    bearish_scenario: str = ""
    currency: str = "USD"
    data_timestamp: str = ""
    limitations: List[str] = Field(default_factory=list)
