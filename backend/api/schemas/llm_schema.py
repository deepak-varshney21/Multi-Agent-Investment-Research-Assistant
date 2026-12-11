"""Pydantic Schemas for Standardized LLM Requests, Responses, and Monitoring."""

from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field, field_validator


class TokenUsageSchema(BaseModel):
    input_tokens: Optional[int] = None
    output_tokens: Optional[int] = None
    total_tokens: Optional[int] = None


class LLMChatRequest(BaseModel):
    prompt: str = Field(..., min_length=1, max_length=32000)
    temperature: float = Field(default=0.7, ge=0.0, le=2.0)
    max_tokens: int = Field(default=1000, ge=1, le=16384)

    @field_validator("prompt")
    @classmethod
    def prompt_must_not_be_blank(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("Prompt must not be blank or whitespace only.")
        return value.strip()


class StandardLLMResponse(BaseModel):
    success: bool
    provider: str
    model: str
    content: str
    execution_time: float
    fallback_used: bool
    usage: TokenUsageSchema


class ProviderTokenTotalsSchema(BaseModel):
    input_tokens: int
    output_tokens: int
    total_tokens: int


class ProviderInfoSchema(BaseModel):
    name: str
    display_name: str
    role: str
    priority: int
    model: str
    configured: bool
    verified: bool
    status: str
    status_detail: str
    checked_at: Optional[str] = None
    requests: int
    successful_requests: int
    failed_requests: int
    success_rate: Optional[float] = None
    avg_execution_time: float
    tokens: ProviderTokenTotalsSchema


class ProvidersListResponse(BaseModel):
    primary_provider: str
    fallback_chain: List[str]
    providers: List[ProviderInfoSchema]


class LastSuccessfulRequestSchema(BaseModel):
    timestamp: str
    provider: str
    model: str
    execution_time: float
    fallback_used: bool


class LLMStatisticsSchema(BaseModel):
    total_requests: int
    successful_requests: int
    failed_requests: int
    fallback_count: int
    avg_execution_time: float
    total_tokens: int
    provider_requests: Dict[str, int]


class LLMStatusResponse(BaseModel):
    primary_provider: str
    current_provider: str
    current_provider_status: str
    fallback_chain: List[str]
    fallback_enabled: bool
    providers: List[ProviderInfoSchema]
    last_successful_request: Optional[LastSuccessfulRequestSchema] = None
    statistics: LLMStatisticsSchema
    recent_events: List[Dict[str, Any]]
