"""Authenticated Multi-Agent Research & Persistent History Endpoints."""

from datetime import datetime
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from fastapi.responses import StreamingResponse
from sqlalchemy.ext.asyncio import AsyncSession

from backend.api.deps import get_current_user, get_current_user_sse
from backend.api.schemas.research_api_schema import (
    ResearchRunStatusResponse,
    ResearchStartRequest,
    ResearchStartResponse,
)
from backend.db.models import User
from backend.db.session import get_db
from backend.services.research_service import ResearchOrchestrationService, get_research_service

router = APIRouter(prefix="/research", tags=["Multi-Agent Research"])


@router.post("/start", response_model=ResearchStartResponse, status_code=status.HTTP_202_ACCEPTED)
async def start_research(
    payload: ResearchStartRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
    service: ResearchOrchestrationService = Depends(get_research_service),
) -> ResearchStartResponse:
    holdings = [h.model_dump() for h in payload.portfolio_holdings]
    run, reused = await service.start_background_run(
        db=db,
        user_id=current_user.id,
        company_name=payload.company_name,
        ticker=payload.ticker,
        exchange=payload.exchange,
        research_type=payload.research_type,
        portfolio_holdings=holdings,
    )
    return ResearchStartResponse(
        research_id=run["research_id"],
        company_name=run["company_name"],
        ticker=run["ticker"],
        exchange=run.get("exchange", payload.exchange),
        research_type=run["research_type"],
        status=run["status"],
        created_at=run["created_at"],
        message=(
            "Reusing active research workflow already in progress for this ticker."
            if reused
            else "Multi-agent LangGraph research workflow started."
        ),
        duplicate_reused=reused,
    )


@router.post("/analyze", response_model=ResearchStartResponse, status_code=status.HTTP_202_ACCEPTED)
async def analyze_research(
    payload: ResearchStartRequest,
    wait: bool = Query(default=False, description="Await full LangGraph execution before responding."),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
    service: ResearchOrchestrationService = Depends(get_research_service),
) -> ResearchStartResponse:
    holdings = [h.model_dump() for h in payload.portfolio_holdings]
    if wait:
        run = await service.create_run(
            db=db,
            user_id=current_user.id,
            company_name=payload.company_name,
            ticker=payload.ticker,
            exchange=payload.exchange,
            research_type=payload.research_type,
            portfolio_holdings=holdings,
        )
        run = await service.execute_run(run["research_id"])
        return ResearchStartResponse(
            research_id=run["research_id"],
            company_name=run["company_name"],
            ticker=run["ticker"],
            exchange=run.get("exchange", payload.exchange),
            research_type=run["research_type"],
            status=run["status"],
            created_at=run["created_at"],
            message="Multi-agent LangGraph workflow completed.",
        )

    run, reused = await service.start_background_run(
        db=db,
        user_id=current_user.id,
        company_name=payload.company_name,
        ticker=payload.ticker,
        exchange=payload.exchange,
        research_type=payload.research_type,
        portfolio_holdings=holdings,
    )
    return ResearchStartResponse(
        research_id=run["research_id"],
        company_name=run["company_name"],
        ticker=run["ticker"],
        exchange=run.get("exchange", payload.exchange),
        research_type=run["research_type"],
        status=run["status"],
        created_at=run["created_at"],
        message=(
            "Reusing active research workflow already in progress."
            if reused
            else "Multi-agent LangGraph workflow started."
        ),
        duplicate_reused=reused,
    )


@router.get("/history")
async def list_research_history(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=10, ge=1, le=50),
    search: Optional[str] = Query(default=None),
    status_filter: Optional[str] = Query(default=None, alias="status"),
    research_type: Optional[str] = Query(default=None),
    date_from: Optional[datetime] = Query(default=None),
    date_to: Optional[datetime] = Query(default=None),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
    service: ResearchOrchestrationService = Depends(get_research_service),
):
    return await service.list_user_history(
        db=db,
        user_id=current_user.id,
        page=page,
        page_size=page_size,
        search=search,
        status_filter=status_filter,
        research_type=research_type,
        date_from=date_from,
        date_to=date_to,
    )


@router.get("/history/{research_id}", response_model=ResearchRunStatusResponse)
async def get_history_record(
    research_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
    service: ResearchOrchestrationService = Depends(get_research_service),
) -> ResearchRunStatusResponse:
    run = await service.get_user_run(db=db, research_id=research_id, user_id=current_user.id)
    if not run:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"error": "not_found", "message": f"Research record '{research_id}' not found."},
        )
    return ResearchRunStatusResponse(**run)


@router.delete("/history/{research_id}")
async def delete_history_record(
    research_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
    service: ResearchOrchestrationService = Depends(get_research_service),
):
    deleted = await service.delete_user_run(db=db, research_id=research_id, user_id=current_user.id)
    if not deleted:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"error": "not_found", "message": f"Research record '{research_id}' not found."},
        )
    return {"success": True, "deleted_id": research_id}


@router.get("/{research_id}", response_model=ResearchRunStatusResponse)
async def get_research_status(
    research_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
    service: ResearchOrchestrationService = Depends(get_research_service),
) -> ResearchRunStatusResponse:
    run = await service.get_user_run(db=db, research_id=research_id, user_id=current_user.id)
    if not run:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"error": "not_found", "message": f"Research run '{research_id}' not found."},
        )
    return ResearchRunStatusResponse(**run)


@router.get("/{research_id}/report")
async def get_research_report(
    research_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
    service: ResearchOrchestrationService = Depends(get_research_service),
):
    run = await service.get_user_run(db=db, research_id=research_id, user_id=current_user.id)
    if not run:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"error": "not_found", "message": f"Research run '{research_id}' not found."},
        )
    if not run.get("final_report"):
        raise HTTPException(
            status_code=status.HTTP_202_ACCEPTED,
            detail=f"Report for '{research_id}' is not ready yet (status={run['status']}).",
        )
    return {
        "research_id": run["research_id"],
        "status": run["status"],
        "report": run["final_report"],
        "agent_outputs": {
            "research": run.get("research_findings"),
            "financial": run.get("financial_findings"),
            "news": run.get("news_findings"),
            "risk": run.get("risk_findings"),
            "valuation": run.get("valuation_findings"),
            "portfolio": run.get("portfolio_findings"),
        },
        "errors": run.get("errors") or {},
    }


@router.get("/{research_id}/stream")
async def stream_research_events(
    research_id: str,
    current_user: User = Depends(get_current_user_sse),
    db: AsyncSession = Depends(get_db),
    service: ResearchOrchestrationService = Depends(get_research_service),
):
    run = await service.get_user_run(db=db, research_id=research_id, user_id=current_user.id)
    if not run:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"error": "not_found", "message": f"Research run '{research_id}' not found."},
        )
    return StreamingResponse(
        service.subscribe(research_id),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
        },
    )
