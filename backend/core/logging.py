"""
Structured Logging & Secret Redaction Filter.

Ensures API keys, secret tokens, and bearer credentials are never emitted to logs.
"""

import json
import logging
import re
from datetime import datetime, timezone
from typing import Iterable

from backend.core.config import Settings


_KEY_PATTERNS = (
    re.compile(r"(Bearer\s+)[A-Za-z0-9\-_\.]+", re.IGNORECASE),
    re.compile(r"(key=)[A-Za-z0-9\-_\.]+", re.IGNORECASE),
    re.compile(r"\b(sk-or-v1-[A-Za-z0-9\-_]+)\b"),
    re.compile(r"\b(gsk_[A-Za-z0-9\-_]+)\b"),
    re.compile(r"\b(tvly-[A-Za-z0-9\-_]+)\b"),
    re.compile(r"\b(AIza[A-Za-z0-9\-_]+)\b"),
    re.compile(r"\b(AQ\.[A-Za-z0-9\-_]+)\b"),
)


def mask_secrets(text: str, secrets: Iterable[str] = ()) -> str:
    """Redact known secret strings and common API key patterns from text."""
    if not text:
        return text
    masked = text
    for secret in secrets:
        if secret and len(secret) >= 6:
            masked = masked.replace(secret, "[REDACTED]")
    for pattern in _KEY_PATTERNS:
        masked = pattern.sub(lambda m: f"{m.group(1)[:4]}[REDACTED]" if m.lastindex else "[REDACTED]", masked)
    return masked


class SecretMaskingFilter(logging.Filter):
    """Logging filter that strips secret credentials before formatting."""

    def __init__(self, secrets: Iterable[str] = ()):
        super().__init__()
        self._secrets = list(secrets)

    def filter(self, record: logging.LogRecord) -> bool:
        if isinstance(record.msg, str):
            record.msg = mask_secrets(record.msg, self._secrets)
        if record.args:
            if isinstance(record.args, tuple):
                record.args = tuple(
                    mask_secrets(str(arg), self._secrets) if isinstance(arg, str) else arg
                    for arg in record.args
                )
            elif isinstance(record.args, dict):
                record.args = {
                    k: mask_secrets(str(v), self._secrets) if isinstance(v, str) else v
                    for k, v in record.args.items()
                }
        return True


class StructuredJsonFormatter(logging.Formatter):
    """Clean structured JSON log formatter for production observability."""

    def __init__(self, secrets: Iterable[str] = ()):
        super().__init__()
        self._secrets = list(secrets)

    def format(self, record: logging.LogRecord) -> str:
        payload = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "level": record.levelname,
            "logger": record.name,
            "message": mask_secrets(record.getMessage(), self._secrets),
        }
        if hasattr(record, "extra_data") and isinstance(record.extra_data, dict):
            safe_extra = {
                k: mask_secrets(str(v), self._secrets) if isinstance(v, str) else v
                for k, v in record.extra_data.items()
            }
            payload["context"] = safe_extra
        if record.exc_info:
            payload["exception"] = mask_secrets(
                self.formatException(record.exc_info), self._secrets
            )
        return json.dumps(payload)


def configure_logging(settings: Settings) -> None:
    """Configure root application logging once."""
    secrets = settings.get_secret_values()
    log_level = getattr(logging, settings.LOG_LEVEL.upper(), logging.INFO)

    handler = logging.StreamHandler()
    handler.setLevel(log_level)
    handler.setFormatter(StructuredJsonFormatter(secrets=secrets))
    handler.addFilter(SecretMaskingFilter(secrets=secrets))

    root_logger = logging.getLogger()
    root_logger.handlers.clear()
    root_logger.setLevel(log_level)
    root_logger.addHandler(handler)

    # Keep noisy HTTP client debug loggers quiet so headers are never dumped
    logging.getLogger("httpx").setLevel(logging.WARNING)
    logging.getLogger("httpcore").setLevel(logging.WARNING)
    logging.getLogger("uvicorn.access").setLevel(logging.INFO)
