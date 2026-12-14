"""Google Gemini Provider (Primary) via LangChain."""

import asyncio
import httpx
from langchain_google_genai import ChatGoogleGenerativeAI

from backend.llm.config import ProviderSpec
from backend.llm.providers.base import (
    BaseLLMProvider,
    ProviderGenerationResult,
    ProviderHealthResult,
    classify_provider_exception,
    extract_content_text,
    extract_token_usage,
)


class GeminiProvider(BaseLLMProvider):
    """Primary LLM provider backed by Google Gemini."""

    def __init__(self, spec: ProviderSpec):
        super().__init__(spec)

    def _build_client(self, temperature: float, max_tokens: int) -> ChatGoogleGenerativeAI:
        self.ensure_configured()
        return ChatGoogleGenerativeAI(
            model=self.spec.model,
            google_api_key=self.spec.api_key,
            temperature=temperature,
            max_output_tokens=max_tokens,
            timeout=self.spec.timeout,
            max_retries=0,  # Retries are controlled centrally by LLMManager
        )

    async def generate(
        self,
        prompt: str,
        *,
        temperature: float,
        max_tokens: int,
    ) -> ProviderGenerationResult:
        client = self._build_client(temperature=temperature, max_tokens=max_tokens)
        try:
            response = await asyncio.wait_for(
                client.ainvoke(prompt),
                timeout=self.spec.timeout,
            )
            return ProviderGenerationResult(
                content=extract_content_text(response),
                provider=self.name,
                model=self.spec.model,
                usage=extract_token_usage(response),
            )
        except Exception as exc:
            raise classify_provider_exception(exc, self.name) from exc

    async def health_check(self) -> ProviderHealthResult:
        if not self.is_configured or not self.spec.api_key:
            return ProviderHealthResult(
                configured=False,
                verified=False,
                status="not_configured",
                detail="GEMINI_API_KEY is missing or placeholder.",
            )

        url = "https://generativelanguage.googleapis.com/v1beta/models"
        try:
            async with httpx.AsyncClient(timeout=self.spec.healthcheck_timeout) as client:
                resp = await client.get(url, params={"key": self.spec.api_key})
            if resp.status_code == 200:
                return ProviderHealthResult(
                    configured=True,
                    verified=True,
                    status="verified",
                    detail="Gemini API endpoint reachable and credentials verified.",
                )
            if resp.status_code in (400, 401, 403):
                safe_reason = ""
                try:
                    err_obj = (resp.json() or {}).get("error") or {}
                    raw_msg = str(err_obj.get("message") or "").strip()
                    if raw_msg and self.spec.api_key not in raw_msg:
                        safe_reason = f" ({raw_msg[:140]})"
                except Exception:
                    safe_reason = ""
                return ProviderHealthResult(
                    configured=True,
                    verified=False,
                    status="invalid_credentials",
                    detail=f"Gemini API returned HTTP {resp.status_code} during verification{safe_reason}.",
                )
            if resp.status_code == 429:
                return ProviderHealthResult(
                    configured=True,
                    verified=False,
                    status="rate_limited",
                    detail="Gemini API rate limit reached during verification.",
                )
            return ProviderHealthResult(
                configured=True,
                verified=False,
                status="unreachable",
                detail=f"Gemini verification returned HTTP {resp.status_code}.",
            )
        except httpx.TimeoutException:
            return ProviderHealthResult(
                configured=True,
                verified=False,
                status="unreachable",
                detail="Gemini health check timed out.",
            )
        except Exception:
            return ProviderHealthResult(
                configured=True,
                verified=False,
                status="unreachable",
                detail="Unable to reach Gemini API endpoint.",
            )
