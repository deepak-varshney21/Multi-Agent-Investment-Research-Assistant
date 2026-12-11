"""Conditional Routing Logic for LangGraph Workflow."""

from typing import Literal

from backend.graph.state import ResearchState


def route_after_valuation(
    state: ResearchState,
) -> Literal["portfolio_agent", "skip_portfolio"]:
    """Execute Portfolio Agent only when the user provides portfolio holdings."""
    holdings = state.get("portfolio_holdings") or []
    if len(holdings) > 0:
        return "portfolio_agent"
    return "skip_portfolio"
