# 10. 100 University Viva Questions & Answers

The **30 most important questions** are tagged **`[HIGH PRIORITY]`** (30 total across sections A–I). All answers reflect the **actual codebase**.

---

## Section A: Project Introduction (10 Questions)

**Q1. `[HIGH PRIORITY]` What is The Research Desk?**
A full-stack multi-agent investment research assistant built with React, FastAPI, LangGraph, and SQLAlchemy/PostgreSQL where seven specialized AI agents collaborate to generate source-grounded company research reports.

**Q2. What real-world problem does your project solve?**
Retail investors and students struggle with scattered financial statements, outdated news, and single-prompt AI chatbots that hallucinate ratios and fail when one LLM API hits rate limits.

**Q3. `[HIGH PRIORITY]` How is this project different from simply asking ChatGPT about a stock?**
ChatGPT uses one prompt and guesses or uses stale knowledge. Our system runs a 7-agent LangGraph DAG, fetches live `yfinance`/NewsAPI/Tavily data, computes all ratios and DCF math deterministically in Python, enforces Pydantic schemas, and supports automatic 3-tier LLM failover (`Gemini → OpenRouter → Groq`).

**Q4. Who are the target users of this system?**
Retail equity investors, finance students, and junior analysts needing structured company, financial, risk, valuation, and portfolio insights.

**Q5. Why did you develop the project in four phases?**
Phase 1 built the React fintech UI; Phase 2 built the FastAPI + centralized LLM fallback backend; Phase 3 added the 7 LangGraph agents and Python quantitative engines; Phase 4 added PostgreSQL/SQLAlchemy persistence, Argon2+JWT auth, Docker, and AWS Terraform config.

**Q6. Does your project give guaranteed buy/sell stock recommendations?**
No. Prompts in `ValuationAgent` and `ReportGeneratorAgent` explicitly forbid guaranteed return claims or buy/sell promises; DCF and scenario outputs are explicitly framed as model estimates with limitations.

**Q7. What happens if a company has incomplete financial data?**
`financial_metrics.py` keeps missing metrics as `None` (never inventing zeros) and appends clear explanations to the `limitations` list shown in the final report.

**Q8. `[HIGH PRIORITY]` What are the main limitations of your current implementation?**
Data APIs (`yfinance`, `NewsAPI`, `Tavily`) lack fallback providers, long research runs use in-process `asyncio.create_task` rather than an external Celery/Redis queue, LLM usage telemetry is in-memory, and there is no vector-DB RAG yet.

**Q9. Can a user analyze their personal stock portfolio alongside a company?**
Yes. Users can supply holdings (`ticker`, `quantity`, `average_price`) in `NewResearch` (or standalone in `PortfolioAnalysis`), triggering Agent 6 (`PortfolioAnalystAgent`).

**Q10. How is user privacy/isolation enforced in the multi-user system?**
Every `Research` and `Watchlist` record has a `user_id` foreign key; all queries filter by `Research.user_id == current_user.id` from the verified JWT access token.

---

## Section B: AI and Machine Learning (10 Questions)

**Q11. How do AI, Machine Learning, Deep Learning, and GenAI relate to each other?**
AI is the broadest umbrella; ML is a subset that learns patterns from data; DL uses multi-layer neural networks (Transformers); GenAI is a DL subset that generates new text/JSON/code rather than just labels.

**Q12. Does your project train a custom ML model?**
No. We use pre-trained foundation LLMs via APIs (`gemini-2.5-flash`, `llama-3.3-70b-instruct`, `llama-3.3-70b-versatile`) combined with deterministic Python financial algorithms (`Pandas`/`NumPy`).

**Q13. Why didn't you use an ML regression model to predict future stock prices?**
Stock prices depend on unpredictable macro, earnings, and sentiment shocks; instead of misleading price-prediction models, institutional research uses transparent financial ratios, cash-flow DCF sensitivity ranges, and risk audits.

**Q14. What type of learning is used for sentiment classification in News & Sentiment Agent?**
Zero-shot / instruction-tuned LLM classification (`NewsSentimentAgent`) guided by `NEWS_SYSTEM_PROMPT` and Pydantic schema constraints.

