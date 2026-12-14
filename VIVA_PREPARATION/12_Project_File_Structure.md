# 12. Complete Project File Structure & File Guide

Every path below was verified directly in the repository (`git ls-files`).

## 1. Root & Configuration Files
- [package.json](file:///c:/Users/ACER/Documents/Projects/Multi-Agent%20Investment%20Research%20Assistant/package.json) — Frontend dependencies, Vite/Vitest scripts (`dev`, `build`, `preview`, `test`).
- [package-lock.json](file:///c:/Users/ACER/Documents/Projects/Multi-Agent%20Investment%20Research%20Assistant/package-lock.json) — Locked npm dependency tree for reproducible Vercel/Docker builds.
- [vite.config.js](file:///c:/Users/ACER/Documents/Projects/Multi-Agent%20Investment%20Research%20Assistant/vite.config.js) — `@` alias (`./src`), Vitest JSDOM test setup, and Rollup vendor chunking.
- [vercel.json](file:///c:/Users/ACER/Documents/Projects/Multi-Agent%20Investment%20Research%20Assistant/vercel.json) — Vercel Vite framework preset, `npm install --include=dev`, `dist` output, SPA rewrite rules.
- [tailwind.config.js](file:///c:/Users/ACER/Documents/Projects/Multi-Agent%20Investment%20Research%20Assistant/tailwind.config.js) & [postcss.config.js](file:///c:/Users/ACER/Documents/Projects/Multi-Agent%20Investment%20Research%20Assistant/postcss.config.js) — Tailwind dark-theme styling & CSS processing.
- [index.html](file:///c:/Users/ACER/Documents/Projects/Multi-Agent%20Investment%20Research%20Assistant/index.html) — SPA HTML root mounting `#root` from `src/main.jsx`.
- [alembic.ini](file:///c:/Users/ACER/Documents/Projects/Multi-Agent%20Investment%20Research%20Assistant/alembic.ini) — Alembic database migration configuration.
- [docker-compose.yml](file:///c:/Users/ACER/Documents/Projects/Multi-Agent%20Investment%20Research%20Assistant/docker-compose.yml) — Multi-service orchestration (`postgres`, `backend`, `frontend`) on private bridge network.
- [.env.example](file:///c:/Users/ACER/Documents/Projects/Multi-Agent%20Investment%20Research%20Assistant/.env.example), [.env.production.example](file:///c:/Users/ACER/Documents/Projects/Multi-Agent%20Investment%20Research%20Assistant/.env.production.example), [backend/.env.example](file:///c:/Users/ACER/Documents/Projects/Multi-Agent%20Investment%20Research%20Assistant/backend/.env.example) — Safe credential templates (real `.env` is gitignored).
- Project Docs: `README.md`, `ARCHITECTURE.md`, `DATABASE_SCHEMA.md`, `API_DOCUMENTATION.md`, `AWS_DEPLOYMENT.md`, `DOCKER_SETUP.md`, `SECURITY.md`, `TESTING.md`.

## 2. Backend Core, Database & Infrastructure (`backend/`)
- [backend/main.py](file:///c:/Users/ACER/Documents/Projects/Multi-Agent%20Investment%20Research%20Assistant/backend/main.py) — FastAPI `create_app()`, `lifespan` startup/shutdown, exception handlers, middlewares, `/api` router mounting.
- [backend/requirements.txt](file:///c:/Users/ACER/Documents/Projects/Multi-Agent%20Investment%20Research%20Assistant/backend/requirements.txt) — Python dependencies.
- [backend/Dockerfile](file:///c:/Users/ACER/Documents/Projects/Multi-Agent%20Investment%20Research%20Assistant/backend/Dockerfile) — Production Python Uvicorn container image.
- **Core (`backend/core/`):**
  - `config.py` — `Settings(BaseSettings)` managing `SecretStr` API keys, JWT settings, PostgreSQL/SQLite URLs, and CORS origins.
  - `security.py` — Argon2id password hashing + `PyJWT` access/refresh token creation & decoding.
  - `middleware.py` — `RequestContextAndSecurityMiddleware` (`X-Request-ID`, payload limits, security headers) and `SlidingWindowRateLimiterMiddleware`.
  - `logging.py` — Structured logging with secret-redaction filter.
- **Database (`backend/db/`):**
  - `models.py` — SQLAlchemy ORM models (`User`, `Research`, `AgentExecution`, `ResearchReport`, `Watchlist`, `RevokedToken`).
  - `session.py` — Async engine builder, connection pooling, `get_db` dependency, and `SELECT 1` readiness probe.
  - `migrations/` — Alembic `env.py` and `0001_initial_schema.py`.

## 3. Centralized LLM Layer (`backend/llm/`)
- `llm_manager.py` — `LLMManager` orchestrating priority routing (`Gemini → OpenRouter → Groq`), Tenacity retries, and `AllProvidersFailedError`.
- `config.py` — `ProviderSpec` dataclass and `build_provider_specs()`.
- `exceptions.py` — Typed `LLMError` hierarchy distinguishing retryable/fallback-eligible errors from non-fallback auth/config errors.
- `providers/`: `base.py` (`BaseLLMProvider`, `classify_provider_exception`, `extract_token_usage`), `gemini_provider.py`, `openrouter_provider.py`, `groq_provider.py`.

## 4. Multi-Agent System, LangGraph, Schemas & Tools (`backend/`)
- **Agents (`backend/agents/`):** `base.py` (`invoke_structured_llm` with JSON-repair), `research_agent.py`, `financial_agent.py`, `news_agent.py`, `risk_agent.py`, `valuation_agent.py`, `portfolio_agent.py`, `report_agent.py`.
- **LangGraph (`backend/graph/`):**
  - `state.py` — `ResearchState` TypedDict with `_merge_dicts` and `operator.add` reducers.
  - `nodes.py` — `ResearchGraphNodes` binding the 7 agents + `skip_portfolio_node` + telemetry `_emit()`.
  - `routing.py` — `route_after_valuation()` conditional edge.
  - `workflow.py` — `build_research_workflow()` compiling the `StateGraph`.
- **Tools (`backend/tools/`):** `company_info_tool.py`, `financial_data_tool.py`, `financial_metrics.py`, `news_tool.py`, `search_tool.py`, `valuation_tool.py`, `portfolio_tool.py`.
- **Domain Schemas (`backend/schemas/`):** `research_schema.py`, `financial_schema.py`, `news_schema.py`, `risk_schema.py`, `valuation_schema.py`, `portfolio_schema.py`, `report_schema.py`.

## 5. FastAPI API Routes, API Schemas & Services (`backend/`)
- **Dependencies:** `backend/api/deps.py` (`get_current_user`, `get_current_user_sse` checking `RevokedToken`).
- **Routes (`backend/api/routes/`):** `health.py`, `auth.py`, `system.py`, `llm.py`, `research.py`, `agents.py`, `watchlist.py`, `analytics.py`.
- **API Schemas (`backend/api/schemas/`):** `auth_schema.py`, `common_schema.py`, `llm_schema.py`, `research_api_schema.py`, `watchlist_schema.py`.
- **Services (`backend/services/`):** `llm_service.py` (`LLMMonitoringService`) and `research_service.py` (`ResearchOrchestrationService`).

## 6. Frontend (`src/`) & Docker/Cloud Infra (`frontend/`, `infra/`)
- **Core (`src/`):** `App.jsx` (routes + `ProtectedRoute`), `main.jsx`, `index.css`, `context/AppContext.jsx`, `services/api.js` (JWT auto-refresh + SSE + REST calls), `layouts/DashboardLayout.jsx`.
- **Pages (`src/pages/`):** `Login.jsx`, `Register.jsx`, `Dashboard.jsx`, `NewResearch.jsx`, `ResearchHistory.jsx`, `ResearchReport.jsx`, `Watchlist.jsx`, `FinancialAnalysis.jsx`, `RiskAnalysis.jsx`, `PortfolioAnalysis.jsx`, `AgentMonitoring.jsx`, `LLMStatus.jsx`, `Settings.jsx`.
- **Components (`src/components/`):** `layout/` (`Navbar`, `Sidebar`), `common/` (`StatCard`, `ChartCard`, `ChartTooltip`, `DataTable`, `StatusBadge`, `SearchBar`, `FilterDropdown`, `LoadingState`, `EmptyState`, `ConfirmationDialog`, `PageHeader`, `ToastContainer`), `agents/` (`AgentCard`, `AgentTimeline`), `research/` (`ReportDetailDialog`), `auth/` (`ProtectedRoute`), `ui/` (`button`, `card`, `dialog`, `input`, `progress`, `switch`, `tooltip`).
- **Utilities & Fallback Demo Data:** `src/utils/cn.js`, `src/utils/formatters.js`, `src/data/mock*.js` (reference options + offline agent fallback).
- **Container & AWS IaC:** `frontend/Dockerfile`, `frontend/nginx.conf`, `infra/ecs/backend-task-definition.json`, `infra/terraform/*.tf` (`main.tf`, `network.tf`, `ecs.tf`, `rds.tf`, `s3_cloudfront.tf`, `secrets.tf`, `variables.tf`, `outputs.tf`).

## 7. Automated Tests
- **Backend (`backend/tests/`):** `conftest.py`, `test_api_endpoints.py`, `test_llm_manager.py`, `test_phase3_agents_and_graph.py`, `test_phase3_api.py`, `test_phase4_production.py`, `test_integration_live.py`.
- **Frontend (`src/`):** `src/__tests__/app.test.jsx`, `src/test/setup.js`.
