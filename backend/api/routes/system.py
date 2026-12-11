"""System Information Endpoint."""

from fastapi import APIRouter, Depends

from backend.api.schemas.common_schema import SystemInfoResponse
from backend.core.config import Settings, get_settings
from backend.services.llm_service import LLMMonitoringService, get_llm_service

router = APIRouter(prefix="/system", tags=["System"])


@router.get("/info", response_model=SystemInfoResponse)
async def get_system_info(
    settings: Settings = Depends(get_settings),
    llm_service: LLMMonitoringService = Depends(get_llm_service),
) -> SystemInfoResponse:
    providers = llm_service.manager.get_providers()
    return SystemInfoResponse(
        app_name=settings.APP_NAME,
        version=settings.APP_VERSION,
        phase="Phase 2: Backend & Centralized LLM Infrastructure",
        environment=settings.ENVIRONMENT,
        primary_llm_provider=providers[0].name if providers else "gemini",
        fallback_chain=[p.name for p in providers],
        cors_origins=settings.cors_origins_list,
        integrations={
            "gemini_configured": settings.has_valid_key("GEMINI_API_KEY"),
            "openrouter_configured": settings.has_valid_key("OPENROUTER_API_KEY"),
            "groq_configured": settings.has_valid_key("GROQ_API_KEY"),
            "news_api_configured": settings.has_valid_key("NEWS_API_KEY"),
            "tavily_configured": settings.has_valid_key("TAVILY_API_KEY"),
        },
    )