**Q15. What is deterministic computing vs probabilistic AI in your project?**
Deterministic code (`financial_metrics.py`, `valuation_tool.py`, `portfolio_tool.py`) always gives the exact same math output for the same inputs; LLMs are probabilistic and used only for synthesis, summarization, and classification.

**Q16. `[HIGH PRIORITY]` Why did you separate quantitative calculation from LLM reasoning?**
LLMs are bad at arithmetic and prone to hallucination. Computing ratios, DCF, and Sharpe ratios in Python guarantees 100% mathematical accuracy while letting LLMs focus on language synthesis.

**Q17. How do you detect duplicate news articles without training an ML classifier?**
`_is_duplicate_article()` in `backend/tools/news_tool.py` compares normalized URLs and computes title similarity using Python's `difflib.SequenceMatcher` (threshold `>= 0.82`).

**Q18. What is the CAPM proxy used inside your Valuation Tool?**
`valuation_tool.py` calculates `WACC = risk_free_rate (4.2%) + beta * equity_risk_premium (5.0%)`, clipped to `[7.5%, 14.0%]` (or `9.5%` if beta is unavailable).

**Q19. How does `compute_financial_metrics()` classify `financial_health`?**
A deterministic scoring rubric over 5 checks (profit margin, revenue growth, ROE, debt-to-equity, positive FCF), classifying ratios into `Strong`, `Healthy`, `Moderate`, `Fragile`, or `Insufficient Data`.

**Q20. What role does `NumPy` play in your project?**
Vectorized matrix multiplication for portfolio annualized volatility (`sqrt(w^T * Cov * w * 252)`) in `portfolio_tool.py` and `np.clip` bounds for DCF growth/WACC in `valuation_tool.py`.

---

## Section C: Generative AI and LLM (15 Questions)

**Q21. `[HIGH PRIORITY]` What is an LLM and which LLMs does your project use?**
A Large Language Model is a Transformer neural network trained on massive text corpora. We configure `gemini-2.5-flash` (Google Gemini), `meta-llama/llama-3.3-70b-instruct` (OpenRouter), and `llama-3.3-70b-versatile` (Groq).

**Q22. `[HIGH PRIORITY]` What is Hallucination and how do you prevent it here?**
Hallucination is when an LLM invents plausible-sounding false facts or numbers. We prevent it by computing math in Python, supplying live `yfinance`/NewsAPI/Tavily context, keeping missing data `None`, using low temperatures (`0.15–0.25`), and preserving real source URLs.

**Q23. `[HIGH PRIORITY]` What is Temperature and what values do your agents use?**
Temperature controls token sampling randomness. We use `0.0` for JSON repair, `0.15` for Financial/News, `0.2` for Research/Risk/Valuation, `0.25` for Report synthesis, and `0.7` default on `/api/llm/chat`.

**Q24. How do you enforce structured JSON outputs from LLMs?**
`invoke_structured_llm()` in `backend/agents/base.py` embeds `schema_cls.model_json_schema()` into the prompt, strips code fences (`_extract_json_payload`), and validates with `schema_cls.model_validate()`.

**Q25. What happens if the LLM returns slightly broken JSON?**
`invoke_structured_llm()` catches `json.JSONDecodeError` or `ValidationError` and triggers **one automatic repair pass** at `temperature=0.0` feeding the validation error back to the LLM.

**Q26. Does your project use RAG (Retrieval-Augmented Generation)?**
Not vector-database RAG. Instead, we use **live API tool-grounded retrieval** (`yfinance`, `NewsAPI`, `Tavily`) to inject fresh context into prompts at runtime.

**Q27. What are Embeddings and Vector Databases, and why aren't they in this phase?**
Embeddings map text into numeric vectors stored in Vector DBs (`pgvector`, Pinecone) for semantic search. We didn't need them yet because structured statements, quotes, and news search APIs already retrieve targeted data; they are planned for SEC 10-K PDF analysis.

**Q28. `[HIGH PRIORITY]` Explain your exact LLM Fallback flow.**
`LLMManager.generate()` tries **Google Gemini** first, then **OpenRouter**, then **Groq**. If all configured providers fail with transient errors, it raises `AllProvidersFailedError` → HTTP `503`.

