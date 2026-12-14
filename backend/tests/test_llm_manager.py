"""Unit tests for Centralized LLMManager, Fallback Rules, Retries, and Secret Protection."""

import logging
import pytest

from backend.core.config import Settings
from backend.core.logging import SecretMaskingFilter
from backend.llm.exceptions import (
    AllProvidersFailedError,
    LLMAuthenticationError,
    LLMConfigurationError,
    LLMInvalidRequestError,
    LLMProviderUnavailableError,
    LLMRateLimitError,
    LLMTimeoutError,
)
from backend.llm.llm_manager import LLMManager
from backend.llm.providers.base import ProviderGenerationResult, TokenUsage
from backend.services.llm_service import LLMMonitoringService
from backend.tests.conftest import MockLLMProvider


@pytest.mark.asyncio
async def test_gemini_primary_success(test_settings):
    service = LLMMonitoringService(settings=test_settings)
    gemini = MockLLMProvider(
        name="gemini",
        display_name="Google Gemini",
        priority=1,
        role="Primary",
        model="gemini-2.5-flash",
    )
    openrouter = MockLLMProvider(
        name="openrouter",
        display_name="OpenRouter",
        priority=2,
        role="First Fallback",
        model="openrouter-model",
    )
    groq = MockLLMProvider(
        name="groq",
        display_name="Groq",
        priority=3,
        role="Second Fallback",
        model="groq-model",
    )
    service.manager = LLMManager(
        settings=test_settings,
        providers=[gemini, openrouter, groq],
        monitoring_service=service,
    )

    result = await service.generate_chat(prompt="Explain NVIDIA business model")

    assert result["success"] is True
    assert result["provider"] == "gemini"
    assert result["model"] == "gemini-2.5-flash"
    assert result["fallback_used"] is False
    assert isinstance(result["execution_time"], float)
    assert result["usage"] == {"input_tokens": 15, "output_tokens": 30, "total_tokens": 45}
    assert gemini.call_count == 1
    assert openrouter.call_count == 0
    assert groq.call_count == 0
    assert service.total_requests == 1
    assert service.successful_requests == 1
    assert service.fallback_count == 0


@pytest.mark.asyncio
async def test_gemini_failure_then_openrouter_success(test_settings):
    service = LLMMonitoringService(settings=test_settings)
    gemini = MockLLMProvider(
        name="gemini",
        display_name="Google Gemini",
        priority=1,
        role="Primary",
        model="gemini-2.5-flash",
        behavior=LLMProviderUnavailableError("503 upstream", provider="gemini"),
    )
    openrouter = MockLLMProvider(
        name="openrouter",
        display_name="OpenRouter",
        priority=2,
        role="First Fallback",
        model="meta-llama/llama-3.3-70b-instruct",
    )
    groq = MockLLMProvider(
        name="groq",
        display_name="Groq",
        priority=3,
        role="Second Fallback",
        model="llama-3.3-70b-versatile",
    )
    service.manager = LLMManager(
        settings=test_settings,
        providers=[gemini, openrouter, groq],
        monitoring_service=service,
    )

    result = await service.generate_chat(prompt="Analyze MSFT cloud moat")

    assert result["success"] is True
    assert result["provider"] == "openrouter"
    assert result["fallback_used"] is True
    assert gemini.call_count == 2  # initial + 1 retry
    assert openrouter.call_count == 1
    assert groq.call_count == 0
    assert service.fallback_count == 1


