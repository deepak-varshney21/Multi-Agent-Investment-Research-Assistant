"""Authenticated Dashboard, Financial, Risk & Portfolio Analytics Endpoints."""

from typing import List
from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from backend.api.deps import get_current_user
from backend.db.models import Research, User, Watchlist
from backend.db.session import get_db
from backend.schemas.portfolio_schema import PortfolioHoldingInput
from backend.services.llm_service import LLMMonitoringService, get_llm_service
from backend.tools.company_info_tool import CompanyInfoTool
from backend.tools.financial_data_tool import FinancialDataTool
from backend.tools.financial_metrics import compute_financial_metrics
from backend.tools.portfolio_tool import PortfolioTool

router = APIRouter(prefix="/analytics", tags=["Analytics"])


class PortfolioAnalyzeRequest(BaseModel):
    holdings: List[PortfolioHoldingInput]


@router.get("/dashboard")
async def get_dashboard_summary(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
    llm_service: LLMMonitoringService = Depends(get_llm_service),
):
    total_reports = await db.scalar(
        select(func.count(Research.id)).where(Research.user_id == current_user.id)
    ) or 0
    unique_companies = await db.scalar(
        select(func.count(func.distinct(Research.ticker_symbol))).where(
            Research.user_id == current_user.id
        )
    ) or 0
    watchlist_count = await db.scalar(
        select(func.count(Watchlist.id)).where(Watchlist.user_id == current_user.id)
    ) or 0

    recent_rows = (
        await db.scalars(
            select(Research)
            .where(Research.user_id == current_user.id)
            .order_by(Research.created_at.desc())
            .limit(5)
        )
    ).all()

    llm_snapshot = await llm_service.get_status_snapshot(verify=False)

    return {
        "total_reports": total_reports,
        "companies_analyzed": unique_companies,
        "watchlist_count": watchlist_count,
        "recent_research": [
            {
                "research_id": r.id,
                "company_name": r.company_name,
                "ticker": r.ticker_symbol,
                "exchange": r.exchange,
                "research_type": r.research_type,
                "status": r.research_status,
                "created_at": r.created_at.isoformat(),
            }
            for r in recent_rows
        ],
        "llm_status": {
            "primary_provider": llm_snapshot["primary_provider"],
            "fallback_chain": llm_snapshot["fallback_chain"],
            "statistics": llm_snapshot["statistics"],
        },
    }


@router.get("/financials/{ticker}")
async def get_company_financials(
    ticker: str,
    basis: str = Query(default="annual", pattern="^(annual|quarterly)$"),
    current_user: User = Depends(get_current_user),
):
    clean = ticker.strip().upper()
    info = await CompanyInfoTool().get_company_info(clean)
    statements = await FinancialDataTool().get_financial_statements(clean)
    metrics = compute_financial_metrics(statements)
    return {
        "ticker": clean,
        "company_name": info.get("company_name") or clean,
        "sector": info.get("sector") or "Unknown",
        "basis": basis,
        "metrics": metrics,
        "statements": statements.get(basis, {}),
    }


@router.post("/portfolio")
async def analyze_user_portfolio(
    payload: PortfolioAnalyzeRequest,
    current_user: User = Depends(get_current_user),
):
    holdings = [h.model_dump() for h in payload.holdings]
    return await PortfolioTool().analyze_portfolio(holdings)