**Q29. `[HIGH PRIORITY]` Which errors trigger fallback vs which fail immediately?**
Transient errors (`LLMRateLimitError`, `LLMTimeoutError`, `LLMProviderUnavailableError`) retry via Tenacity (`LLM_MAX_RETRIES=2`) and then fall back. Configuration/auth/bad-request errors (`LLMAuthenticationError`, `LLMInvalidRequestError`, `LLMConfigurationError`) raise immediately so broken keys aren't masked.

**Q30. Why does each provider set `max_retries=0` inside LangChain (`ChatGoogleGenerativeAI`, `ChatOpenAI`, `ChatGroq`)?**
So LangChain's internal retry doesn't conflict with or double-count retries; `LLMManager._invoke_with_limited_retries()` controls all retries centrally via Tenacity.

**Q31. How is token usage tracked across different LLM vendors?**
`extract_token_usage()` in `backend/llm/providers/base.py` normalizes LangChain's `usage_metadata` and `response_metadata`, keeping unavailable token counts as `None` (`null`) instead of inventing estimates.

**Q32. What is the difference between LLM Fallback and Load Balancing?**
Load balancing distributes requests across servers for throughput; priority fallback uses the primary provider until it fails, only switching to backups for high availability.

**Q33. What is the difference between Retry and Fallback?**
Retry re-sends the same request to the *same* provider (for brief glitches); fallback moves the request to the *next* provider after retries fail.

**Q34. How does `/api/llm/status` avoid falsely claiming a provider is "connected"?**
It separates `configured` (API key present) from `verified` (confirmed via non-billing HTTP health check when `?verify=true` or via a successful generation).

**Q35. How are LLM API keys protected from leaks?**
Stored in Pydantic `SecretStr`, validated against `"your-"` placeholders, redacted in logs by `get_secret_values()`, and never exposed in React `VITE_*` variables or API responses.

---

## Section D: AI Agents and LangGraph (15 Questions)

**Q36. `[HIGH PRIORITY]` What is an AI Agent vs an LLM?**
An LLM is just a text/JSON generator. An AI Agent wraps an LLM with a specific role, external tools, structured input/output contracts, and error handling to accomplish a task autonomously.

**Q37. `[HIGH PRIORITY]` Why use 7 specialized agents instead of 1 big prompt?**
Separation of concerns: smaller focused prompts reduce context overload and hallucination, enable parallel execution (`Financial || News`), allow deterministic Python math per domain, and isolate partial failures.

**Q38. `[HIGH PRIORITY]` What is LangGraph and why did you choose it over plain Python functions?**
LangGraph models agent pipelines as a stateful `StateGraph` with built-in parallel branch execution, synchronization barriers, shared state reducers, and conditional edges (`route_after_valuation`).

**Q39. `[HIGH PRIORITY]` Name all 7 agents in order.**
1. Research Agent, 2. Financial Analyst Agent, 3. News & Sentiment Agent, 4. Risk Analyst Agent, 5. Valuation Agent, 6. Portfolio Analyst Agent, 7. Report Generator Agent.

**Q40. `[HIGH PRIORITY]` Which agents run in parallel in your workflow and why?**
`financial_agent` and `news_agent` run concurrently after `research_agent` because financial statement calculations and news sentiment scraping are independent tasks—cutting latency.

**Q41. How does LangGraph prevent parallel agents from overwriting shared state?**
`ResearchState` (`backend/graph/state.py`) uses `Annotated` reducers: `_merge_dicts` for `agent_statuses` and `error_info`, and `operator.add` for `source_metadata` and `execution_logs`.

**Q42. `[HIGH PRIORITY]` How does Conditional Execution work for Portfolio Analyst Agent?**
`graph.add_conditional_edges("valuation_agent", route_after_valuation, ...)` checks `portfolio_holdings` in `ResearchState`: if non-empty, it executes `portfolio_agent`; otherwise it routes to `skip_portfolio` (`status="Skipped"`).

