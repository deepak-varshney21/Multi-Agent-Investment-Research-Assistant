# 11. Step-by-Step Website Live Demonstration Script

> **Pre-Demo Setup (5 Minutes Before Viva):**
> 1. Start FastAPI backend (`uvicorn backend.main:app --port 8000`) and Vite frontend (`npm run dev`), OR confirm your deployed Vercel + Railway URLs are awake.
> 2. Register or sign in on `/login` first (`ProtectedRoute` redirects unauthenticated visits to `/login`), and optionally pre-run 1 company (`NVDA`) so **Research History**, **Risk Analysis**, and **Research Report** already have persisted data in case live external APIs are slow during the viva!

---

## Step 1: Dashboard (`/` — [Dashboard.jsx](file:///c:/Users/ACER/Documents/Projects/Multi-Agent%20Investment%20Research%20Assistant/src/pages/Dashboard.jsx))
- **What It Does:** Loads live DB counts (`total_reports`, `companies_analyzed`, `watchlist_count`) via `GET /api/analytics/dashboard`, backend liveness (`/api/health`), centralized LLM chain status (`/api/llm/status`), and Watchlist live quotes (`/api/watchlist?include_quotes=true`).
- **What to Demonstrate:** Point out the 4 KPI cards, the **Production Backend & Centralized LLM Status** strip showing `healthy`, primary provider, and fallback chain (`gemini → openrouter → groq`), plus **Recent Research Reports** and **Watchlist Preview**.
- **What to Say:** *"Sir/Ma'am, this Dashboard pulls real user-scoped metrics from our PostgreSQL/SQLite database along with live backend health and Yahoo Finance watchlist prices."*
- **Likely Examiner Questions:** *"Where do these counts come from?"* (SQLAlchemy `COUNT` queries scoped by `current_user.id`.) *"Are these hardcoded mock numbers?"* (No—it queries `/api/analytics/dashboard`, `/api/watchlist`, `/api/health`, `/api/llm/status`.)

---

## Step 2: New Research (`/research/new` — [NewResearch.jsx](file:///c:/Users/ACER/Documents/Projects/Multi-Agent%20Investment%20Research%20Assistant/src/pages/NewResearch.jsx))
- **What It Does:** Validated form for Company Name, Stock Ticker, Market/Exchange, Research Type, and optional **Portfolio Holdings** rows (`ticker`, `quantity`, `average_price`), plus an overview of the 7 agents below.
- **What to Demonstrate:** Click a quick suggestion (e.g., `NVIDIA / NVDA`) or type a ticker, optionally add 1–2 portfolio holdings (or leave empty to demonstrate conditional skipping), and review validation.
- **What to Say:** *"Here we initiate a multi-agent mandate. Notice we can supply optional portfolio holdings—if omitted, LangGraph's conditional edge skips the Portfolio Agent."*
- **Likely Examiner Questions:** *"What happens if you submit an invalid ticker format?"* (Frontend regex + Pydantic `ResearchStartRequest` validator rejects it with `422`.) *"Does changing Research Type skip agents?"* (Currently no—explain honestly that the full graph runs and `research_type` configures the report context.)

---

## Step 3: Running Company Research (`POST /api/research/start` + SSE)
- **What It Does:** Calls `apiService.startResearch()`, receives HTTP `202 Accepted` with `research_id`, stores `activeResearchId` in `AppContext`, opens `EventSource` SSE stream (`/api/research/{id}/stream?token=...`), and animates progress while polling status as backup.
- **What to Demonstrate:** Click **GENERATE RESEARCH REPORT**, show the live progress bar updating (`5% → ... → 100%`), then click straight into **Agent Monitoring** or wait for completion.
- **What to Say:** *"Because multi-agent research takes 15–40 seconds, FastAPI returns `202 Accepted` immediately and runs LangGraph in an async background task, pushing real-time progress via Server-Sent Events."*
- **Likely Examiner Questions:** *"Why `202 Accepted` instead of waiting?"* (Prevents HTTP request timeouts.) *"How does SSE authenticate?"* (`?token=` query param validated by `get_current_user_sse`.)

---

## Step 4: Agent Monitoring (`/system/agents` — [AgentMonitoring.jsx](file:///c:/Users/ACER/Documents/Projects/Multi-Agent%20Investment%20Research%20Assistant/src/pages/AgentMonitoring.jsx))
- **What It Does:** Displays live execution cards, timeline, overall workflow progress, LLM provider used, fallback badge `(FB)`, execution duration, token count, and chronological logs via SSE + `3s` polling (`/api/agents/status`, `/api/agents/logs`). *(Falls back to `INITIAL_AGENTS` demo state only if backend is unreachable.)*
- **What to Demonstrate:** Click individual agent cards (`Research Agent`, `Financial Analyst Agent`, `News & Sentiment Agent`, `Portfolio Analyst Agent`) to show their status (`Running`/`Completed`/`Skipped`/`Failed`), provider (`gemini`), timing, and logs.
- **What to Say:** *"Notice Financial Analyst and News & Sentiment run in parallel after Research Agent, while Portfolio Analyst automatically shows `Skipped` when no holdings were submitted."*
- **Likely Examiner Questions:** *"What does `(FB)` on a card mean?"* (`fallback_used=True` when Gemini fell back to OpenRouter/Groq.)

---

