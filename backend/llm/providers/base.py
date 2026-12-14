"""Base Provider Abstraction & Shared Response Helpers."""

from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Any, Dict, Optional

import httpx

from backend.llm.config import ProviderSpec
from backend.llm.exceptions import (
    LLMAuthenticationError,
    LLMConfigurationError,
    LLMError,
    LLMInvalidRequestError,
    LLMProviderUnavailableError,
    LLMRateLimitError,
    LLMTimeoutError,
)


@dataclass
class TokenUsage:
    """Normalized token usage counts; unavailable metrics remain None."""

    input_tokens: Optional[int] = None
    output_tokens: Optional[int] = None
    total_tokens: Optional[int] = None


@dataclass
class ProviderGenerationResult:
    """Internal standardized result returned by an individual LLM provider."""

    content: str
    provider: str
    model: str
    usage: TokenUsage


@dataclass
class ProviderHealthResult:
    """Health verification status distinguishing configured vs verified states."""

    configured: bool
    verified: bool
    status: str  # verified | unverified | not_configured | invalid_credentials | unreachable | rate_limited
    detail: str


def extract_content_text(response: Any) -> str:
    """Safely extract text content from LangChain AIMessage across providers."""
    content = getattr(response, "content", response)
    if isinstance(content, str):
        return content.strip()
    if isinstance(content, list):
        parts = []
        for item in content:
            if isinstance(item, str):
                parts.append(item)
            elif isinstance(item, dict) and "text" in item:
                parts.append(str(item["text"]))
        return "\n".join(parts).strip()
    return str(content).strip()


def extract_token_usage(response: Any) -> TokenUsage:
    """Extract token counts from LangChain usage_metadata or response_metadata without inventing numbers."""
    usage_meta = getattr(response, "usage_metadata", None)
    if isinstance(usage_meta, dict):
        in_tok = usage_meta.get("input_tokens")
        out_tok = usage_meta.get("output_tokens")
        tot_tok = usage_meta.get("total_tokens")
        if in_tok is not None or out_tok is not None or tot_tok is not None:
            return TokenUsage(
                input_tokens=int(in_tok) if in_tok is not None else None,
                output_tokens=int(out_tok) if out_tok is not None else None,
                total_tokens=int(tot_tok) if tot_tok is not None else None,
            )

    resp_meta = getattr(response, "response_metadata", None) or {}
    if isinstance(resp_meta, dict):
        token_usage = resp_meta.get("token_usage") or resp_meta.get("usage")
        if isinstance(token_usage, dict):
            in_tok = token_usage.get("prompt_tokens") or token_usage.get("input_tokens")
            out_tok = token_usage.get("completion_tokens") or token_usage.get("output_tokens")
            tot_tok = token_usage.get("total_tokens")
            return TokenUsage(
                input_tokens=int(in_tok) if in_tok is not None else None,
                output_tokens=int(out_tok) if out_tok is not None else None,
                total_tokens=int(tot_tok) if tot_tok is not None else None,
            )

    return TokenUsage()


def classify_provider_exception(exc: Exception, provider_name: str) -> LLMError:
    """Map raw SDK/HTTP exceptions into sanitized, typed LLMError subclasses."""
    if isinstance(exc, LLMError):
        return exc

    msg = str(exc).lower()
    exc_type = type(exc).__name__.lower()

    if isinstance(exc, (TimeoutError, httpx.TimeoutException)) or "timeout" in msg or "timed out" in msg or "deadline" in msg:
        return LLMTimeoutError(
            f"Provider '{provider_name}' request timed out.",
            provider=provider_name,
        )

    if (
        "401" in msg
        or "403" in msg
        or "unauthorized" in msg
        or "authentication" in msg
        or "invalid api key" in msg
        or "api_key_invalid" in msg
        or "permissiondenied" in exc_type
        or "authenticationerror" in exc_type
    ):
        return LLMAuthenticationError(
            f"Authentication failed for provider '{provider_name}'. Verify API credentials.",
            provider=provider_name,
        )

    if (
        "429" in msg
        or "413" in msg
        or "rate limit" in msg
        or "ratelimit" in exc_type
        or "quota" in msg
        or "resourceexhausted" in exc_type
        or "too many requests" in msg
        or "request too large" in msg
        or "tokens per minute" in msg
    ):
        return LLMRateLimitError(
            f"Provider '{provider_name}' rate limit or quota exceeded.",
            provider=provider_name,
        )

    if (
        "400" in msg
        or "422" in msg
        or "bad request" in msg
        or "invalidargument" in exc_type
        or "badrequesterror" in exc_type
        or "invalid model" in msg
    ):
        return LLMInvalidRequestError(
            f"Provider '{provider_name}' rejected request parameters or model configuration.",
            provider=provider_name,
        )

    return LLMProviderUnavailableError(
        f"Provider '{provider_name}' is temporarily unavailable.",
        provider=provider_name,
    )


class BaseLLMProvider(ABC):
    """Abstract interface implemented by all centralized LLM providers."""

    def __init__(self, spec: ProviderSpec):
        self.spec = spec

    @property
    def name(self) -> str:
        return self.spec.name

    @property
    def display_name(self) -> str:
        return self.spec.display_name

    @property
    def priority(self) -> int:
        return self.spec.priority

    @property
    def role(self) -> str:
        return self.spec.role

    @property
    def model(self) -> str:
        return self.spec.model

    @property
    def is_configured(self) -> bool:
        return self.spec.is_configured

    def ensure_configured(self) -> None:
        if not self.is_configured or not self.spec.api_key:
            raise LLMConfigurationError(
                f"Provider '{self.name}' is not configured with a valid API key.",
                provider=self.name,
            )

    @abstractmethod
    async def generate(
        self,
        prompt: str,
        *,
        temperature: float,
        max_tokens: int,
    ) -> ProviderGenerationResult:
        """Execute an asynchronous text generation request."""

    @abstractmethod
    async def health_check(self) -> ProviderHealthResult:
        """Perform a lightweight, non-billing provider verification check."""
