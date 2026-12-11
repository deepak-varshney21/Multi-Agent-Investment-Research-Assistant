"""
Centralized LLM Provider Configuration Blueprint.
"""

from dataclasses import dataclass
from typing import List, Optional

from backend.core.config import Settings


@dataclass(frozen=True)
class ProviderSpec:
    """Metadata and runtime parameters for a single LLM provider."""

    name: str
    display_name: str
    priority: int
    role: str
    model: str
    api_key: Optional[str]
    is_configured: bool
    timeout: float
    healthcheck_timeout: float
    base_url: Optional[str] = None


def build_provider_specs(settings: Settings) -> List[ProviderSpec]:
    """
    Build ordered provider specifications from centralized Settings.

    Priority order:
      1. Google Gemini (Primary)
      2. OpenRouter (First Fallback)
      3. Groq (Second Fallback)
    """
    return [
        ProviderSpec(
            name="gemini",
            display_name="Google Gemini",
            priority=1,
            role="Primary",
            model=settings.GEMINI_MODEL,
            api_key=(
                settings.GEMINI_API_KEY.get_secret_value()
                if settings.has_valid_key("GEMINI_API_KEY")
                else None
            ),
            is_configured=settings.has_valid_key("GEMINI_API_KEY"),
            timeout=settings.LLM_REQUEST_TIMEOUT,
            healthcheck_timeout=settings.LLM_HEALTHCHECK_TIMEOUT,
        ),
        ProviderSpec(
            name="openrouter",
            display_name="OpenRouter",
            priority=2,
            role="First Fallback",
            model=settings.OPENROUTER_MODEL,
            api_key=(
                settings.OPENROUTER_API_KEY.get_secret_value()
                if settings.has_valid_key("OPENROUTER_API_KEY")
                else None
            ),
            is_configured=settings.has_valid_key("OPENROUTER_API_KEY"),
            timeout=settings.LLM_REQUEST_TIMEOUT,
            healthcheck_timeout=settings.LLM_HEALTHCHECK_TIMEOUT,
            base_url=settings.OPENROUTER_BASE_URL,
        ),
        ProviderSpec(
            name="groq",
            display_name="Groq",
            priority=3,
            role="Second Fallback",
            model=settings.GROQ_MODEL,
            api_key=(
                settings.GROQ_API_KEY.get_secret_value()
                if settings.has_valid_key("GROQ_API_KEY")
                else None
            ),
            is_configured=settings.has_valid_key("GROQ_API_KEY"),
            timeout=settings.LLM_REQUEST_TIMEOUT,
            healthcheck_timeout=settings.LLM_HEALTHCHECK_TIMEOUT,
        ),
    ]
