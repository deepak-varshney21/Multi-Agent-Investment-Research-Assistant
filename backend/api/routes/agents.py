"""Authenticated Agent Monitoring Status & Logs Endpoints."""

from typing import Optional
from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from backend.api.deps import get_current_user
from backend.api.schemas.research_api_schema import AgentsLogsResponse, AgentsStatusResponse
from backend.db.models import User
from backend.db.session import get_db
from backend.services.research_service import ResearchOrchestrationService, get_research_service

router = APIRouter(prefix="/agents", tags=["Agent Monitoring"])


@router.get("/status", response_model=AgentsStatusResponse)
async def get_agents_status(
    research_id: Optional[str] = Query(default=None),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
    service: ResearchOrchestrationService = Depends(get_research_service),
) -> AgentsStatusResponse:
    snapshot = await service.get_agents_status(
        db=db,
        user_id=current_user.id,
        research_id=research_id,
    )
    return AgentsStatusResponse(**snapshot)


@router.get("/logs", response_model=AgentsLogsResponse)
async def get_agents_logs(
    research_id: Optional[str] = Query(default=None),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
    service: ResearchOrchestrationService = Depends(get_research_service),
) -> AgentsLogsResponse:
    logs_payload = await service.get_agent_logs(
        db=db,
        user_id=current_user.id,
        research_id=research_id,
    )
    return AgentsLogsResponse(**logs_payload)
