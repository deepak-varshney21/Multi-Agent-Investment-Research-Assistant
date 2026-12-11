"""API Endpoint Validation & Secret Key Protection Tests."""

import json
import pytest
from fastapi.testclient import TestClient

from backend.llm.exceptions import AllProvidersFailedError, LLMProviderUnavailableError
from backend.llm.llm_manager import LLMManager
from backend.main import app
from backend.services.llm_service import LLMMonitoringService, get_llm_service
from backend.tests.conftest import MockLLMProvider


@pytest.fixture
def mocked_client(test_settings):
    service = LLMMonitoringService(settings=test_settings)
    providers = [
        MockLLMProvider(
            name="gemini",
            display_name="Google Gemini",
            priority=1,
            role="Primary",
            model="gemini-2.5-flash",
        ),
        MockLLMProvider(
            name="openrouter",
            display_name="OpenRouter",
            priority=2,
            role="First Fallback",
            model="meta-llama/llama-3.3-70b-instruct",
        ),
        MockLLMProvider(
            name="groq",
            display_name="Groq",
            priority=3,
            role="Second Fallback",
            model="llama-3.3-70b-versatile",
        ),
    ]
    service.manager = LLMManager(
        settings=test_settings,
        providers=providers,
        monitoring_service=service,
    )
    app.dependency_overrides[get_llm_service] = lambda: service
    with TestClient(app) as client:
        yield client, service, test_settings
    app.dependency_overrides.clear()


def test_health_endpoint(mocked_client):
    client, _service, _settings = mocked_client
    resp = client.get("/api/health")
    assert resp.status_code == 200
    data = resp.json()
    assert data["status"] == "healthy"
    assert data["llm_total_providers"] == 3
    assert data["llm_configured_providers"] == 3


def test_system_info_and_secret_protection(mocked_client):
    client, _service, settings = mocked_client
    resp = client.get("/api/system/info")
    assert resp.status_code == 200
    body_text = json.dumps(resp.json())
    assert resp.json()["primary_llm_provider"] == "gemini"
    assert resp.json()["fallback_chain"] == ["gemini", "openrouter", "groq"]
    for secret in settings.get_secret_values():
        assert secret not in body_text


def test_llm_providers_endpoint_no_keys_exposed(mocked_client):
    client, _service, settings = mocked_client
    resp = client.get("/api/llm/providers?verify=true")
    assert resp.status_code == 200
    data = resp.json()
    assert data["primary_provider"] == "gemini"
    assert len(data["providers"]) == 3
    assert data["providers"][0]["status"] == "verified"
    body_text = json.dumps(data)
    for secret in settings.get_secret_values():
        assert secret not in body_text


def test_llm_chat_endpoint_success_and_status_tracking(mocked_client):
    client, _service, _settings = mocked_client
    chat_resp = client.post(
        "/api/llm/chat",
        json={"prompt": "Explain NVIDIA moat", "temperature": 0.4, "max_tokens": 500},
    )
    assert chat_resp.status_code == 200
    payload = chat_resp.json()
    assert payload["success"] is True
    assert payload["provider"] == "gemini"
    assert payload["fallback_used"] is False
    assert "content" in payload

    status_resp = client.get("/api/llm/status")
    assert status_resp.status_code == 200
    status_data = status_resp.json()
    assert status_data["statistics"]["total_requests"] == 1
    assert status_data["statistics"]["successful_requests"] == 1
    assert status_data["last_successful_request"]["provider"] == "gemini"


def test_llm_chat_validation_errors(mocked_client):
    client, _service, _settings = mocked_client
    resp = client.post(
        "/api/llm/chat",
        json={"prompt": "   ", "temperature": 0.7, "max_tokens": 100},
    )
    assert resp.status_code == 422

    resp_temp = client.post(
        "/api/llm/chat",
        json={"prompt": "Valid prompt", "temperature": 3.5, "max_tokens": 100},
    )
    assert resp_temp.status_code == 422


def test_llm_chat_all_providers_failed_returns_503_without_raw_secrets(test_settings):
    service = LLMMonitoringService(settings=test_settings)
    failing = [
        MockLLMProvider(
            name="gemini",
            display_name="Google Gemini",
            priority=1,
            role="Primary",
            model="gemini-2.5-flash",
            behavior=LLMProviderUnavailableError("503", provider="gemini"),
        ),
        MockLLMProvider(
            name="openrouter",
            display_name="OpenRouter",
            priority=2,
            role="First Fallback",
            model="openrouter-model",
            behavior=LLMProviderUnavailableError("503", provider="openrouter"),
        ),
        MockLLMProvider(
            name="groq",
            display_name="Groq",
            priority=3,
            role="Second Fallback",
            model="groq-model",
            behavior=LLMProviderUnavailableError("503", provider="groq"),
        ),
    ]
    service.manager = LLMManager(
        settings=test_settings,
        providers=failing,
        monitoring_service=service,
    )
    app.dependency_overrides[get_llm_service] = lambda: service
    try:
        with TestClient(app) as client:
            resp = client.post(
                "/api/llm/chat",
                json={"prompt": "Analyze macro liquidity", "temperature": 0.5, "max_tokens": 200},
            )
            assert resp.status_code == 503
            body = json.dumps(resp.json())
            assert "all_providers_failed" in body
            for secret in test_settings.get_secret_values():
                assert secret not in body
    finally:
        app.dependency_overrides.clear()