## Step 5: Research History (`/research/history` — [ResearchHistory.jsx](file:///c:/Users/ACER/Documents/Projects/Multi-Agent%20Investment%20Research%20Assistant/src/pages/ResearchHistory.jsx))
- **What It Does:** Queries `/api/research/history` with debounced search (company/ticker), status filter, `date_from` filter, server-side pagination (`8` per page), View Report link, and Delete confirmation (`DELETE /api/research/history/{id}`).
- **What to Demonstrate:** Search by `"NVDA"`, toggle status filter, show persisted timestamps, and point out Delete confirmation dialog.
- **What to Say:** *"Every run—including `completed_with_warnings` and failed runs—persists in the database scoped to the signed-in user."*
- **Likely Examiner Questions:** *"Can User A delete or view User B's report?"* (No—every query enforces `Research.user_id == current_user.id`.)

---

## Step 6: Financial Analysis (`/analytics/financial` — [FinancialAnalysis.jsx](file:///c:/Users/ACER/Documents/Projects/Multi-Agent%20Investment%20Research%20Assistant/src/pages/FinancialAnalysis.jsx))
- **What It Does:** Fetches `GET /api/analytics/financials/{ticker}?basis=annual|quarterly` and plots Recharts visualizations of Revenue, Net Income, and EPS alongside deterministic Net Margin, ROE, ROA, and Debt-to-Equity cards.
- **What to Demonstrate:** Switch between `NVDA` and `MSFT`, and toggle `annual` vs `quarterly` basis.
- **What to Say:** *"All ratios and charts here come straight from `yfinance` parsed by Python/Pandas (`compute_financial_metrics`), never estimated by an LLM."*
- **Likely Examiner Questions:** *"What if Yahoo Finance omits Free Cash Flow or prior equity?"* (`financial_metrics.py` computes `OCF - |CapEx|` or keeps missing metrics `None` with explicit limitations.)

---

## Step 7: Risk Analysis (`/analytics/risk` — [RiskAnalysis.jsx](file:///c:/Users/ACER/Documents/Projects/Multi-Agent%20Investment%20Research%20Assistant/src/pages/RiskAnalysis.jsx))
- **What It Does:** Loads completed research runs from `/api/research/history` and `/api/research/history/{id}` and displays the Risk Analyst Agent's 8-pillar risk assessment, severity badges (`Low`/`Medium`/`High`/`Critical`), evidence citations, and uncertainties.
- **What to Demonstrate:** Select a completed report from the top `Report` dropdown and highlight concrete evidence under a risk card (`confirmed` vs `potential`).
- **What to Say:** *"Risks are strictly grounded in upstream Research, Financial, and News findings—not generic boilerplate."*

---

## Step 8: Portfolio Analysis (`/analytics/portfolio` — [PortfolioAnalysis.jsx](file:///c:/Users/ACER/Documents/Projects/Multi-Agent%20Investment%20Research%20Assistant/src/pages/PortfolioAnalysis.jsx))
- **What It Does:** Interactive holdings table calling `POST /api/analytics/portfolio` (`PortfolioTool`) to compute total portfolio value, return %, annualized return/volatility, Sharpe ratio, Recharts allocation Pie & Sector Bar charts, correlation matrix, and concentration warnings.
- **What to Demonstrate:** Add or edit a holding (e.g., `NVDA`, `MSFT`, `AAPL`), re-run analysis, and point out the Sharpe Ratio and concentration check (`> 40%` single stock or `> 60%` sector).
- **What to Say:** *"Portfolio math uses NumPy covariance over 1-year daily `yfinance` closes and a `4.2%` risk-free rate proxy—zero LLM involvement."*

---

## Step 9: LLM Status (`/system/llm` — [LLMStatus.jsx](file:///c:/Users/ACER/Documents/Projects/Multi-Agent%20Investment%20Research%20Assistant/src/pages/LLMStatus.jsx))
- **What It Does:** Calls `GET /api/llm/status` (and `?verify=true` on **Verify Providers** click), renders the `gemini → openrouter → groq` fallback chain, per-provider success/failure BarChart, recent fallback events, and includes a live **Chat Diagnostic** box (`POST /api/llm/chat`).
- **What to Demonstrate:** Click **Verify Providers** to show `verified` vs `not_configured` status cleanly, then send the sample diagnostic prompt to show `provider`, `model`, `execution_time`, and `fallback_used`.
- **What to Say:** *"Notice we separate `configured` from `verified`—and zero API keys ever leave the backend."*

---

## Step 10: Final Research Report (`/research/report/:researchId` — [ResearchReport.jsx](file:///c:/Users/ACER/Documents/Projects/Multi-Agent%20Investment%20Research%20Assistant/src/pages/ResearchReport.jsx))
- **What It Does:** Calls `GET /api/research/{id}/report` and renders Executive Summary, Key Metrics Snapshot (Price, DCF Intrinsic Value, Upside %, P/E, Margin, ROE), Revenue/Net Income Recharts bar chart, Business Model, News & Sentiment breakdown, Risk Assessment, Valuation & 3×3 DCF Sensitivity, Bull/Bear Scenarios, Conflicting Conclusions, Research Limitations, and clickable external Source URLs + browser Print/PDF button.
- **What to Demonstrate:** Open a completed report from **Research History** or **New Research**, scroll through Executive Summary → Metrics Snapshot → Valuation Sensitivity → Conflicting Conclusions → Sources.
- **What to Say:** *"Every insight in this final report traces back to our 7 LangGraph agents, Python quantitative tools, and verified source URLs."*

*(Bonus pages to mention briefly if asked: **Watchlist** `/watchlist` with live `yfinance` quotes and DB persistence, **Settings** `/settings` syncing preferences to `localStorage` + `/api/auth/preferences` with Zero-Key security banner, and **Login / Register** `/login`, `/register`.)*
