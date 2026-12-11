"""API Request and Response Schemas for Multi-Agent Research & Agent Monitoring."""

from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field, field_validator

from backend.schemas.portfolio_schema import PortfolioHoldingInput


class ResearchStartRequest(BaseModel):
    company_name: str = Field(..., min_length=1, max_length=200)
    ticker: str = Field(..., min_length=1, max_length=15)
    exchange: str = Field(default="NASDAQ", max_length=32)
    research_type: str = Field(default="complete_analysis")
    portfolio_holdings: List[PortfolioHoldingInput] = Field(default_factory=list)

    @field_validator("ticker")
    @classmethod
    def normalize_ticker(cls, value: str) -> str:
        cleaned = value.strip().upper()
        if not cleaned or not all(c.isalnum() or c in ".-" for c in cleaned):
            raise ValueError("Ticker must contain only alphanumeric characters, dots, or hyphens.")
        return cleaned

    @field_validator("company_name")
    @classmethod
    def normalize_company_name(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Company name must not be blank.")
        return cleaned


class ResearchStartResponse(BaseModel):
    research_id: str
    company_name: str
    ticker: str
    exchange: str = "NASDAQ"
    research_type: str
    status: str
    created_at: str
    message: str
    duplicate_reused: bool = False


class AgentStatusItem(BaseModel):
    id: str
    step_order: int
    name: str
    role: str
    description: str
    status: str  # Idle | Running | Completed | Failed | Skipped
    execution_time: float = 0.0
    llm_provider: Optional[str] = None
    model: Optional[str] = None
    fallback_used: bool = False
    tokens_used: Optional[int] = None
    last_activity: str = ""
    error: Optional[str] = None
    output: Optional[Dict[str, Any]] = None


class AgentsStatusResponse(BaseModel):
    research_id: Optional[str] = None
    company_name: Optional[str] = None
    ticker: Optional[str] = None
    workflow_status: str
    progress_pct: int
    agents: List[AgentStatusItem]


class AgentLogEntry(BaseModel):
    timestamp: str
    agent: str
    level: str
    message: str


class AgentsLogsResponse(BaseModel):
    research_id: Optional[str] = None
    logs: List[AgentLogEntry]


class ResearchRunStatusResponse(BaseModel):
    research_id: str
    company_name: str
    ticker: str
    research_type: str
    status: str
    progress_pct: int
    created_at: str
    completed_at: Optional[str] = None
    agents: List[AgentStatusItem]
    research_findings: Optional[Dict[str, Any]] = None
    financial_findings: Optional[Dict[str, Any]] = None
    news_findings: Optional[Dict[str, Any]] = None
    risk_findings: Optional[Dict[str, Any]] = None
    valuation_findings: Optional[Dict[str, Any]] = None
    portfolio_findings: Optional[Dict[str, Any]] = None
    final_report: Optional[Dict[str, Any]] = None
    errors: Dict[str, str] = Field(default_factory=dict)