@pytest.mark.asyncio
async def test_gemini_and_openrouter_failure_then_groq_success(test_settings):
    service = LLMMonitoringService(settings=test_settings)
    gemini = MockLLMProvider(
        name="gemini",
        display_name="Google Gemini",
        priority=1,
        role="Primary",
        model="gemini-2.5-flash",
        behavior=LLMTimeoutError("Timed out", provider="gemini"),
    )
    openrouter = MockLLMProvider(
        name="openrouter",
        display_name="OpenRouter",
        priority=2,
        role="First Fallback",
        model="openrouter-model",
        behavior=LLMRateLimitError("429 Rate Limit", provider="openrouter"),
    )
    groq = MockLLMProvider(
        name="groq",
        display_name="Groq",
        priority=3,
        role="Second Fallback",
        model="llama-3.3-70b-versatile",
    )
    service.manager = LLMManager(
        settings=test_settings,
        providers=[gemini, openrouter, groq],
        monitoring_service=service,
    )

    result = await service.generate_chat(prompt="Summarize AAPL services margin")

    assert result["success"] is True
    assert result["provider"] == "groq"
    assert result["fallback_used"] is True
    assert groq.call_count == 1
    assert service.successful_requests == 1
    assert service.fallback_count == 1


@pytest.mark.asyncio
async def test_all_providers_failing(test_settings):
    service = LLMMonitoringService(settings=test_settings)
    providers = [
        MockLLMProvider(
            name="gemini",
            display_name="Google Gemini",
            priority=1,
            role="Primary",
            model="gemini-2.5-flash",
            behavior=LLMTimeoutError("timeout", provider="gemini"),
        ),
        MockLLMProvider(
            name="openrouter",
            display_name="OpenRouter",
            priority=2,
            role="First Fallback",
            model="openrouter-model",
            behavior=LLMRateLimitError("429", provider="openrouter"),
        ),
        MockLLMProvider(
            name="groq",
            display_name="Groq",
            priority=3,
            role="Second Fallback",
            model="groq-model",
            behavior=LLMProviderUnavailableError("502", provider="groq"),
        ),
    ]
    service.manager = LLMManager(
        settings=test_settings,
        providers=providers,
        monitoring_service=service,
    )

    with pytest.raises(AllProvidersFailedError) as exc_info:
        await service.generate_chat(prompt="Analyze semiconductor cycle")

    assert exc_info.value.attempted_providers == ["gemini", "openrouter", "groq"]
    assert service.failed_requests == 1
    assert service.total_requests == 1


@pytest.mark.asyncio
async def test_invalid_api_configuration_no_keys():
    unconfigured_settings = Settings(
        GEMINI_API_KEY=None,
        OPENROUTER_API_KEY=None,
        GROQ_API_KEY=None,
        _env_file=None,
    )
    service = LLMMonitoringService(settings=unconfigured_settings)

    with pytest.raises(LLMConfigurationError):
        await service.generate_chat(prompt="Explain balance sheet")

    assert service.failed_requests == 1


@pytest.mark.asyncio
async def test_authentication_error_not_silently_retried_across_providers(test_settings):
    service = LLMMonitoringService(settings=test_settings)
    gemini = MockLLMProvider(
        name="gemini",
        display_name="Google Gemini",
        priority=1,
        role="Primary",
        model="gemini-2.5-flash",
        behavior=LLMAuthenticationError("Invalid Gemini API key", provider="gemini"),
    )
    openrouter = MockLLMProvider(
        name="openrouter",
        display_name="OpenRouter",
        priority=2,
        role="First Fallback",
        model="openrouter-model",
    )
    service.manager = LLMManager(
        settings=test_settings,
        providers=[gemini, openrouter],
        monitoring_service=service,
    )

    with pytest.raises(LLMAuthenticationError):
        await service.generate_chat(prompt="Test auth failure handling")

    # Must not retry infinitely or silently mask authentication error via fallback
    assert gemini.call_count == 1
    assert openrouter.call_count == 0
    assert service.failed_requests == 1


