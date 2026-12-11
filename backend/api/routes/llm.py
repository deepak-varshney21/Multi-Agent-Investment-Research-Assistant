"""LLM Providers, Status Monitoring, and Chat Endpoints."""

from fastapi import APIRouter, Depends, HTTPException, Query, status

from backend.api.schemas.llm_schema import (
    LLMChatRequest,
    LLMStatusResponse,
    ProvidersListResponse,
    StandardLLMResponse,
)
from backend.llm.exceptions import (
    AllProvidersFailedError,
    LLMAuthenticationError,
    LLMConfigurationError,
    LLMError,
    LLMInvalidRequestError,
)
from backend.services.llm_service import LLMMonitoringService, get_llm_service

router = APIRouter(prefix="/llm", tags=["LLM Infrastructure"])


@router.get("/providers", response_model=ProvidersListResponse)
async def list_llm_providers(
    verify: bool = Query(
        default=False,
        description="Run live lightweight health checks against configured provider APIs.",
    ),
    llm_service: LLMMonitoringService = Depends(get_llm_service),
) -> ProvidersListResponse:
    providers = await llm_service.get_providers_summary(verify=verify)
    return ProvidersListResponse(
        primary_provider=providers[0]["name"] if providers else "gemini",
        fallback_chain=[p["name"] for p in providers],
        providers=providers,
    )


@router.get("/status", response_model=LLMStatusResponse)
async def get_llm_status(
    verify: bool = Query(
        default=False,
        description="Trigger live lightweight provider verification checks before returning status.",
    ),
    llm_service: LLMMonitoringService = Depends(get_llm_service),
) -> LLMStatusResponse:
    snapshot = await llm_service.get_status_snapshot(verify=verify)
    return LLMStatusResponse(**snapshot)


@router.post("/chat", response_model=StandardLLMResponse)
async def llm_chat(
    payload: LLMChatRequest,
    llm_service: LLMMonitoringService = Depends(get_llm_service),
) -> StandardLLMResponse:
    try:
        result = await llm_service.generate_chat(
            prompt=payload.prompt,
            temperature=payload.temperature,
            max_tokens=payload.max_tokens,
        )
        return StandardLLMResponse(**result)
    except LLMInvalidRequestError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={"error": exc.error_code, "message": exc.message, "provider": exc.provider},
        ) from exc
    except (LLMAuthenticationError, LLMConfigurationError) as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail={"error": exc.error_code, "message": exc.message, "provider": exc.provider},
        ) from exc
    except AllProvidersFailedError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail={
                "error": exc.error_code,
                "message": exc.message,
                "attempted_providers": exc.attempted_providers,
            },
        ) from exc
    except LLMError as exc:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail={"error": exc.error_code, "message": exc.message, "provider": exc.provider},
        ) from exc