**Q43. Does Portfolio Analyst Agent call an LLM?**
No. `PortfolioAnalystAgent` runs purely deterministic `Pandas`/`NumPy`/`yfinance` calculations via `PortfolioTool` so holdings weights and Sharpe ratios are never fabricated.

**Q44. How does Research Agent avoid wasting LLM credits on invalid tickers?**
In `research_agent.py` (line 105), if `company_info["is_valid"]` is `False` and Tavily returned zero results, it returns `status="Failed"` immediately without calling `LLMManager`.

**Q45. How do agents communicate with each other?**
Indirectly through the shared `ResearchState` dictionary—e.g., `research_node` stores `company_info_raw` and `research_findings`, which `risk_node`, `valuation_node`, and `report_node` read from `state`.

**Q46. What happens if NewsAPI hits a rate limit (429) during a research run?**
`NewsTool` logs the limitation and continues with Tavily or partial news; even if `NewsSentimentAgent` fails, `ReportGeneratorAgent` preserves the other agents' results and marks the run `completed_with_warnings` (`partial_report=True`).

**Q47. What is a synchronization barrier in your LangGraph DAG?**
Adding edges from both `financial_agent` and `news_agent` into `risk_agent` ensures `RiskAnalystAgent` waits until **both** parallel branches finish before evaluating risks.

**Q48. Does `research_type` change which agents execute in the current graph?**
No (honest limitation): `research_type` is validated and passed to `ReportGeneratorAgent` as metadata, while `build_research_workflow()` always runs the full DAG.

**Q49. How are agent progress events pushed to the UI in real time?**
`ResearchGraphNodes._emit()` triggers `ResearchOrchestrationService._on_node_event()`, which updates `AgentExecution` in DB and pushes JSON events to `asyncio.Queue` subscribers served over SSE (`/api/research/{id}/stream`).

**Q50. What prevents the Risk Analyst Agent from inventing generic boilerplate risks?**
`RISK_SYSTEM_PROMPT` restricts risks to 8 defined categories, requires concrete `evidence` + `source` URLs from upstream findings, and forces a `confidence_status` (`confirmed` vs `potential`).

---

## Section E: Technology Stack (10 Questions)

**Q51. `[HIGH PRIORITY]` Why did you choose FastAPI over Flask or Django?**
FastAPI has native `async/await` (essential for concurrent LangGraph tools, `httpx`, and SSE streams), automatic Pydantic validation, and built-in Swagger `/docs`.

**Q52. Why is Uvicorn needed with FastAPI?**
FastAPI is an ASGI web framework; Uvicorn is the ASGI server that actually listens on port `8000` and runs the `asyncio` event loop.

**Q53. Why use `HTTPX` instead of Python's `requests` library?**
`requests` is synchronous and blocks FastAPI's async event loop; `httpx.AsyncClient` makes non-blocking concurrent HTTP calls to Tavily, NewsAPI, and LLM health endpoints.

**Q54. Why is `yfinance` wrapped in `asyncio.to_thread()`?**
Because `yfinance` performs synchronous network calls under the hood; `asyncio.to_thread()` offloads it to a thread pool with `asyncio.wait_for(..., timeout=...)` so FastAPI stays responsive.

**Q55. Why use React + Vite instead of Next.js or CRA?**
Vite gives fast builds and HMR for a client-rendered dashboard, while our FastAPI backend owns all AI/DB APIs cleanly (avoiding server-side secret sprawl across two runtimes).

**Q56. Why SQLAlchemy 2 Async + Alembic?**
SQLAlchemy gives typed ORM models (`User`, `Research`, `AgentExecution`, `ResearchReport`, `Watchlist`, `RevokedToken`) with connection pooling, while Alembic handles versioned SQL migrations (`0001_initial_schema.py`).

**Q57. Why support both PostgreSQL (`asyncpg`) and SQLite (`aiosqlite`)?**
PostgreSQL is used in Docker/production for concurrency and `JSON` persistence; SQLite allows zero-setup local dev and fast in-memory automated testing (`:memory:` with `StaticPool`).

**Q58. Why Argon2 (`argon2-cffi`) instead of SHA-256 or MD5 for passwords?**
SHA-256/MD5 are fast hashes vulnerable to GPU cracking; Argon2id is salted and memory-hard (recommended by OWASP).

