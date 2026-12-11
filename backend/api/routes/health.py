"""Health & Readiness Probe Endpoints."""

from datetime import datetime, timezone
from fastapi import APIRouter, Depends, HTTPException, status

from backend.api.schemas.common_schema import HealthResponse
from backend.core.config import Settings, get_settings
from backend.db.session import check_db_connection
from backend.services.llm_service import LLMMonitoringService, get_llm_service

router = APIRouter(tags=["Health"])


@router.get("/health", response_model=HealthResponse)
async def get_health(
    settings: Settings = Depends(get_settings),
    llm_service: LLMMonitoringService = Depends(get_llm_service),
) -> HealthResponse:
    providers = llm_service.manager.get_providers()
    configured_count = sum(1 for p in providers if p.is_configured)
    return HealthResponse(
        status="healthy",
        service=settings.APP_NAME,
        version=settings.APP_VERSION,
        environment=settings.ENVIRONMENT,
        uptime_seconds=llm_service.uptime_seconds,
        timestamp=datetime.now(timezone.utc).isoformat(),
        llm_configured_providers=configured_count,
        llm_total_providers=len(providers),
    )


@router.get("/ready")
async def get_readiness():
    db_ok = await check_db_connection()
    if not db_ok:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail={"status": "not_ready", "database": "unreachable"},
        )
    return {
        "status": "ready",
        "database": "connected",
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }
