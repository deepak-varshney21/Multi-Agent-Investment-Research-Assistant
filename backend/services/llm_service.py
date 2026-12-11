"""
Centralized LLM Monitoring & Service Orchestration.

Tracks in-memory telemetry for:
  - Total / successful / failed requests
  - Provider-wise request, failure, latency, and token metrics
  - Fallback count & fallback events
  - Last successful request & provider
  - Configured vs. verified health status (never claiming connected on key presence alone)
"""

from collections import deque
from datetime import datetime, timezone
from threading import Lock
from typing import Any, Deque, Dict, List, Optional

from backend.core.config import Settings, get_settings
from backend.llm.llm_manager import LLMManager
from backend.llm.providers.base import ProviderHealthResult


class LLMMonitoringService:
    """In-memory telemetry store & facade over the centralized LLMManager."""

    def __init__(self, settings: Optional[Settings] = None):
        self.settings = settings or get_settings()
        self._lock = Lock()
        self._started_at = datetime.now(timezone.utc)

        self.total_requests: int = 0
        self.successful_requests: int = 0
        self.failed_requests: int = 0
        self.fallback_count: int = 0
        self.total_execution_time: float = 0.0
        self.last_successful_request: Optional[Dict[str, Any]] = None
        self.recent_events: Deque[Dict[str, Any]] = deque(maxlen=25)

        self.manager = LLMManager(settings=self.settings, monitoring_service=self)

        # Initialize per-provider telemetry buckets
        self.provider_stats: Dict[str, Dict[str, Any]] = {}
        self.provider_health: Dict[str, Dict[str, Any]] = {}
        for provider in self.manager.get_providers():
            self.provider_stats[provider.name] = {
                "requests": 0,
                "successful_requests": 0,
                "failed_requests": 0,
                "total_execution_time": 0.0,
                "input_tokens": 0,
                "output_tokens": 0,
                "total_tokens": 0,
            }
            self.provider_health[provider.name] = {
                "configured": provider.is_configured,
                "verified": False,
                "status": "unverified" if provider.is_configured else "not_configured",
                "detail": (
                    "Credentials configured; awaiting live verification check."
                    if provider.is_configured
                    else "API key not configured."
                ),
                "checked_at": None,
            }

    @property
    def uptime_seconds(self) -> float:
        return round((datetime.now(timezone.utc) - self._started_at).total_seconds(), 2)

    def update_provider_health(self, provider_name: str, health: ProviderHealthResult) -> None:
        with self._lock:
            self.provider_health[provider_name] = {
                "configured": health.configured,
                "verified": health.verified,
                "status": health.status,
                "detail": health.detail,
                "checked_at": datetime.now(timezone.utc).isoformat(),
            }

    def record_success(
        self,
        *,
        provider: str,
        model: str,
        execution_time: float,
        fallback_used: bool,
        input_tokens: Optional[int],
        output_tokens: Optional[int],
        total_tokens: Optional[int],
        fallback_reasons: Optional[List[str]] = None,
    ) -> None:
        now_iso = datetime.now(timezone.utc).isoformat()
        with self._lock:
            self.total_requests += 1
            self.successful_requests += 1
            self.total_execution_time += execution_time
            if fallback_used:
                self.fallback_count += 1

            bucket = self.provider_stats.setdefault(
                provider,
                {
                    "requests": 0,
                    "successful_requests": 0,
                    "failed_requests": 0,
                    "total_execution_time": 0.0,
                    "input_tokens": 0,
                    "output_tokens": 0,
                    "total_tokens": 0,
                },
            )
            bucket["requests"] += 1
            bucket["successful_requests"] += 1
            bucket["total_execution_time"] += execution_time
            if input_tokens is not None:
                bucket["input_tokens"] += input_tokens
            if output_tokens is not None:
                bucket["output_tokens"] += output_tokens
            if total_tokens is not None:
                bucket["total_tokens"] += total_tokens

            # Successful live generation verifies provider availability
            self.provider_health[provider] = {
                "configured": True,
                "verified": True,
                "status": "verified",
                "detail": "Live inference request succeeded.",
                "checked_at": now_iso,
            }

            self.last_successful_request = {
                "timestamp": now_iso,
                "provider": provider,
                "model": model,
                "execution_time": execution_time,
                "fallback_used": fallback_used,
            }

            self.recent_events.appendleft(
                {
                    "timestamp": now_iso,
                    "event_type": "fallback_success" if fallback_used else "success",
                    "provider": provider,
                    "model": model,
                    "execution_time": execution_time,
                    "detail": (
                        f"Fallback succeeded via {provider} ({', '.join(fallback_reasons or [])})"
                        if fallback_used
                        else f"Request completed via primary provider {provider}"
                    ),
                }
            )

    def record_provider_error(
        self,
        *,
        provider: str,
        error_code: str,
        detail: str,
        execution_time: float,
    ) -> None:
        """Record an individual provider failure prior to fallback."""
        now_iso = datetime.now(timezone.utc).isoformat()
        with self._lock:
            bucket = self.provider_stats.setdefault(
                provider,
                {
                    "requests": 0,
                    "successful_requests": 0,
                    "failed_requests": 0,
                    "total_execution_time": 0.0,
                    "input_tokens": 0,
                    "output_tokens": 0,
                    "total_tokens": 0,
                },
            )
            bucket["requests"] += 1
            bucket["failed_requests"] += 1
            bucket["total_execution_time"] += execution_time

            self.recent_events.appendleft(
                {
                    "timestamp": now_iso,
                    "event_type": "provider_error",
                    "provider": provider,
                    "model": None,
                    "execution_time": execution_time,
                    "detail": f"{error_code}: {detail}",
                }
            )

    def record_failure(
        self,
        *,
        provider: str,
        error_code: str,
        detail: str,
        execution_time: float,
    ) -> None:
        """Record a terminal request failure (after fallback exhaustion or non-retryable error)."""
        now_iso = datetime.now(timezone.utc).isoformat()
        with self._lock:
            self.total_requests += 1
            self.failed_requests += 1
            self.total_execution_time += execution_time

            if provider in self.provider_stats:
                self.provider_stats[provider]["requests"] += 1
                self.provider_stats[provider]["failed_requests"] += 1
                self.provider_stats[provider]["total_execution_time"] += execution_time

            self.recent_events.appendleft(
                {
                    "timestamp": now_iso,
                    "event_type": "request_failed",
                    "provider": provider,
                    "model": None,
                    "execution_time": execution_time,
                    "detail": f"{error_code}: {detail}",
                }
            )

    async def generate_chat(
        self,
        *,
        prompt: str,
        temperature: Optional[float] = None,
        max_tokens: Optional[int] = None,
    ) -> Dict[str, Any]:
        return await self.manager.generate(
            prompt,
            temperature=temperature,
            max_tokens=max_tokens,
        )

    async def get_providers_summary(self, *, verify: bool = False) -> List[Dict[str, Any]]:
        if verify:
            await self.manager.verify_providers()

        with self._lock:
            items: List[Dict[str, Any]] = []
            for p in self.manager.get_providers():
                health = self.provider_health.get(p.name, {})
                stats = self.provider_stats.get(p.name, {})
                req_count = stats.get("requests", 0)
                succ_count = stats.get("successful_requests", 0)
                fail_count = stats.get("failed_requests", 0)
                avg_latency = (
                    round(stats["total_execution_time"] / req_count, 3)
                    if req_count > 0
                    else 0.0
                )
                success_rate = (
                    round((succ_count / req_count) * 100, 1) if req_count > 0 else None
                )
                items.append(
                    {
                        "name": p.name,
                        "display_name": p.display_name,
                        "role": p.role,
                        "priority": p.priority,
                        "model": p.model,
                        "configured": p.is_configured,
                        "verified": bool(health.get("verified", False)),
                        "status": health.get(
                            "status",
                            "unverified" if p.is_configured else "not_configured",
                        ),
                        "status_detail": health.get("detail", ""),
                        "checked_at": health.get("checked_at"),
                        "requests": req_count,
                        "successful_requests": succ_count,
                        "failed_requests": fail_count,
                        "success_rate": success_rate,
                        "avg_execution_time": avg_latency,
                        "tokens": {
                            "input_tokens": stats.get("input_tokens", 0),
                            "output_tokens": stats.get("output_tokens", 0),
                            "total_tokens": stats.get("total_tokens", 0),
                        },
                    }
                )
            return items

    async def get_status_snapshot(self, *, verify: bool = False) -> Dict[str, Any]:
        providers = await self.get_providers_summary(verify=verify)
        primary = providers[0] if providers else None

        with self._lock:
            avg_exec = (
                round(self.total_execution_time / self.total_requests, 3)
                if self.total_requests > 0
                else 0.0
            )
            total_tokens = sum(
                bucket.get("total_tokens", 0) for bucket in self.provider_stats.values()
            )
            return {
                "primary_provider": primary["name"] if primary else "gemini",
                "current_provider": (
                    self.last_successful_request["provider"]
                    if self.last_successful_request
                    else (primary["name"] if primary else "gemini")
                ),
                "current_provider_status": (
                    primary["status"] if primary else "not_configured"
                ),
                "fallback_chain": [p["name"] for p in providers],
                "fallback_enabled": len([p for p in providers if p["configured"]]) > 1,
                "providers": providers,
                "last_successful_request": self.last_successful_request,
                "statistics": {
                    "total_requests": self.total_requests,
                    "successful_requests": self.successful_requests,
                    "failed_requests": self.failed_requests,
                    "fallback_count": self.fallback_count,
                    "avg_execution_time": avg_exec,
                    "total_tokens": total_tokens,
                    "provider_requests": {
                        name: stats["requests"]
                        for name, stats in self.provider_stats.items()
                    },
                },
                "recent_events": list(self.recent_events),
            }


_monitoring_service: Optional[LLMMonitoringService] = None


def get_llm_service() -> LLMMonitoringService:
    """Singleton accessor for the centralized LLMMonitoringService."""
    global _monitoring_service
    if _monitoring_service is None:
        _monitoring_service = LLMMonitoringService()
    return _monitoring_service


def reset_llm_service(settings: Optional[Settings] = None) -> LLMMonitoringService:
    """Reset the singleton service (primarily for isolated tests)."""
    global _monitoring_service
    _monitoring_service = LLMMonitoringService(settings=settings)
    return _monitoring_service