**Q59. Why Recharts for charts?**
Recharts provides responsive, declarative React SVG components (`BarChart`, `ComposedChart`, `PieChart`) used across Financial, Portfolio, LLM Status, and Research Report pages.

**Q60. Why Docker Compose and Terraform in this repo?**
`docker-compose.yml` containerizes PostgreSQL, FastAPI, and Nginx-served React for one-command local runs, while `infra/terraform/` provides repeatable AWS IaC (ECS Fargate, RDS, S3/CloudFront, Secrets Manager) without deploying paid cloud resources prematurely.

---

## Section F: API and Backend (10 Questions)

**Q61. `[HIGH PRIORITY]` Why does `POST /api/research/start` return `202 Accepted` instead of `200 OK`?**
Multi-agent workflows take tens of seconds; returning `202 Accepted` immediately with `research_id` prevents HTTP timeouts while LangGraph executes via `asyncio.create_task`.

**Q62. `[HIGH PRIORITY]` How does JWT authentication & refresh token rotation work?**
Login issues a short-lived `access` token (30 min) and a `refresh` token (7 days) with unique `jti` IDs. On `401`, `src/services/api.js` runs single-flight `POST /api/auth/refresh`, which revokes the old refresh `jti` in `revoked_tokens` and issues a fresh pair.

**Q63. How does Logout actually invalidate tokens if JWTs are stateless?**
`POST /api/auth/logout` stores both the access token's `jti` and refresh token's `jti` in the `revoked_tokens` table, which `get_current_user` checks on every protected request.

**Q64. Why does SSE (`/api/research/{id}/stream`) accept `?token=` in the query string?**
Browser `EventSource` API does not support setting custom `Authorization: Bearer` headers, so `get_current_user_sse` accepts either the header or `?token=...`.

**Q65. `[HIGH PRIORITY]` How do you prevent accidental duplicate research jobs?**
`find_active_duplicate_run()` checks if a `queued`/`running` `Research` record already exists for the same `user_id`, `ticker_symbol`, and `research_type`, returning it with `duplicate_reused=True`.

**Q66. How is API Rate Limiting implemented?**
`SlidingWindowRateLimiterMiddleware` (`backend/core/middleware.py`) tracks request timestamps per client IP in an in-memory deque, returning HTTP `429` above `120` requests per `60s` (excluding `/api/health` and `/api/ready`).

**Q67. What does `X-Request-ID` do?**
`RequestContextAndSecurityMiddleware` injects a unique UUID `X-Request-ID` on every request/response and includes it in error JSON envelopes for log correlation.

**Q68. What is the difference between `/api/health` and `/api/ready`?**
`/api/health` checks the FastAPI process uptime and configured LLM count (liveness); `/api/ready` executes `SELECT 1` against the database (readiness, returning `503` if DB is unreachable).

**Q69. How are Pydantic `ValidationError` and `SQLAlchemyError` handled globally?**
Global `@app.exception_handler` handlers in `backend/main.py` return sanitized HTTP `422` and `503` JSON envelopes with `request_id`, hiding internal tracebacks and SQL details.

**Q70. What happens if two users add the same ticker to Watchlist?**
Allowed! The unique constraint `uq_watchlist_user_ticker` is on `(user_id, ticker_symbol)`—preventing duplicates per user while allowing multiple users to track `NVDA`.

---

## Section G: Financial Concepts (10 Questions)

**Q71. `[HIGH PRIORITY]` How is Revenue Growth vs Net Profit Margin calculated in `financial_metrics.py`?**
`Revenue Growth = (Current - Previous) / Previous × 100`. `Net Profit Margin = (Net Income / Revenue) × 100`.

**Q72. How do you compute ROE and Debt-to-Equity?**
`ROE = (Net Income / Average Shareholders' Equity) × 100` (omitted if equity ≤ 0). `Debt-to-Equity = Total Debt / Shareholders' Equity`.

**Q73. `[HIGH PRIORITY]` Explain DCF Valuation as implemented in `valuation_tool.py`.**
We project 5 years of Free Cash Flow (`base_fcf * (1 + growth)^t`), discount each year by WACC, add discounted Terminal Value (`FCF_5 * (1 + tg) / (WACC - tg)`), subtract `net_debt`, and divide by `shares_outstanding`.

