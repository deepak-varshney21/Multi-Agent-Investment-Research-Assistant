# Testing Guide — The Research Desk

## 1. Backend Test Suite (`pytest`)

All unit and API integration tests mock external LLMs, Yahoo Finance, Tavily, NewsAPI, and use an isolated in-memory SQLite database so paid API credits are never consumed.

```powershell
# Run full backend unit & integration suite
.\backend\.venv\Scripts\python.exe -m pytest backend\tests -v

# Optional live LLM integration test (uses .env credentials)
$env:RUN_LIVE_LLM_TESTS="1"
.\backend\.venv\Scripts\python.exe -m pytest backend\tests\test_integration_live.py -v
```

### Coverage Summary
- `test_llm_manager.py` — Primary Gemini success, Gemini→OpenRouter fallback, Gemini+OpenRouter→Groq fallback, all-provider failure, invalid config, non-retryable auth errors, timeout/rate-limit retries, null token representation, secret log redaction.
- `test_api_endpoints.py` — `/api/health`, `/api/system/info`, `/api/llm/providers`, `/api/llm/status`, `/api/llm/chat`, validation errors, secret protection.
- `test_phase3_agents_and_graph.py` — Deterministic financial calculations, news deduplication, invalid ticker handling, parallel `financial_agent` + `news_agent` execution, conditional `portfolio_agent` execution, LLM fallback inside LangGraph, partial report recovery.
- `test_phase3_api.py` — Authenticated research start/analyze/status/report/agents endpoints and input validation.
- `test_phase4_production.py` — Registration, login, refresh token rotation, logout revocation, preferences sync, user isolation, DB persistence across simulated restart, watchlist CRUD & duplicate prevention, `/api/ready` DB disconnection handling, and security headers.

## 2. Frontend Test Suite (`vitest`)

```bash
# Run frontend unit & integration tests
npm test

# Verify production bundle
npm run build
```
