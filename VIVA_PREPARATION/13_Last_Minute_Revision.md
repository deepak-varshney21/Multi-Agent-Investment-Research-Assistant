# 13. Last-Minute Viva Revision Sheet

## A. Top 30 High-Priority Viva Questions (Quick Revision)

1. **What is The Research Desk?** A full-stack multi-agent investment research platform (React, FastAPI, LangGraph, PostgreSQL/SQLAlchemy) where 7 specialized agents generate source-grounded company reports.
2. **How is it better than normal ChatGPT?** Parallel + conditional 7-agent LangGraph DAG, live `yfinance`/NewsAPI/Tavily data, deterministic Python financial/DCF math, strict Pydantic JSON schemas, and automatic 3-tier LLM fallback.
3. **Name all 7 agents in execution order.** `Research` → `[Financial || News]` → `Risk` → `Valuation` → `[Portfolio (conditional)]` → `Report Generator`.
4. **Which agents run in parallel and why?** `Financial Analyst` and `News & Sentiment` run concurrently after `ResearchAgent` because statement calculations and news fetching are independent, reducing total latency.
5. **How does LangGraph synchronize parallel branches?** Both `financial_agent` and `news_agent` point into `risk_agent`, acting as a barrier so Risk only runs after both finish.
6. **How do parallel agents avoid overwriting shared state?** `ResearchState` uses `Annotated` reducers: `_merge_dicts` for `agent_statuses` and `error_info`, and `operator.add` for `source_metadata` and `execution_logs`.
7. **Explain Conditional Execution in your graph.** `route_after_valuation` inspects `portfolio_holdings`: non-empty triggers `portfolio_agent`; empty routes to `skip_portfolio` (`status="Skipped"`).
8. **Why calculate financial ratios and DCF in Python instead of the LLM?** LLMs hallucinate arithmetic; Python (`Pandas`/`NumPy`) guarantees exact, reproducible calculations while keeping missing values as `None`.
9. **Does Portfolio Analyst Agent use an LLM?** No—it is purely deterministic Python (`PortfolioTool` + `yfinance` + `NumPy`/`Pandas`).
10. **Explain your exact LLM fallback flow.** `Google Gemini (Primary)` → `OpenRouter (1st Fallback)` → `Groq (2nd Fallback)` → `AllProvidersFailedError` (`HTTP 503`).
11. **Which errors trigger fallback vs fail fast?** Transient errors (`429` rate limit, timeouts, `5xx` unavailable) retry via Tenacity (`max 2 retries`) and fall back. Auth (`401/403`), invalid request (`400/422`), and configuration errors fail immediately so broken credentials aren't masked.
12. **Do Tavily, NewsAPI, or `yfinance` have fallback providers?** No—only LLM inference has fallback. Data tool errors are logged in `limitations` so partial reports still complete cleanly.
13. **How do Retry, Fallback, and Load Balancing differ?** Retry = same provider again; Fallback = next backup provider on failure; Load Balancing = splitting traffic across providers simultaneously (not used here).
14. **How do you enforce structured JSON from LLMs?** `invoke_structured_llm()` injects `schema_cls.model_json_schema()`, strips fences, validates via Pydantic, and triggers 1 automatic repair pass at `temperature=0.0` on validation errors.
15. **What temperatures do your agents use?** `0.0` (JSON repair), `0.15` (Financial & News), `0.20` (Research, Risk, Valuation), `0.25` (Report), `0.7` (`/api/llm/chat` default).
16. **Does your project use RAG or a Vector Database?** Not currently—it uses live API retrieval (`yfinance`, `Tavily`, `NewsAPI`) rather than vector-DB embeddings; RAG over SEC 10-K PDFs is planned future scope.
17. **Why does `POST /api/research/start` return `202 Accepted`?** Research runs take tens of seconds, so FastAPI launches an `asyncio.create_task` background workflow and streams live updates via SSE (`/api/research/{id}/stream`).
18. **How is duplicate concurrent research prevented?** `find_active_duplicate_run()` checks for an active `queued`/`running` run with the same `user_id`, `ticker_symbol`, and `research_type` and reuses it.
19. **How do you authenticate users and protect tokens?** Argon2id password hashing + PyJWT `HS256` access (`30m`) and refresh (`7d`) tokens with single-flight rotation and DB `revoked_tokens` JTI blacklisting on logout/refresh.
20. **How do you ensure users only see their own reports?** Every DB query in `research_service.py` and `watchlist.py` filters explicitly by `user_id == current_user.id`.
21. **How are API keys kept secure?** Stored in Pydantic `SecretStr`, checked against `"your-"` placeholders, redacted in logs via `get_secret_values()`, and completely excluded from React (`VITE_*`).
22. **Explain your 5-year DCF calculation.** Projects 5 years of positive FCF using historical FCF CAGR / revenue growth, discounts by CAPM-based WACC, adds Terminal Value (`2.5%` terminal growth), subtracts `net_debt`, divides by `shares_outstanding`, and builds a 3×3 sensitivity grid.
23. **How is Sharpe Ratio computed in `PortfolioTool`?** Uses 1-year daily `yfinance` closes, annualized covariance volatility (`252` days), and `(Annualized Return - 4.2% Risk-Free Rate) / Annualized Volatility`.
24. **How is Revenue Growth, Net Margin, ROE, and Debt-to-Equity calculated?** `(Curr - Prev)/Prev * 100`, `(Net Income/Rev)*100`, `(Net Income/Avg Equity)*100`, and `Total Debt / Equity`.
25. **How does `Watchlist` stay live without storing stale prices?** DB stores only ticker/company/exchange/sector; `GET /api/watchlist` fetches fresh quotes concurrently with `asyncio.gather` + `yfinance`.
26. **What happens during a partial agent failure?** E.g., if NewsAPI is rate-limited or Report LLM fails, upstream Python metrics and sources are preserved and status becomes `completed_with_warnings` (`partial_report=True`).
27. **What are the 6 SQLAlchemy ORM tables?** `users`, `research`, `agent_executions`, `research_reports`, `watchlist`, `revoked_tokens`.
28. **Difference between `/api/health` and `/api/ready`?** `/api/health` checks process uptime + LLM count (liveness); `/api/ready` executes `SELECT 1` on DB (readiness, `503` if down).
29. **How does Docker Compose isolate PostgreSQL?** `postgres` uses `expose: ["5432"]` on private bridge network `research_desk_internal` rather than publishing `ports` to `0.0.0.0`.
30. **What verified test results passed in this project?** Frontend Vitest: `7/7 passed` (`src/__tests__/app.test.jsx`); Backend Pytest: `29 passed, 1 skipped` (`test_live_llm_chat_integration` skipped offline).