**Q74. When does your code refuse to compute DCF?**
When `base_fcf` is missing or ≤ 0, `shares_outstanding` is missing or ≤ 0, or `discount_rate <= terminal_growth`. It marks valuation `"Multiples Only (DCF Unavailable)"` or `"Unavailable"`.

**Q75. Why include a 3×3 Sensitivity Matrix in DCF?**
Small changes in WACC (`±1%`) or terminal growth (`2.0%, 2.5%, 3.0%`) heavily impact intrinsic value; a sensitivity grid shows investors a realistic range rather than one brittle number.

**Q76. What is Free Cash Flow (FCF) and how do you fall back if `yfinance` omits it?**
FCF is cash generated after capital expenditures; if Yahoo Finance omits `Free Cash Flow`, `financial_metrics.py` computes `Operating Cash Flow - abs(Capital Expenditure)`.

**Q77. What is P/E vs P/B vs EV/EBITDA?**
P/E compares share price to earnings (EPS); P/B compares price to accounting book equity; EV/EBITDA compares total firm enterprise value (including debt minus cash) to operating cash earnings.

**Q78. `[HIGH PRIORITY]` How does `PortfolioTool` calculate Sharpe Ratio and Diversification Risk?**
It downloads 1-year daily closes via `yfinance`, computes annualized return and covariance-matrix volatility (`252` trading days), calculates `Sharpe = (Annualized Return - 4.2%) / Volatility`, and flags stocks `> 40%` or sectors `> 60%` weight.

**Q79. Why distinguish `confirmed` vs `potential` risks in `RiskAnalystAgent`?**
A confirmed risk has concrete evidence in current filings/news (e.g., high leverage or regulatory probe), whereas a potential risk is an unconfirmed future uncertainty.

**Q80. Why does `NewsSentimentAgent` explicitly warn that positive news does not guarantee price appreciation?**
Markets are forward-looking and may already price in good news, or valuation/macro risks may outweigh positive headlines.

---

## Section H: Project Architecture (10 Questions)

**Q81. `[HIGH PRIORITY]` Trace the data flow from clicking "Generate Research Report" to seeing the report.**
`NewResearch.jsx` → `POST /api/research/start` → creates `Research` + 7 `AgentExecution` rows → starts background LangGraph task → streams SSE updates to UI → persists `ResearchReport` → UI navigates to `/research/report/{id}` (`GET /api/research/{id}/report`).

**Q82. Why does `NewResearch.jsx` use both SSE (`EventSource`) AND polling fallback?**
SSE delivers instant agent updates, while a `4s`/`3s` backup `getResearchStatus()` poll ensures progress never stalls if a proxy/network closes the SSE connection.

**Q83. How are `AgentExecution` rows updated during a live run?**
Each node emits `_emit()` → `_on_node_event()` updates in-memory `self._runs[research_id]`, persists the row via `_persist_agent_update()` in a fresh DB session, and broadcasts over SSE.

**Q84. What is the difference between `backend/schemas/` and `backend/api/schemas/`?**
`backend/schemas/` defines internal **agent domain contracts** (Research, Financial, News, Risk, Valuation, Portfolio, Report); `backend/api/schemas/` defines **HTTP API request/response contracts** (Auth, Watchlist, LLM, Research API).

**Q85. How does `src/services/api.js` prevent multiple parallel 401 refresh calls?**
It stores an in-flight `refreshPromise` variable (single-flight pattern) so concurrent `401` responses share one `POST /api/auth/refresh` call instead of invalidating the rotating refresh token.

**Q86. `[HIGH PRIORITY]` How does `docker-compose.yml` secure PostgreSQL?**
`postgres` uses `expose: ["5432"]` on the private `research_desk_internal` bridge network instead of `ports: ["5432:5432"]`, so the DB is reachable by `backend` internally but not exposed publicly.

**Q87. How does the production Frontend container talk to the Backend?**
`frontend/nginx.conf` serves the static `dist/` React bundle and proxies `/api/` traffic inside Docker, while Vercel deployments use `VITE_API_BASE_URL` + `vercel.json` SPA rewrites.

