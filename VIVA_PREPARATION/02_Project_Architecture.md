# 02. Complete Project Architecture

## 1. Frontend Architecture
- **Framework & Build:** React 19 (`src/main.jsx`, `src/App.jsx`) bundled by Vite (`vite.config.js` with manual vendor chunks for `react-vendor`, `charts-vendor`, `motion-vendor`).
- **Routing & Auth Guard:** `BrowserRouter` (`react-router-dom`) with public routes (`/login`, `/register`) and protected routes wrapped in `<ProtectedRoute>` + `<DashboardLayout>` (`Sidebar` + `Navbar` + main outlet).
- **Global State (`src/context/AppContext.jsx`):** Manages authenticated `user`, `authLoading`, `activeResearchId`, `settings` (synced to both `localStorage` and `PUT /api/auth/preferences`), and toast notifications.
- **Centralized API Client (`src/services/api.js`):** Wraps `fetch` with automatic `Authorization: Bearer <access_token>` injection, single-flight refresh-token rotation (`tryRefreshTokens` calling `POST /api/auth/refresh` on `401`), and `EventSource` SSE URL generation (`/api/research/{id}/stream?token=...`).

## 2. Backend Architecture
- **Web Framework (`backend/main.py`):** FastAPI app created via `create_app()` with an async `lifespan` manager that initializes the SQLAlchemy engine/tables on startup and gracefully cancels background tasks + disposes DB connections on shutdown.
- **Security & Observability Middleware (`backend/core/middleware.py`):**
  1. `SlidingWindowRateLimiterMiddleware`: per-IP sliding-window throttling (default `120` requests / `60s`, skipping `/api/health` and `/api/ready`).
  2. `RequestContextAndSecurityMiddleware`: assigns `X-Request-ID`, blocks payloads larger than `MAX_REQUEST_BODY_BYTES` (default 1 MB), and sets `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, and `Referrer-Policy`.
  3. `CORSMiddleware`: configured from `Settings.CORS_ORIGINS`.
- **Exception Handling:** Global FastAPI exception handlers convert `HTTPException`, `RequestValidationError`, `SQLAlchemyError`, and unhandled exceptions into sanitized JSON envelopes with `request_id` (no raw stack traces or secrets leaked).
- **Service & Data Layers:**
  - `backend/services/llm_service.py`: singleton `LLMMonitoringService` wrapping `LLMManager`.
  - `backend/services/research_service.py`: singleton `ResearchOrchestrationService` coordinating DB persistence, duplicate-job protection, `asyncio.create_task` background runs, and SSE subscriber queues.
  - `backend/db/session.py` & `backend/db/models.py`: async SQLAlchemy 2.0 (`postgresql+asyncpg` or `sqlite+aiosqlite`) + Alembic migrations (`backend/db/migrations/`).

## 3. Frontend–Backend Communication & API Request-Response Lifecycle
1. User interacts with a React page (e.g., `NewResearch.jsx`).
2. `apiService.request()` sends an HTTP JSON request to `${VITE_API_BASE_URL}/api/...` with `Bearer <access_token>`.
3. FastAPI middlewares check rate limit, payload size, CORS, and attach `X-Request-ID`.
4. Route dependency `get_current_user` (`backend/api/deps.py`) verifies JWT signature/expiry via `PyJWT`, checks `RevokedToken` table in DB, and loads the `User`.
5. Pydantic schema validates request input (e.g., `ResearchStartRequest` normalizes ticker and rejects blank company names).
6. For long research runs, `POST /api/research/start` creates `Research` + 7 `AgentExecution` DB rows, starts `asyncio.create_task(service.execute_run(research_id))`, and returns HTTP `202 Accepted` immediately.
7. Frontend opens an SSE connection (`EventSource` to `GET /api/research/{id}/stream?token=...`) and polls status as backup (`3s` interval) until `workflow_complete`.

## 4. Overall System Architecture Diagram

```mermaid
flowchart TB
    subgraph FE["Frontend (React 19 + Vite + Tailwind + Recharts)"]
        UI["13 Pages (Dashboard, NewResearch, AgentMonitoring, LLMStatus, etc.)"]
        CTX["AppContext (Auth, Settings, Toasts)"]
        API["src/services/api.js (JWT Bearer + Auto-Refresh + SSE)"]
        UI --> CTX --> API
    end

    subgraph BE["Backend (FastAPI + Uvicorn + Middleware)"]
        MW["Rate Limiter -> RequestID & Security Headers -> CORS"]
        ROUTES["/api/auth, /api/research, /api/agents, /api/analytics, /api/watchlist, /api/llm, /api/health"]
        SVC["ResearchOrchestrationService & LLMMonitoringService"]
        MW --> ROUTES --> SVC
    end

    subgraph AI["Multi-Agent Engine (LangGraph + Tools)"]
        LG["StateGraph(ResearchState)"]
        TOOLS["Python Tools: yfinance, Pandas/NumPy, Tavily, NewsAPI"]
        LLMM["Centralized LLMManager (Tenacity Retry + Fallback)"]
        LG --> TOOLS
        LG --> LLMM
    end

    subgraph EXT["External APIs & Providers"]
        LLM1["1. Google Gemini (Primary)"]
        LLM2["2. OpenRouter (1st Fallback)"]
        LLM3["3. Groq (2nd Fallback)"]
        DATA["Yahoo Finance | Tavily Search | NewsAPI"]
    end

    subgraph DB["Persistence Layer (SQLAlchemy Async + Alembic)"]
        PG["PostgreSQL (Prod/Docker) / SQLite (Local/Test): users, research, agent_executions, research_reports, watchlist, revoked_tokens"]
    end

    API -- "HTTPS REST + SSE" --> MW
    SVC --> LG
    SVC --> PG
    LLMM --> LLM1 --> LLM2 --> LLM3
    TOOLS --> DATA