---

## B. Top 5 Honest Weaknesses / Incomplete Areas to Defend Confidently

1. **In-Process Background Jobs (`asyncio.create_task`) Instead of Celery + Redis:**
   - *Reality:* `ResearchOrchestrationService` runs workflows inside FastAPI's event loop (`self._tasks`, `self._runs`). If the server restarts mid-run, running tasks stop (though completed runs survive in DB).
   - *How to defend:* We chose `asyncio.create_task` to keep deployment simple while still keeping the `start_background_run` interface ready to swap onto Celery/Redis workers in production scaling.
2. **In-Memory LLM Telemetry (`LLMMonitoringService`):**
   - *Reality:* `total_requests`, `provider_stats`, and `recent_events` reset on backend restart.
   - *How to defend:* Phase 2/4 focused on DB persistence for user research/watchlist/auth; persisting LLM telemetry events to PostgreSQL is a straightforward next step.
3. **`Settings` Preferred LLM & `research_type` Are Metadata Only:**
   - *Reality:* Users can save `preferredProvider` in `Settings` and choose `research_type` in `NewResearch`, but `LLMManager` always uses the global `Gemini → OpenRouter → Groq` order and `workflow.py` always runs the full 7-step graph.
   - *How to defend:* The user preference storage (`User.preferences_json`) and `research_type` schema contracts are already wired end-to-end, ready for dynamic subgraph/provider selection.
4. **No Fallback for External Market/News Data APIs (`yfinance`, `NewsAPI`, `Tavily`):**
   - *Reality:* Only LLM inference has failover; `yfinance` is an unofficial scraper and can throttle/timeout.
   - *How to defend:* We intentionally scoped fallback to LLMs and built graceful timeout/partial-report degradation (`None` values + `limitations` list) so agents never fabricate numbers when data APIs fail.
5. **No Vector-Database RAG & Offline Mock Fallback in `AgentMonitoring`:**
   - *Reality:* Live API context injection is used instead of `pgvector`/embeddings over SEC PDFs, and `AgentMonitoring.jsx` falls back to `INITIAL_AGENTS` from `mockAgents.js` if the backend is offline; also `GET /api/system/info` still reports `"Phase 2..."`.
   - *How to defend:* Live API grounding keeps financials fresh without indexing overhead, while SEC 10-K RAG is our primary future enhancement.

---

## C. Quick 10-Second Graph & Formula Card
```text
LangGraph: START -> research -> [financial || news] -> risk -> valuation -> (portfolio | skip) -> report -> END
LLM Chain: Gemini (gemini-2.5-flash) -> OpenRouter (llama-3.3-70b) -> Groq (llama-3.3-70b) -> HTTP 503
DCF:       EV = sum(FCF_t / (1+WACC)^t) + [FCF_5*(1+tg)/(WACC-tg)]/(1+WACC)^5 ; Price = (EV - NetDebt)/Shares
Sharpe:    (Annualized Return - 0.042) / Annualized Volatility
```
