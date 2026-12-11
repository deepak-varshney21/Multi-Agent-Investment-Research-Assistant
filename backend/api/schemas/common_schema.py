"""Common Health and System Info Schemas."""

from typing import Dict, List
from pydantic import BaseModel


class HealthResponse(BaseModel):
    status: str
    service: str
    version: str
    environment: str
    uptime_seconds: float
    timestamp: str
    llm_configured_providers: int
    llm_total_providers: int


class SystemInfoResponse(BaseModel):
    app_name: str
    version: str
    phase: str
    environment: str
    primary_llm_provider: str
    fallback_chain: List[str]
    cors_origins: List[str]
    integrations: Dict[str, bool]
