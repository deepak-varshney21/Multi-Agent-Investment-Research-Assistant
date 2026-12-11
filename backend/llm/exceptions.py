"""
Custom Exception Hierarchy for Centralized LLM Infrastructure.
"""

from typing import List, Optional


class LLMError(Exception):
    """Base exception for all LLM infrastructure errors."""

    retryable: bool = False
    fallback_eligible: bool = False

    def __init__(
        self,
        message: str,
        *,
        provider: Optional[str] = None,
        error_code: str = "llm_error",
    ):
        super().__init__(message)
        self.message = message
        self.provider = provider
        self.error_code = error_code


class LLMConfigurationError(LLMError):
    """Raised when provider API credentials or model settings are missing/invalid."""

    retryable = False
    fallback_eligible = False

    def __init__(self, message: str, *, provider: Optional[str] = None):
        super().__init__(message, provider=provider, error_code="configuration_error")


class LLMAuthenticationError(LLMError):
    """Raised on 401/403 authentication failures. Reported immediately rather than masked."""

    retryable = False
    fallback_eligible = False

    def __init__(self, message: str, *, provider: Optional[str] = None):
        super().__init__(message, provider=provider, error_code="authentication_error")


class LLMInvalidRequestError(LLMError):
    """Raised on 400/422 invalid request payloads. Not retried across fallback providers."""

    retryable = False
    fallback_eligible = False

    def __init__(self, message: str, *, provider: Optional[str] = None):
        super().__init__(message, provider=provider, error_code="invalid_request")


class LLMRateLimitError(LLMError):
    """Raised on HTTP 429 or quota exhaustion. Eligible for limited retry and fallback."""

    retryable = True
    fallback_eligible = True

    def __init__(self, message: str, *, provider: Optional[str] = None):
        super().__init__(message, provider=provider, error_code="rate_limit")


class LLMTimeoutError(LLMError):
    """Raised when provider call exceeds configured timeout. Eligible for retry and fallback."""

    retryable = True
    fallback_eligible = True

    def __init__(self, message: str, *, provider: Optional[str] = None):
        super().__init__(message, provider=provider, error_code="timeout")


class LLMProviderUnavailableError(LLMError):
    """Raised on 5xx upstream outages or connection failures. Eligible for retry and fallback."""

    retryable = True
    fallback_eligible = True

    def __init__(self, message: str, *, provider: Optional[str] = None):
        super().__init__(message, provider=provider, error_code="provider_unavailable")


class AllProvidersFailedError(LLMError):
    """Raised when every configured provider in the fallback chain fails."""

    retryable = False
    fallback_eligible = False

    def __init__(
        self,
        message: str,
        *,
        attempted_providers: Optional[List[str]] = None,
        reasons: Optional[List[str]] = None,
    ):
        super().__init__(message, provider=None, error_code="all_providers_failed")
        self.attempted_providers = attempted_providers or []
        self.reasons = reasons or []
