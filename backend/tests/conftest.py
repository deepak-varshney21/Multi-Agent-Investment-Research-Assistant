"""Shared pytest fixtures for mocked LLM infrastructure and FastAPI testing."""

import pytest

from backend.core.config import Settings
from backend.llm.config import ProviderSpec
from backend.llm.providers.base import (
    BaseLLMProvider,
    ProviderGenerationResult,
    ProviderHealthResult,
    TokenUsage,
)


class MockLLMProvider(BaseLLMProvider):
    """Configurable mock provider for deterministic unit testing."""

    def __init__(
        self,
        *,
        name: str,
        display_name: str,
        priority: int,
        role: str,
        model: str,
        configured: bool = True,
        behavior=None,
        health_status: str = "verified",
    ):
        spec = ProviderSpec(
            name=name,
            display_name=display_name,
            priority=priority,
            role=role,
            model=model,
            api_key=f"fake-{name}-key-123456" if configured else None,
            is_configured=configured,
            timeout=2.0,
            healthcheck_timeout=1.0,
        )
        super().__init__(spec)
        self.behavior = behavior
        self.health_status = health_status
        self.call_count = 0

    async def generate(
        self,
        prompt: str,
        *,
        temperature: float,
        max_tokens: int,
    ) -> ProviderGenerationResult:
        self.call_count += 1
        self.ensure_configured()
        if callable(self.behavior):
            outcome = self.behavior(self.call_count, prompt, temperature, max_tokens)
            if isinstance(outcome, Exception):
                raise outcome
            return outcome
        if isinstance(self.behavior, Exception):
            raise self.behavior
        return ProviderGenerationResult(
            content=f"Mock response from {self.name} for: {prompt}",
            provider=self.name,
            model=self.model,
            usage=TokenUsage(input_tokens=15, output_tokens=30, total_tokens=45),
        )

    async def health_check(self) -> ProviderHealthResult:
        return ProviderHealthResult(
            configured=self.is_configured,
            verified=self.health_status == "verified",
            status=self.health_status if self.is_configured else "not_configured",
            detail=f"Mock health check for {self.name}",
        )


@pytest.fixture
def test_settings() -> Settings:
    return Settings(
        APP_NAME="The Research Desk API Test",
        APP_VERSION="0.2.0-test",
        ENVIRONMENT="test",
        GEMINI_API_KEY="fake-gemini-key-for-tests",
        OPENROUTER_API_KEY="sk-or-v1-fake-openrouter-key",
        GROQ_API_KEY="gsk_fake_groq_key_for_tests",
        LLM_REQUEST_TIMEOUT=2.0,
        LLM_MAX_RETRIES=1,
        LLM_RETRY_MIN_WAIT=0.0,
        LLM_RETRY_MAX_WAIT=0.0,
    )
