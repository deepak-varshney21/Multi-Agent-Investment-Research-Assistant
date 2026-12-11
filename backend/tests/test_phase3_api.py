"""Phase 3 FastAPI Endpoints Validation Tests (Authenticated & DB-Backed)."""

import asyncio
import pytest
from fastapi.testclient import TestClient

from backend.core.config import Settings, get_settings
from backend.db.session import dispose_db_engine, init_db_engine, init_db_tables
import backend.main as main_module
from backend.main import app
from backend.services.llm_service import LLMMonitoringService
from backend.services.research_service import (
    ResearchOrchestrationService,
    get_research_service,
)
from backend.tests.conftest import MockLLMProvider
from backend.tests.test_phase3_agents_and_graph import _smart_mock_llm_behavior


@pytest.fixture
def research_api_client(monkeypatch):
    db_settings = Settings(
        APP_NAME="The Research Desk API Test",
        APP_VERSION="1.0.0-test",
        ENVIRONMENT="test",
        DATABASE_URL="sqlite+aiosqlite:///:memory:",
        JWT_SECRET_KEY="test-jwt-secret-key-phase4-not-production",
        GEMINI_API_KEY="fake-gemini-key",
        _env_file=None,
    )
    init_db_engine(db_settings)
    asyncio.run(init_db_tables())

    llm_service = LLMMonitoringService(settings=db_settings)
    llm_service.manager.providers = [
        MockLLMProvider(
            name="gemini",
            display_name="Google Gemini",
            priority=1,
            role="Primary",
            model="gemini-2.5-flash",
            behavior=_smart_mock_llm_behavior,
        )
    ]
    research_service = ResearchOrchestrationService(llm_service=llm_service)

    async def fake_execute_run(research_id: str):
        run = research_service._runs[research_id]
        for agent in run["agents"]:
            agent["status"] = (
                "Skipped"
                if agent["id"] == "portfolio_agent" and not run["portfolio_holdings"]
                else "Completed"
            )
            agent["execution_time"] = 0.25
            agent["llm_provider"] = "gemini"
        run["status"] = "completed"
        run["progress_pct"] = 100
        run["final_report"] = {
            "company_name": run["company_name"],
            "ticker": run["ticker"],
            "research_type": run["research_type"],
            "executive_summary": "Mocked FastAPI report summary.",
            "valuation_analysis": "Mocked DCF summary.",
            "risk_assessment": "Mocked risk summary.",
            "key_findings": ["Mock finding 1"],
            "sources": [],
            "research_limitations": [],
            "partial_report": False,
            "generated_at": "2026-12-10T10:00:00Z",
        }
        await research_service._persist_final_state(research_id, run)
        return run

    monkeypatch.setattr(main_module, "settings", db_settings)
    monkeypatch.setattr(research_service, "execute_run", fake_execute_run)
    app.dependency_overrides[get_settings] = lambda: db_settings
    app.dependency_overrides[get_research_service] = lambda: research_service

    with TestClient(app) as client:
        reg = client.post(
            "/api/auth/register",
            json={
                "name": "Analyst One",
                "email": "analyst1@example.com",
                "password": "StrongPassword!123",
            },
        )
        assert reg.status_code == 201
        token = reg.json()["access_token"]
        headers = {"Authorization": f"Bearer {token}"}
        yield client, headers

    app.dependency_overrides.clear()
    asyncio.run(dispose_db_engine())


def test_research_start_status_report_and_agents_endpoints(research_api_client):
    client, headers = research_api_client

    # 1. Start background workflow
    start_resp = client.post(
        "/api/research/start",
        headers=headers,
        json={
            "company_name": "NVIDIA",
            "ticker": "nvda",
            "research_type": "complete_analysis",
            "portfolio_holdings": [],
        },
    )
    assert start_resp.status_code == 202
    start_data = start_resp.json()
    rid = start_data["research_id"]
    assert start_data["ticker"] == "NVDA"

    # 2. Check research status
    status_resp = client.get(f"/api/research/{rid}", headers=headers)
    assert status_resp.status_code == 200
    assert status_resp.json()["ticker"] == "NVDA"

    # 3. Analyze with wait=true
    analyze_resp = client.post(
        "/api/research/analyze?wait=true",
        headers=headers,
        json={
            "company_name": "Microsoft",
            "ticker": "MSFT",
            "research_type": "complete_analysis",
            "portfolio_holdings": [{"ticker": "MSFT", "quantity": 5, "average_price": 400}],
        },
    )
    assert analyze_resp.status_code == 202
    rid2 = analyze_resp.json()["research_id"]

    # 4. Retrieve final report
    report_resp = client.get(f"/api/research/{rid2}/report", headers=headers)
    assert report_resp.status_code == 200
    assert report_resp.json()["report"]["ticker"] == "MSFT"

    # 5. Agent monitoring status & logs
    agents_resp = client.get(f"/api/agents/status?research_id={rid2}", headers=headers)
    assert agents_resp.status_code == 200
    assert len(agents_resp.json()["agents"]) == 7

    logs_resp = client.get(f"/api/agents/logs?research_id={rid2}", headers=headers)
    assert logs_resp.status_code == 200
    assert len(logs_resp.json()["logs"]) >= 1


def test_research_start_validation_rejects_bad_inputs(research_api_client):
    client, headers = research_api_client
    resp = client.post(
        "/api/research/start",
        headers=headers,
        json={
            "company_name": "  ",
            "ticker": "INVALID TICKER!",
            "research_type": "complete_analysis",
        },
    )
    assert resp.status_code == 422


def test_missing_research_id_returns_404(research_api_client):
    client, headers = research_api_client
    resp = client.get("/api/research/run-does-not-exist", headers=headers)
    assert resp.status_code == 404
