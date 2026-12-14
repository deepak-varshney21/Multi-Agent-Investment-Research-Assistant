"""Shared Structured LLM Invocation & Agent Execution Helpers."""

import json
import logging
import re
from typing import Any, Dict, Optional, Tuple, Type, TypeVar

from pydantic import BaseModel, ValidationError

from backend.llm.llm_manager import LLMManager

logger = logging.getLogger(__name__)

T = TypeVar("T", bound=BaseModel)


def _extract_json_payload(raw_text: str) -> str:
    """Strip markdown code fences and isolate the outer JSON object."""
    text = (raw_text or "").strip()
    fenced = re.search(r"```(?:json)?\s*(\{.*\})\s*```", text, re.DOTALL)
    if fenced:
        return fenced.group(1).strip()
    start = text.find("{")
    end = text.rfind("}")
    if start != -1 and end != -1 and end > start:
        return text[start : end + 1]
    return text


async def invoke_structured_llm(
    *,
    llm_manager: LLMManager,
    system_prompt: str,
    user_prompt: str,
    schema_cls: Type[T],
    schema_dict: Optional[Dict[str, Any]] = None,
    temperature: float = 0.2,
    max_tokens: int = 2400,
) -> Tuple[T, Dict[str, Any]]:
    """
    Invoke the centralized LLMManager and validate output against a Pydantic schema.
    Performs one concise JSON-repair attempt if the first response fails schema parsing.
    """
    raw_schema = schema_dict if schema_dict is not None else schema_cls.model_json_schema()
    schema_json = json.dumps(raw_schema, separators=(",", ": "))
    full_prompt = (
        f"SYSTEM INSTRUCTIONS:\n{system_prompt}\n\n"
        f"OUTPUT FORMAT REQUIREMENT:\n"
        f"Return ONLY valid JSON conforming strictly to this JSON Schema (no markdown fences, no commentary):\n"
        f"{schema_json}\n\n"
        f"TASK INPUT:\n{user_prompt}"
    )

    llm_resp = await llm_manager.generate(
        full_prompt,
        temperature=temperature,
        max_tokens=max_tokens,
        fallback_on_auth_error=True,
    )
    raw_content = llm_resp.get("content", "")

    try:
        parsed = json.loads(_extract_json_payload(raw_content))
        validated = schema_cls.model_validate(parsed)
        return validated, _extract_llm_meta(llm_resp)
    except (json.JSONDecodeError, ValidationError) as first_err:
        err_summary = (
            [e.get("loc") for e in first_err.errors()[:5]]
            if isinstance(first_err, ValidationError)
            else str(first_err)
        )
        logger.warning(
            "Structured output parse failed for schema=%s (%s: %s); attempting single repair pass.",
            schema_cls.__name__,
            type(first_err).__name__,
            err_summary,
        )
        repair_prompt = (
            f"The following output failed JSON schema validation ({first_err}).\n"
            f"Fix it and return ONLY valid JSON matching this schema:\n{schema_json}\n\n"
            f"RAW OUTPUT:\n{raw_content[:3000]}"
        )
        repair_resp = await llm_manager.generate(
            repair_prompt,
            temperature=0.0,
            max_tokens=max_tokens,
            fallback_on_auth_error=True,
        )
        parsed_repair = json.loads(_extract_json_payload(repair_resp.get("content", "")))
        validated_repair = schema_cls.model_validate(parsed_repair)
        return validated_repair, _extract_llm_meta(repair_resp)


def _extract_llm_meta(llm_resp: Dict[str, Any]) -> Dict[str, Any]:
    return {
        "provider": llm_resp.get("provider"),
        "model": llm_resp.get("model"),
        "execution_time": llm_resp.get("execution_time"),
        "fallback_used": bool(llm_resp.get("fallback_used", False)),
        "usage": llm_resp.get("usage") or {},
    }


def make_agent_meta(
    *,
    status: str,
    execution_time: float,
    llm_meta: Optional[Dict[str, Any]] = None,
    error: Optional[str] = None,
) -> Dict[str, Any]:
    meta = llm_meta or {}
    usage = meta.get("usage") or {}
    return {
        "status": status,
        "execution_time": round(execution_time, 3),
        "llm_provider": meta.get("provider"),
        "model": meta.get("model"),
        "fallback_used": bool(meta.get("fallback_used", False)),
        "tokens_used": usage.get("total_tokens"),
        "error": error,
    }
