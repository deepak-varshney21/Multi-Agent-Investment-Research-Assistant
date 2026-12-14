"""
Centralized Multi-Provider LLM Manager.

All AI agents and API routes interact exclusively with this manager.
Provider priority order:
  1. Google Gemini (Primary)
  2. OpenRouter (First Fallback)
  3. Groq (Second Fallback)
"""

import logging
import time
from typing import Any, Dict, List, Optional, Type

from tenacity import AsyncRetrying, retry_if_exception_type, stop_after_attempt, wait_exponential

from backend.core.config import Settings, get_settings
from backend.llm.config import ProviderSpec, build_provider_specs
from backend.llm.exceptions import (
    AllProvidersFailedError,
    LLMAuthenticationError,
    LLMConfigurationError,
    LLMError,
    LLMInvalidRequestError,
    LLMProviderUnavailableError,
    LLMRateLimitError,
    LLMTimeoutError,
)
from backend.llm.providers import (
    BaseLLMProvider,
    GeminiProvider,
    GroqProvider,
    OpenRouterProvider,
    ProviderGenerationResult,
    ProviderHealthResult,
)

logger = logging.getLogger(__name__)

PROVIDER_REGISTRY: Dict[str, Type[BaseLLMProvider]] = {
    "gemini": GeminiProvider,
    "openrouter": OpenRouterProvider,
    "groq": GroqProvider,
}

TRANSIENT_ERRORS = (
    LLMRateLimitError,
    LLMTimeoutError,
    LLMProviderUnavailableError,
)