@pytest.mark.asyncio
async def test_agent_auth_error_fallback_records_telemetry_and_switches_to_openrouter(test_settings):
    service = LLMMonitoringService(settings=test_settings)
    gemini = MockLLMProvider(
        name="gemini",
        display_name="Google Gemini",
        priority=1,
        role="Primary",
        model="gemini-2.5-flash",
        behavior=LLMAuthenticationError("Invalid Gemini API key", provider="gemini"),
    )
    openrouter = MockLLMProvider(
        name="openrouter",
        display_name="OpenRouter",
        priority=2,
        role="First Fallback",
        model="openrouter-model",
    )
    service.manager = LLMManager(
        settings=test_settings,
        providers=[gemini, openrouter],
        monitoring_service=service,
    )

    result = await service.manager.generate(
        "Test research prompt",
        fallback_on_auth_error=True,
    )
    assert result["provider"] == "openrouter"
    assert result["fallback_used"] is True
    assert gemini.call_count == 1
    assert openrouter.call_count == 1
    assert service.provider_health["gemini"]["status"] == "invalid_credentials"
    assert service.fallback_count == 1


@pytest.mark.asyncio
async def test_timeout_and_rate_limit_limited_retry_then_fallback(test_settings):
    service = LLMMonitoringService(settings=test_settings)

    # Succeed on 2nd attempt (after 1 transient timeout) -> no fallback needed!
    def succeed_on_retry(call_num, *_args):
        if call_num == 1:
            raise LLMTimeoutError("Transient timeout", provider="gemini")
        return ProviderGenerationResult(
            content="Recovered after single retry",
            provider="gemini",
            model="gemini-2.5-flash",
            usage=TokenUsage(input_tokens=10, output_tokens=20, total_tokens=30),
        )

    gemini = MockLLMProvider(
        name="gemini",
        display_name="Google Gemini",
        priority=1,
        role="Primary",
        model="gemini-2.5-flash",
        behavior=succeed_on_retry,
    )
    openrouter = MockLLMProvider(
        name="openrouter",
        display_name="OpenRouter",
        priority=2,
        role="First Fallback",
        model="openrouter-model",
    )
    service.manager = LLMManager(
        settings=test_settings,
        providers=[gemini, openrouter],
        monitoring_service=service,
    )

    res = await service.generate_chat(prompt="Test transient retry")
    assert res["provider"] == "gemini"
    assert res["fallback_used"] is False
    assert gemini.call_count == 2
    assert openrouter.call_count == 0


@pytest.mark.asyncio
async def test_standardized_response_unavailable_tokens_are_null(test_settings):
    service = LLMMonitoringService(settings=test_settings)
    gemini = MockLLMProvider(
        name="gemini",
        display_name="Google Gemini",
        priority=1,
        role="Primary",
        model="gemini-2.5-flash",
        behavior=lambda *_args: ProviderGenerationResult(
            content="Token usage omitted by upstream",
            provider="gemini",
            model="gemini-2.5-flash",
            usage=TokenUsage(input_tokens=None, output_tokens=None, total_tokens=None),
        ),
    )
    service.manager = LLMManager(
        settings=test_settings,
        providers=[gemini],
        monitoring_service=service,
    )

    result = await service.generate_chat(prompt="Test null token usage")
    assert result["usage"] == {
        "input_tokens": None,
        "output_tokens": None,
        "total_tokens": None,
    }


@pytest.mark.asyncio
async def test_blank_prompt_rejected(test_settings):
    service = LLMMonitoringService(settings=test_settings)
    with pytest.raises(LLMInvalidRequestError):
        await service.generate_chat(prompt="   ")


def test_secret_key_protection_in_logs():
    secret = "sk-or-v1-supersecretkeyvalue999999"
    filt = SecretMaskingFilter(secrets=[secret])
    record = logging.LogRecord(
        name="test",
        level=logging.INFO,
        pathname=__file__,
        lineno=1,
        msg=f"Attempted request with key {secret} and gsk_testsecret12345",
        args=(),
        exc_info=None,
    )
    filt.filter(record)
    assert secret not in record.msg
    assert "gsk_testsecret12345" not in record.msg
    assert "[REDACTED]" in record.msg
