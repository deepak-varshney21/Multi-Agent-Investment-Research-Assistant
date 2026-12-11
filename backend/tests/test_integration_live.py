"""
Optional Live Integration Test.

Skipped automatically unless RUN_LIVE_LLM_TESTS=1 is explicitly set,
preventing unintended consumption of paid API credits during automated test runs.
"""

import os
import pytest

from backend.core.config import get_settings
from backend.services.llm_service import LLMMonitoringService


@pytest.mark.asyncio
@pytest.mark.skipif(
    os.getenv("RUN_LIVE_LLM_TESTS") != "1",
    reason="Set RUN_LIVE_LLM_TESTS=1 to run live provider integration verification.",
)
async def test_live_llm_chat_integration():
    settings = get_settings()
    if not any(
        settings.has_valid_key(k)
        for k in ("GEMINI_API_KEY", "OPENROUTER_API_KEY", "GROQ_API_KEY")
    ):
        pytest.skip("No live LLM credentials configured in .env")

    service = LLMMonitoringService(settings=settings)
    result = await service.generate_chat(
        prompt="Reply with exactly one sentence summarizing what NVIDIA designs.",
        temperature=0.2,
        max_tokens=80,
    )
    assert result["success"] is True
    assert result["provider"] in {"gemini", "openrouter", "groq"}
    assert len(result["content"]) > 5