```

## 5. Actual LangGraph Agent Workflow Diagram

```mermaid
flowchart TD
    S(["START"]) --> R["1. research_agent<br/>(CompanyInfoTool + TavilySearchTool + LLM)"]
    R --> F["2. financial_agent<br/>(FinancialDataTool + Python financial_metrics + LLM)"]
    R --> N["3. news_agent<br/>(NewsTool: NewsAPI + Tavily + Dedup + LLM)"]
    F --> RK["4. risk_agent<br/>(LLM 8-Category Evidence-Grounded Audit)"]
    N --> RK
    RK --> V["5. valuation_agent<br/>(ValuationTool: Multiples + 5Y DCF + Sensitivity + Peers + LLM)"]
    V --> COND{"route_after_valuation<br/>portfolio_holdings provided?"}
    COND -- "Yes (len > 0)" --> P["6a. portfolio_agent<br/>(PortfolioTool: Pandas/NumPy/yfinance)"]
    COND -- "No (empty)" --> SP["6b. skip_portfolio<br/>(Status = Skipped)"]
    P --> REP["7. report_generator<br/>(FinalReportOutput Synthesis)"]
    SP --> REP
    REP --> E(["END"])
```

## 6. Shared State Management (`backend/graph/state.py`)
LangGraph passes a shared `ResearchState(TypedDict, total=False)` object through every node. Because `financial_agent` and `news_agent` run **in parallel**, plain dict overwrites would lose logs or status updates. We solve this using Python `Annotated` **reducers**:
- `agent_statuses: Annotated[Dict[str, Dict[str, Any]], _merge_dicts]` → merges status dicts from parallel nodes instead of overwriting.
- `error_info: Annotated[Dict[str, str], _merge_dicts]` → accumulates errors per agent (`{"news_agent": "..."}`).
- `source_metadata: Annotated[List[Dict[str, Any]], operator.add]` → concatenates sources from Research and News nodes.
- `execution_logs: Annotated[List[Dict[str, Any]], operator.add]` → appends chronological log entries from every node.

## 7. Complete Request-to-Report Data Flow

```mermaid
sequenceDiagram
    actor User
    participant FE as React (NewResearch.jsx)
    participant API as FastAPI (/api/research/start)
    participant DB as SQLAlchemy DB
    participant BG as Background asyncio Task (LangGraph)
    participant Tools as External Tools & LLMManager

    User->>FE: Enter Company, Ticker, Optional Holdings & Click Generate
    FE->>API: POST /api/research/start (Bearer JWT)
    API->>DB: Check active duplicate; Insert Research + 7 AgentExecution rows
    API-->>BG: asyncio.create_task(execute_run)
    API-->>FE: 202 Accepted { research_id }
    FE->>API: GET /api/research/{id}/stream?token=... (SSE)
    loop Every Agent Node
        BG->>Tools: Fetch data (yfinance/Tavily/NewsAPI) + LLMManager.generate()
        BG->>DB: Update AgentExecution & Research.progress_pct
        BG-->>FE: SSE event: agent_update (progress_pct, status, logs)
    end
    BG->>DB: Save agent_outputs_json & ResearchReport row
    BG-->>FE: SSE event: workflow_complete
    FE->>API: GET /api/research/{id}/report
    API-->>FE: Structured report JSON + agent_outputs
```

## 8. External APIs & LLM Provider Architecture Summary
- **External Data APIs (No Fallback Chain):**
  - `yfinance`: company profile, statements, stock prices, peer snapshots, 1-year historical closes (`CompanyInfoTool`, `FinancialDataTool`, `ValuationTool`, `PortfolioTool`, `watchlist.py`).
  - `Tavily Search API` (`https://api.tavily.com/search`): web research, corporate website search, and supplemental news (`TavilySearchTool`).
  - `NewsAPI` (`https://newsapi.org/v2/everything`): recent financial articles over last 14 days (`NewsTool`).
- **Centralized LLM Infrastructure (`LLMManager`):**
  - Priority order: `1. Google Gemini` → `2. OpenRouter` → `3. Groq`.
  - Transient errors (`LLMRateLimitError`, `LLMTimeoutError`, `LLMProviderUnavailableError`) retry via Tenacity (`LLM_MAX_RETRIES=2`) then fail over to the next configured provider.
  - Non-transient errors (`LLMAuthenticationError`, `LLMInvalidRequestError`, `LLMConfigurationError`) fail immediately without hiding config bugs.
