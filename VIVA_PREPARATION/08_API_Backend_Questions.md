# 08. API Endpoints & Backend Viva Questions

All routers are mounted under `/api` in [backend/main.py](file:///c:/Users/ACER/Documents/Projects/Multi-Agent%20Investment%20Research%20Assistant/backend/main.py).

## Complete Inventory of Actual FastAPI Endpoints

### 1. Health & System (`health.py`, `system.py`)
| Method | URL | Auth | Purpose & Params | Response Format |
| :--- | :--- | :--- | :--- | :--- |
| `GET` | `/api/health` | No | Liveness probe + uptime + configured LLM count | `HealthResponse` (`status="healthy"`, `uptime_seconds`, `llm_configured_providers`, `llm_total_providers`) |
| `GET` | `/api/ready` | No | Readiness probe running `SELECT 1` DB check | `{status: "ready", database: "connected", timestamp}` or HTTP `503` |
| `GET` | `/api/system/info` | No | App metadata, fallback chain & boolean integration flags (no secrets) | `SystemInfoResponse` (`app_name`, `version`, `phase`, `primary_llm_provider`, `fallback_chain`, `integrations`) |

### 2. Authentication (`auth.py`)
| Method | URL | Auth | Request Params / Body | Response Format |
| :--- | :--- | :--- | :--- | :--- |
| `POST` | `/api/auth/register` | No | Body: `UserRegisterRequest` (`name`, `email`, `password`) | `201 Created` → `AuthTokenResponse` (`access_token`, `refresh_token`, `expires_in`, `user`) |
| `POST` | `/api/auth/login` | No | Body: `UserLoginRequest` (`email`, `password`) | `AuthTokenResponse` (HTTP `401` on bad credentials) |
| `POST` | `/api/auth/refresh` | No | Body: `TokenRefreshRequest` (`refresh_token`) — rotates & revokes old JTI | `AuthTokenResponse` (`401` if expired/revoked) |
| `POST` | `/api/auth/logout` | Bearer JWT | Header + optional `{refresh_token}` — inserts JTIs into `revoked_tokens` | `{success: true, message: "Logged out successfully."}` |
| `GET` | `/api/auth/me` | Bearer JWT | Current authenticated user profile | `UserProfileResponse` (`id`, `name`, `email`, `preferences`, timestamps; never `hashed_password`) |
| `PUT` | `/api/auth/preferences` | Bearer JWT | Body: `UserPreferencesUpdate` (`preferences` dict) | Updated `UserProfileResponse` |

### 3. LLM Infrastructure (`llm.py`)
| Method | URL | Auth | Request Params / Body | Response Format |
| :--- | :--- | :--- | :--- | :--- |
| `GET` | `/api/llm/providers` | No | Query `verify: bool = False` | `ProvidersListResponse` (`primary_provider`, `fallback_chain`, `providers[]`) |
| `GET` | `/api/llm/status` | No | Query `verify: bool = False` | `LLMStatusResponse` (stats, health per provider, `recent_events`, `last_successful_request`) |
| `POST` | `/api/llm/chat` | No | Body: `LLMChatRequest` (`prompt`, `temperature`, `max_tokens`) | `StandardLLMResponse` (`success`, `provider`, `model`, `content`, `execution_time`, `fallback_used`, `usage`) or HTTP `400`/`502`/`503` |

### 4. Multi-Agent Research & History (`research.py`) & Agent Monitoring (`agents.py`)
| Method | URL | Auth | Request Params / Body | Response Format |
| :--- | :--- | :--- | :--- | :--- |
| `POST` | `/api/research/start` | Bearer JWT | Body: `ResearchStartRequest` (`company_name`, `ticker`, `exchange`, `research_type`, `portfolio_holdings[]`) | `202 Accepted` → `ResearchStartResponse` (`research_id`, `status`, `duplicate_reused`) |
| `POST` | `/api/research/analyze` | Bearer JWT | Same body + Query `wait: bool = False` (await full run if `true`, else background) | `202 Accepted` → `ResearchStartResponse` |
| `GET` | `/api/research/history` | Bearer JWT | Query: `page`, `page_size`, `search`, `status`, `research_type`, `date_from`, `date_to` | Paginated user-scoped run list |
| `GET` | `/api/research/history/{research_id}` | Bearer JWT | Path: `research_id` | `ResearchRunStatusResponse` (with all 7 agent outputs + final report) |
| `DELETE` | `/api/research/history/{research_id}` | Bearer JWT | Path: `research_id` | `{success: true, deleted_id}` |
| `GET` | `/api/research/{research_id}` | Bearer JWT | Path: `research_id` | `ResearchRunStatusResponse` |
| `GET` | `/api/research/{research_id}/report` | Bearer JWT | Path: `research_id` | `{research_id, status, report, agent_outputs, errors}` (`202` if still running) |
| `GET` | `/api/research/{research_id}/stream` | JWT Header or `?token=` | SSE stream (`text/event-stream`) emitting `agent_update` & `workflow_complete` | StreamingResponse |
| `GET` | `/api/agents/status` | Bearer JWT | Query `research_id` (optional) | `AgentsStatusResponse` (`workflow_status`, `progress_pct`, `agents[7]`) |
| `GET` | `/api/agents/logs` | Bearer JWT | Query `research_id` (optional) | `AgentsLogsResponse` (`logs[]`) |

### 5. Watchlist & Analytics (`watchlist.py`, `analytics.py`)
| Method | URL | Auth | Request Params / Body | Response Format |
| :--- | :--- | :--- | :--- | :--- |
| `GET` | `/api/watchlist` | Bearer JWT | Query `include_quotes: bool = True` | `WatchlistListResponse` (`items[]` enriched concurrently via `yfinance`) |
| `POST` | `/api/watchlist` | Bearer JWT | Body: `WatchlistAddRequest` (`company_name`, `ticker_symbol`, `exchange`, `sector`) | `201 Created` → `WatchlistItemResponse` (`409` on duplicate ticker) |
| `DELETE` | `/api/watchlist/{ticker_symbol}` | Bearer JWT | Path: `ticker_symbol` | `{success: true, deleted_ticker}` |
| `GET` | `/api/analytics/dashboard` | Bearer JWT | — | Counts (`total_reports`, `companies_analyzed`, `watchlist_count`), `recent_research`, `llm_status` |
| `GET` | `/api/analytics/financials/{ticker}` | Bearer JWT | Path `ticker`, Query `basis` (`annual` \| `quarterly`) | `{ticker, company_name, sector, basis, metrics, statements}` |
| `POST` | `/api/analytics/portfolio` | Bearer JWT | Body: `{holdings: PortfolioHoldingInput[]}` | Full `PortfolioTool` metrics JSON |

---

## Core Backend & API Viva Concepts

1. **What is an API?** Application Programming Interface—a contract allowing two software components (our React frontend and FastAPI backend) to exchange structured data.
2. **What is a REST API?** Representational State Transfer over HTTP using stateless requests, standard HTTP verbs (`GET`, `POST`, `PUT`, `DELETE`), resource URLs (`/api/watchlist/NVDA`), and JSON payloads.
3. **GET vs POST:** `GET` retrieves data safely without modifying server state (parameters in URL/query string, e.g., `GET /api/llm/status?verify=true`). `POST` submits data in the request body to create resources or trigger actions (e.g., `POST /api/research/start`).
4. **What is JSON?** JavaScript Object Notation—lightweight, human-readable key-value text format used for API requests, responses, and structured LLM outputs.
5. **What is HTTP?** Hypertext Transfer Protocol—stateless request-response protocol with methods and status codes (`200 OK`, `201 Created`, `202 Accepted`, `401 Unauthorized`, `409 Conflict`, `422 Validation Error`, `429 Too Many Requests`, `503 Service Unavailable`).
6. **What is CORS?** Cross-Origin Resource Sharing—browser security rule blocking frontend JS on `http://localhost:5173` (or Vercel) from calling backend `http://localhost:8000` unless the server explicitly permits the origin via `CORSMiddleware` (`allow_origins=settings.cors_origins_list`).
7. **What is Pydantic?** Python library using type hints for runtime validation, serialization, and automatic OpenAPI schema generation (`BaseModel` for API schemas, `BaseSettings` + `SecretStr` for `.env` config).
8. **What is Asynchronous Programming?** Non-blocking `async/await` execution on an event loop (`asyncio`). Crucial here because LLM calls, Tavily/NewsAPI `httpx` requests, `asyncio.to_thread()` `yfinance` calls, parallel LangGraph agents, and SSE streams run without freezing FastAPI for other users.
9. **What is Exception Handling?** Catching errors cleanly (`try/except` + FastAPI `@app.exception_handler`) so provider timeouts trigger fallback and database/validation errors return clean JSON with `request_id` instead of crashing or leaking secrets.
10. **What is Environment Configuration?** Storing deployment-specific settings (`DATABASE_URL`, API keys, `CORS_ORIGINS`, model names) in `.env` / host env vars via `Settings(BaseSettings)` rather than hardcoding them in Git.
11. **What is Swagger UI?** Interactive API documentation automatically generated by FastAPI at `/docs` (`http://localhost:8000/docs`) from Pydantic schemas, letting examiners test endpoints live in the browser.
