"""Phase 4 Production Tests: Auth, DB Persistence, Ownership Isolation, Watchlist, History & Security."""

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
def prod_client(monkeypatch):
    db_settings = Settings(
        APP_NAME="The Research Desk Prod Test",
        APP_VERSION="1.0.0-test",
        ENVIRONMENT="test",
        DATABASE_URL="sqlite+aiosqlite:///:memory:",
        JWT_SECRET_KEY="test-phase4-jwt-secret-key-isolated",
        GEMINI_API_KEY="fake-gemini-key",
        RATE_LIMIT_REQUESTS=500,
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
            agent["execution_time"] = 0.2
            agent["llm_provider"] = "gemini"
        run["status"] = "completed"
        run["progress_pct"] = 100
        run["execution_time"] = 1.4
        run["final_report"] = {
            "company_name": run["company_name"],
            "ticker": run["ticker"],
            "research_type": run["research_type"],
            "executive_summary": f"Persisted report summary for {run['ticker']}.",
            "valuation_analysis": "DCF model completed.",
            "risk_assessment": "Moderate geopolitical exposure.",
            "key_findings": ["Persisted finding A"],
            "sources": [{"title": "Yahoo Finance", "url": "https://finance.yahoo.com", "source_type": "market_data"}],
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
        yield client, research_service

    app.dependency_overrides.clear()
    asyncio.run(dispose_db_engine())


def _register_user(client: TestClient, name: str, email: str, password: str = "SecurePass!123"):
    resp = client.post(
        "/api/auth/register",
        json={"name": name, "email": email, "password": password},
    )
    assert resp.status_code == 201
    return resp.json()


def test_auth_register_login_refresh_logout_and_preferences(prod_client):
    client, _ = prod_client

    # Register
    reg = _register_user(client, "Alice Analyst", "alice@example.com")
    assert "hashed_password" not in reg["user"]
    assert reg["user"]["email"] == "alice@example.com"
    access_headers = {"Authorization": f"Bearer {reg['access_token']}"}

    # Duplicate email rejected
    dup = client.post(
        "/api/auth/register",
        json={"name": "Alice 2", "email": "alice@example.com", "password": "SecurePass!123"},
    )
    assert dup.status_code == 409

    # Wrong password rejected
    bad_login = client.post(
        "/api/auth/login",
        json={"email": "alice@example.com", "password": "WrongPassword"},
    )
    assert bad_login.status_code == 401

    # Valid login
    login = client.post(
        "/api/auth/login",
        json={"email": "alice@example.com", "password": "SecurePass!123"},
    )
    assert login.status_code == 200
    tokens = login.json()

    # /me endpoint & preferences persistence
    me = client.get("/api/auth/me", headers=access_headers)
    assert me.status_code == 200
    assert me.json()["name"] == "Alice Analyst"

    pref = client.put(
        "/api/auth/preferences",
        headers=access_headers,
        json={"preferences": {"preferredProvider": "OpenRouter", "compactDensity": True}},
    )
    assert pref.status_code == 200
    assert pref.json()["preferences"]["preferredProvider"] == "OpenRouter"

    # Refresh token rotation
    ref = client.post("/api/auth/refresh", json={"refresh_token": tokens["refresh_token"]})
    assert ref.status_code == 200
    new_tokens = ref.json()
    assert new_tokens["access_token"] != tokens["access_token"]

    # Reusing rotated refresh token fails
    reuse_ref = client.post("/api/auth/refresh", json={"refresh_token": tokens["refresh_token"]})
    assert reuse_ref.status_code == 401

    # Logout revokes access & refresh token
    logout = client.post(
        "/api/auth/logout",
        headers={"Authorization": f"Bearer {new_tokens['access_token']}"},
        json={"refresh_token": new_tokens["refresh_token"]},
    )
    assert logout.status_code == 200

    # Revoked access token rejected
    me_after = client.get(
        "/api/auth/me",
        headers={"Authorization": f"Bearer {new_tokens['access_token']}"},
    )
    assert me_after.status_code == 401


def test_protected_routes_require_auth_and_enforce_user_isolation(prod_client):
    client, research_service = prod_client

    # Unauthenticated access rejected
    assert client.get("/api/research/history").status_code == 401
    assert client.get("/api/watchlist").status_code == 401
    assert client.get("/api/agents/status").status_code == 401

    user_a = _register_user(client, "User A", "usera@example.com")
    user_b = _register_user(client, "User B", "userb@example.com")
    headers_a = {"Authorization": f"Bearer {user_a['access_token']}"}
    headers_b = {"Authorization": f"Bearer {user_b['access_token']}"}

    # User A creates research
    res = client.post(
        "/api/research/analyze?wait=true",
        headers=headers_a,
        json={
            "company_name": "NVIDIA Corporation",
            "ticker": "NVDA",
            "exchange": "NASDAQ",
            "research_type": "complete_analysis",
            "portfolio_holdings": [],
        },
    )
    assert res.status_code == 202
    rid = res.json()["research_id"]

    # User B cannot view, fetch report, or delete User A's research
    assert client.get(f"/api/research/{rid}", headers=headers_b).status_code == 404
    assert client.get(f"/api/research/{rid}/report", headers=headers_b).status_code == 404
    assert client.get(f"/api/research/history/{rid}", headers=headers_b).status_code == 404
    assert client.delete(f"/api/research/history/{rid}", headers=headers_b).status_code == 404

    # Simulate application restart by clearing in-memory run cache!
    research_service._runs.clear()
    research_service._run_order.clear()

    # User A still retrieves full research & report from PostgreSQL/SQLAlchemy persistence
    hist = client.get("/api/research/history?search=NVDA&page=1&page_size=5", headers=headers_a)
    assert hist.status_code == 200
    assert hist.json()["total"] == 1
    assert hist.json()["runs"][0]["ticker"] == "NVDA"

    persisted_rep = client.get(f"/api/research/{rid}/report", headers=headers_a)
    assert persisted_rep.status_code == 200
    assert persisted_rep.json()["report"]["executive_summary"] == "Persisted report summary for NVDA."

    # User A deletes own record
    del_resp = client.delete(f"/api/research/history/{rid}", headers=headers_a)
    assert del_resp.status_code == 200
    assert client.get("/api/research/history", headers=headers_a).json()["total"] == 0


def test_watchlist_crud_duplicates_and_isolation(prod_client):
    client, _ = prod_client
    user_a = _register_user(client, "Watch A", "watcha@example.com")
    user_b = _register_user(client, "Watch B", "watchb@example.com")
    headers_a = {"Authorization": f"Bearer {user_a['access_token']}"}
    headers_b = {"Authorization": f"Bearer {user_b['access_token']}"}

    add = client.post(
        "/api/watchlist",
        headers=headers_a,
        json={"company_name": "NVIDIA Corporation", "ticker_symbol": "NVDA", "exchange": "NASDAQ", "sector": "Semiconductors"},
    )
    assert add.status_code == 201
    assert add.json()["ticker_symbol"] == "NVDA"

    # Duplicate prevented
    dup = client.post(
        "/api/watchlist",
        headers=headers_a,
        json={"company_name": "NVIDIA Corporation", "ticker_symbol": "NVDA"},
    )
    assert dup.status_code == 409

    # User B has empty watchlist
    list_b = client.get("/api/watchlist?include_quotes=false", headers=headers_b)
    assert list_b.status_code == 200
    assert list_b.json()["total"] == 0

    # User A removes NVDA
    rem = client.delete("/api/watchlist/NVDA", headers=headers_a)
    assert rem.status_code == 200
    assert client.get("/api/watchlist?include_quotes=false", headers=headers_a).json()["total"] == 0


def test_readiness_security_headers_and_request_id(prod_client):
    client, _ = prod_client
    ready = client.get("/api/ready")
    assert ready.status_code == 200
    assert ready.json()["database"] == "connected"
    assert "X-Request-ID" in ready.headers
    assert ready.headers["X-Content-Type-Options"] == "nosniff"
    assert ready.headers["X-Frame-Options"] == "DENY"


def test_database_disconnection_graceful_readiness(prod_client, monkeypatch):
    client, _ = prod_client
    async def fake_check_db():
        return False

    monkeypatch.setattr("backend.api.routes.health.check_db_connection", fake_check_db)
    resp = client.get("/api/ready")
    assert resp.status_code == 503
    assert resp.json()["database"] == "unreachable"