class LLMManager:
    """Centralized orchestrator managing provider initialization, retries, and automatic fallback."""

    def __init__(
        self,
        settings: Optional[Settings] = None,
        providers: Optional[List[BaseLLMProvider]] = None,
        monitoring_service: Optional[Any] = None,
    ):
        self.settings = settings or get_settings()
        self.monitoring_service = monitoring_service

        if providers is not None:
            self.providers = sorted(providers, key=lambda p: p.priority)
        else:
            self.providers = self._initialize_providers(build_provider_specs(self.settings))
        self._rate_limited_until: Dict[str, float] = {}

    @staticmethod
    def _initialize_providers(specs: List[ProviderSpec]) -> List[BaseLLMProvider]:
        instances: List[BaseLLMProvider] = []
        for spec in sorted(specs, key=lambda s: s.priority):
            provider_cls = PROVIDER_REGISTRY.get(spec.name)
            if provider_cls is None:
                logger.warning("Unknown provider '%s' skipped during initialization.", spec.name)
                continue
            instances.append(provider_cls(spec))
        return instances

    def get_providers(self) -> List[BaseLLMProvider]:
        return list(self.providers)

    async def verify_providers(self) -> Dict[str, ProviderHealthResult]:
        """Run lightweight health checks across all registered providers."""
        results: Dict[str, ProviderHealthResult] = {}
        for provider in self.providers:
            health = await provider.health_check()
            results[provider.name] = health
            if self.monitoring_service is not None:
                self.monitoring_service.update_provider_health(provider.name, health)
        return results

    async def _invoke_with_limited_retries(
        self,
        provider: BaseLLMProvider,
        *,
        prompt: str,
        temperature: float,
        max_tokens: int,
    ) -> ProviderGenerationResult:
        """Execute provider call with limited Tenacity retries only on transient errors."""
        attempts = max(1, self.settings.LLM_MAX_RETRIES + 1)

        async for attempt in AsyncRetrying(
            stop=stop_after_attempt(attempts),
            wait=wait_exponential(
                min=self.settings.LLM_RETRY_MIN_WAIT,
                max=self.settings.LLM_RETRY_MAX_WAIT,
            ),
            retry=retry_if_exception_type(TRANSIENT_ERRORS),
            reraise=True,
        ):
            with attempt:
                return await provider.generate(
                    prompt,
                    temperature=temperature,
                    max_tokens=max_tokens,
                )

        raise LLMProviderUnavailableError(
            f"Provider '{provider.name}' exhausted retry attempts.",
            provider=provider.name,
        )

    async def generate(
        self,
        prompt: str,
        *,
        temperature: Optional[float] = None,
        max_tokens: Optional[int] = None,
        fallback_on_auth_error: bool = False,
    ) -> Dict[str, Any]:
        """
        Generate a response using the primary provider with automatic fallback.

        Returns a standardized dict matching StandardLLMResponse.
        """
        if not prompt or not prompt.strip():
            raise LLMInvalidRequestError("Prompt must be a non-empty string.")

        resolved_temp = (
            self.settings.LLM_DEFAULT_TEMPERATURE if temperature is None else temperature
        )
        resolved_max_tokens = (
            self.settings.LLM_DEFAULT_MAX_TOKENS if max_tokens is None else max_tokens
        )

        configured_providers = [p for p in self.providers if p.is_configured]
        if not configured_providers:
            err = LLMConfigurationError(
                "No LLM providers are configured with valid API credentials."
            )
            if self.monitoring_service is not None:
                self.monitoring_service.record_failure(
                    provider="none",
                    error_code=err.error_code,
                    detail=err.message,
                    execution_time=0.0,
                )
            raise err

        overall_start = time.perf_counter()
        attempted_providers: List[str] = []
        failure_reasons: List[str] = []

        now_mono = time.monotonic()
        active_non_cooled = [
            p for p in configured_providers if self._rate_limited_until.get(p.name, 0.0) <= now_mono
        ]
        # Prefer non-cooled providers first, but always retain cooled providers as backup
        cooled_configured = [
            p for p in configured_providers if self._rate_limited_until.get(p.name, 0.0) > now_mono
        ]
        candidate_order = active_non_cooled + cooled_configured

        for provider in self.providers:
            if not provider.is_configured:
                reason = f"{provider.name}: not_configured"
                failure_reasons.append(reason)
                logger.warning(
                    "Skipping unconfigured provider '%s' (priority %s).",
                    provider.name,
                    provider.priority,
                )

        for provider in candidate_order:
            attempted_providers.append(provider.name)
            provider_start = time.perf_counter()

            try:
                result = await self._invoke_with_limited_retries(
                    provider,
                    prompt=prompt,
                    temperature=resolved_temp,
                    max_tokens=resolved_max_tokens,
                )
                self._rate_limited_until.pop(provider.name, None)
                total_elapsed = round(time.perf_counter() - overall_start, 3)
                provider_elapsed = round(time.perf_counter() - provider_start, 3)
                fallback_used = provider.priority > 1 or len(attempted_providers) > 1 or bool(cooled_configured)

                if self.monitoring_service is not None:
                    self.monitoring_service.record_success(
                        provider=result.provider,
                        model=result.model,
                        execution_time=provider_elapsed,
                        fallback_used=fallback_used,
                        input_tokens=result.usage.input_tokens,
                        output_tokens=result.usage.output_tokens,
                        total_tokens=result.usage.total_tokens,
                        fallback_reasons=failure_reasons if fallback_used else None,
                    )

                logger.info(
                    "LLM generation succeeded via provider='%s' model='%s' fallback=%s time=%.3fs",
                    result.provider,
                    result.model,
                    fallback_used,
                    total_elapsed,
                )

                return {
                    "success": True,
                    "provider": result.provider,
                    "model": result.model,
                    "content": result.content,
                    "execution_time": total_elapsed,
                    "fallback_used": fallback_used,
                    "usage": {
                        "input_tokens": result.usage.input_tokens,
                        "output_tokens": result.usage.output_tokens,
                        "total_tokens": result.usage.total_tokens,
                    },
                }

            except LLMAuthenticationError as exc:
                elapsed = round(time.perf_counter() - provider_start, 3)
                if fallback_on_auth_error:
                    # Record auth failure visibly in monitoring telemetry, cool down broken provider,
                    # and allow OpenRouter / Groq fallback to fulfill multi-agent research runs.
                    self._rate_limited_until[provider.name] = time.monotonic() + 60.0
                    failure_reasons.append(f"{provider.name}: {exc.error_code}")
                    if self.monitoring_service is not None:
                        self.monitoring_service.record_provider_error(
                            provider=provider.name,
                            error_code=exc.error_code,
                            detail=exc.message,
                            execution_time=elapsed,
                        )
                        self.monitoring_service.update_provider_health(
                            provider.name,
                            ProviderHealthResult(
                                configured=True,
                                verified=False,
                                status="invalid_credentials",
                                detail=exc.message,
                            ),
                        )
                    logger.error(
                        "Authentication failed on provider='%s'; recording telemetry and attempting fallback.",
                        provider.name,
                    )
                    continue

                if self.monitoring_service is not None:
                    self.monitoring_service.record_failure(
                        provider=provider.name,
                        error_code=exc.error_code,
                        detail=exc.message,
                        execution_time=elapsed,
                    )
                logger.error(
                    "Non-fallback LLM error on provider='%s' code='%s': %s",
                    provider.name,
                    exc.error_code,
                    exc.message,
                )
                raise

            except (LLMInvalidRequestError, LLMConfigurationError) as exc:
                # Non-retryable configuration/request errors are reported immediately
                # rather than silently masked across fallback providers.
                elapsed = round(time.perf_counter() - provider_start, 3)
                if self.monitoring_service is not None:
                    self.monitoring_service.record_failure(
                        provider=provider.name,
                        error_code=exc.error_code,
                        detail=exc.message,
                        execution_time=elapsed,
                    )
                logger.error(
                    "Non-fallback LLM error on provider='%s' code='%s': %s",
                    provider.name,
                    exc.error_code,
                    exc.message,
                )
                raise

            except TRANSIENT_ERRORS as exc:
                elapsed = round(time.perf_counter() - provider_start, 3)
                if isinstance(exc, LLMRateLimitError):
                    self._rate_limited_until[provider.name] = time.monotonic() + 12.0
                failure_reasons.append(f"{provider.name}: {exc.error_code}")
                if self.monitoring_service is not None:
                    self.monitoring_service.record_provider_error(
                        provider=provider.name,
                        error_code=exc.error_code,
                        detail=exc.message,
                        execution_time=elapsed,
                    )
                logger.warning(
                    "Provider '%s' failed with transient error '%s'; attempting fallback if available.",
                    provider.name,
                    exc.error_code,
                )
                continue

            except LLMError as exc:
                elapsed = round(time.perf_counter() - provider_start, 3)
                failure_reasons.append(f"{provider.name}: {exc.error_code}")
                if self.monitoring_service is not None:
                    self.monitoring_service.record_provider_error(
                        provider=provider.name,
                        error_code=exc.error_code,
                        detail=exc.message,
                        execution_time=elapsed,
                    )
                continue

        total_elapsed = round(time.perf_counter() - overall_start, 3)
        all_failed_err = AllProvidersFailedError(
            "All configured LLM providers failed to fulfill the request.",
            attempted_providers=attempted_providers,
            reasons=failure_reasons,
        )
        if self.monitoring_service is not None:
            self.monitoring_service.record_failure(
                provider="all",
                error_code=all_failed_err.error_code,
                detail="; ".join(failure_reasons) or all_failed_err.message,
                execution_time=total_elapsed,
            )
        logger.error(
            "All LLM providers failed after %.3fs. Attempted=%s Reasons=%s",
            total_elapsed,
            attempted_providers,
            failure_reasons,
        )
        raise all_failed_err
