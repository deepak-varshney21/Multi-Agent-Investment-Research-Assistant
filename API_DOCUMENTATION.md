# API Documentation — The Research Desk

Base URL (local): `http://localhost:8000`
Interactive OpenAPI docs: `/docs` (Swagger UI) and `/redoc` (ReDoc).

---

## 1. Health & System

| Method | Endpoint | Auth | Description |
| :--- | :--- | :--- | :--- |
| `GET` | `/api/health` | Public | Liveness probe with uptime and configured LLM provider count |
| `GET` | `/api/ready` | Public | Readiness probe verifying PostgreSQL/DB connectivity (`SELECT 1`) |
| `GET` | `/api/system/info` | Public | Version, environment, CORS origins, and boolean integration flags |

---

## 2. Authentication (`/api/auth`)

| Method | Endpoint | Auth | Description |
| :--- | :--- | :--- | :--- |
| `POST` | `/api/auth/register` | Public | Register account (`name`, `email`, `password >= 8`), returns access + refresh tokens |
| `POST` | `/api/auth/login` | Public | Authenticate credentials, returns access + refresh tokens |
| `POST` | `/api/auth/refresh` | Public | Rotate refresh token and issue fresh token pair |
| `POST` | `/api/auth/logout` | Bearer | Revoke active access & refresh tokens |
| `GET` | `/api/auth/me` | Bearer | Return authenticated user profile & preferences |
| `PUT` | `/api/auth/preferences` | Bearer | Persist user preferences JSON |

---

## 3. Multi-Agent Research & History (`/api/research`)

All `/api/research/*` endpoints require Bearer JWT authentication and isolate records strictly by `user_id`.

| Method | Endpoint | Description |
| :--- | :--- | :--- |
| `POST` | `/api/research/start` | Dispatch background LangGraph workflow (`company_name`, `ticker`, `exchange`, `research_type`, `portfolio_holdings`); returns `202` with `research_id` |
| `POST` | `/api/research/analyze` | Start LangGraph workflow (`?wait=true` awaits completion) |
| `GET` | `/api/research/history` | Paginated, searchable, filterable history (`page`, `page_size`, `search`, `status`, `research_type`, `date_from`, `date_to`) |
| `GET` | `/api/research/history/{research_id}` | Full persisted research run detail & agent outputs |
| `DELETE` | `/api/research/history/{research_id}` | Delete user's own research run & cascading report/executions |
| `GET` | `/api/research/{research_id}` | Poll live execution status, progress %, and agent telemetry |
| `GET` | `/api/research/{research_id}/report` | Retrieve final synthesized report and per-agent outputs |
| `GET` | `/api/research/{research_id}/stream` | Server-Sent Events (SSE) live stream (`?token=<access_token>` supported for `EventSource`) |

---

## 4. Agent & LLM Monitoring

| Method | Endpoint | Auth | Description |
| :--- | :--- | :--- | :--- |
| `GET` | `/api/agents/status` | Bearer | Latest or `?research_id=` status of all 7 agents |
| `GET` | `/api/agents/logs` | Bearer | Chronological execution logs for user's run |
| `GET` | `/api/llm/providers` | Public | Provider priority (`gemini -> openrouter -> groq`) & `?verify=true` connectivity probe |
| `GET` | `/api/llm/status` | Public | Live request counts, token totals, fallback activations, and recent events |
| `POST` | `/api/llm/chat` | Public | Direct inference through centralized `LLMManager` |

---

## 5. Watchlist & Analytics

| Method | Endpoint | Auth | Description |
| :--- | :--- | :--- | :--- |
| `GET` | `/api/watchlist` | Bearer | User's saved watchlist enriched with live Yahoo Finance quotes |
| `POST` | `/api/watchlist` | Bearer | Add ticker (enforces per-user uniqueness, returning `409` on duplicate) |
| `DELETE` | `/api/watchlist/{ticker}` | Bearer | Remove ticker from user's watchlist |
| `GET` | `/api/analytics/dashboard` | Bearer | User's persisted report counts, watchlist count, recent runs, and LLM summary |
| `GET` | `/api/analytics/financials/{ticker}` | Bearer | Live Yahoo Finance statements & Python-computed financial metrics (`?basis=annual\|quarterly`) |
| `POST` | `/api/analytics/portfolio` | Bearer | Live Python/Pandas/NumPy portfolio weights, sector concentration, volatility & Sharpe |