**Q88. Why does `AppContext.jsx` persist settings to both `localStorage` and PostgreSQL?**
`localStorage` makes UI preferences load instantly without flicker, while `PUT /api/auth/preferences` syncs them across devices for the logged-in user.

**Q89. How does `Watchlist.jsx` display live prices without storing stale prices in DB?**
PostgreSQL `watchlist` stores only static identity (`company_name`, `ticker_symbol`, `exchange`, `sector`); `GET /api/watchlist` concurrently fetches fresh quotes via `asyncio.gather(*[_fetch_quote(...)])` from `yfinance`.

**Q90. How is `CORS_ORIGINS` configured for development vs production?**
Comma-separated origins in `.env` (`http://localhost:5173,http://127.0.0.1:5173` locally, and Vercel frontend URL in production) parsed by `Settings.cors_origins_list`.

---

## Section I: Practical Implementation (10 Questions)

**Q91. `[HIGH PRIORITY]` How many automated tests exist in your project and what did they actually pass?**
In verified runs: Frontend **Vitest** passed **7/7 tests** (`src/__tests__/app.test.jsx`); Backend **Pytest** had **29 passed, 1 skipped** (`test_live_llm_chat_integration` skipped in offline mode).

**Q92. How do you test LLM fallback without spending real API credits?**
`backend/tests/test_llm_manager.py` injects stub `BaseLLMProvider` subclasses simulating `LLMRateLimitError`, `LLMTimeoutError`, `LLMAuthenticationError`, and success responses.

**Q93. How do you test LangGraph parallel execution and conditional portfolio skipping?**
`test_phase3_agents_and_graph.py` mocks external tools + `LLMManager`, asserts `PortfolioAnalystAgent` returns `status="Skipped"` when `portfolio_holdings=[]`, and verifies both parallel branches run.

**Q94. How do you run the backend and frontend locally?**
Backend: `backend\.venv\Scripts\python.exe -m uvicorn backend.main:app --reload --port 8000`; Frontend: `npm run dev` (after `npm install`). Or via `docker compose up --build`.

**Q95. How do you prevent `vite: command not found` on Vercel?**
Keep `vite` synced in `package.json` + `package-lock.json` and use `installCommand: "npm install --include=dev"` in `vercel.json` so devDependencies aren't skipped in production builds.

**Q96. How do you fix `STATIC_BUILD_NO_OUT_DIR` on Vercel?**
Ensure Vercel's **Root Directory** points to the repository root (where `package.json`, `vite.config.js`, and `dist/` actually live), with **Output Directory** set to `dist`.

**Q97. What happens in `ResearchOrchestrationService` if a user calls `GET /api/research/{id}` after a server restart?**
`get_user_run()` falls back from `self._runs` in-memory cache to querying PostgreSQL/SQLite (`_serialize_db_run`) so completed history remains accessible after restarts.

**Q98. What is the single-most important thing missing for multi-worker production scaling?**
Moving `asyncio.create_task(self.execute_run(...))` and `self._runs` / `LLMMonitoringService` in-memory dicts to Celery/Redis so multiple backend containers share job state and survive mid-run restarts.

**Q99. How did you verify secret key protection in automated tests?**
`test_secret_key_protection_in_logs` and `test_system_info_and_secret_protection` assert that test API keys never appear in structured log output, `/api/system/info`, `/api/llm/providers`, or HTTP 503 errors.

**Q100. If an examiner asks you to add a new metric (e.g., Current Ratio) right now, which two files would you edit first?**
[backend/tools/financial_metrics.py](file:///c:/Users/ACER/Documents/Projects/Multi-Agent%20Investment%20Research%20Assistant/backend/tools/financial_metrics.py) (`compute_financial_metrics`) and [backend/schemas/financial_schema.py](file:///c:/Users/ACER/Documents/Projects/Multi-Agent%20Investment%20Research%20Assistant/backend/schemas/financial_schema.py) (`FinancialAnalystOutput`), then add a unit test in `backend/tests/test_phase3_agents_and_graph.py`.
