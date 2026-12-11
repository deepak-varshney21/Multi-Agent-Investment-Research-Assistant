"""
Shared LangGraph ResearchState Definition.

Uses Annotated reducers so parallel branches (Financial Analyst & News Agent)
merge telemetry, errors, and source metadata cleanly without overwriting each other.
"""

from operator import add
from typing import Annotated, Any, Dict, List, Optional, TypedDict


def _merge_dicts(left: Optional[Dict[str, Any]], right: Optional[Dict[str, Any]]) -> Dict[str, Any]:
    merged = dict(left or {})
    if right:
        merged.update(right)
    return merged


class ResearchState(TypedDict, total=False):
    research_id: str
    company_name: str
    ticker: str
    research_type: str
    portfolio_holdings: List[Dict[str, Any]]

    # Raw shared profile retrieved by Research Agent
    company_info_raw: Dict[str, Any]

    # Individual agent outputs
    research_findings: Dict[str, Any]
    financial_findings: Dict[str, Any]
    news_findings: Dict[str, Any]
    risk_findings: Dict[str, Any]
    valuation_findings: Dict[str, Any]
    portfolio_findings: Dict[str, Any]
    final_report: Dict[str, Any]

    # Execution tracking & observability (reducer-safe for parallel execution)
    execution_status: str
    agent_statuses: Annotated[Dict[str, Dict[str, Any]], _merge_dicts]
    error_info: Annotated[Dict[str, str], _merge_dicts]
    source_metadata: Annotated[List[Dict[str, Any]], add]
    execution_logs: Annotated[List[Dict[str, Any]], add]
