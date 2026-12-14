# 01. Project Introduction & Viva Speeches

## 1. What is The Research Desk?
**The Research Desk – Multi-Agent Investment Research Assistant** is a full-stack, AI-powered investment analysis web platform designed for retail investors, finance students, and equity analysts. Instead of using one single AI prompt to research a stock, it coordinates **seven specialized AI agents** orchestrated through **LangGraph** (`Research`, `Financial Analyst`, `News & Sentiment`, `Risk Analyst`, `Valuation`, `Portfolio Analyst`, and `Report Generator`).

Simple words mein (Hinglish): *Jaise ek real investment bank mein alag-alag specialists hote hain—koi company business model dekhta hai, koi balance sheet ratios nikalta hai, koi news padhta hai, koi risks aur DCF valuation check karta hai—waise hi hamare system mein 7 AI agents milkar ek structured research report generate karte hain.*

---

## 2. What Problem Does It Solve?
Retail investors and students face four major problems when analyzing a stock:
1. **Fragmented Data:** Company profile, annual financial statements, stock news, and valuation ratios are scattered across Yahoo Finance, news websites, and SEC/corporate pages.
2. **LLM Hallucinations in Math:** Normal chatbots (like plain ChatGPT) often invent stock prices, miscalculate financial ratios (ROE, Debt-to-Equity, DCF intrinsic value), or cite outdated news.
3. **Single-Prompt Bottleneck:** Asking one LLM to do everything at once produces shallow, generic, unstructured paragraphs.
4. **Provider Downtime / Rate Limits:** Relying on a single LLM API (e.g., only Gemini) fails when quotas or rate limits hit.

**Our Solution:**
- Uses **deterministic Python (`Pandas` + `NumPy`)** for all financial ratios, 5-year DCF valuation, and portfolio analytics so numbers are never hallucinated by an LLM.
- Uses **live external tools** (`yfinance`, `NewsAPI`, `Tavily Search`) to ground every claim in real URLs and timestamps.
- Uses a **centralized 3-tier LLM fallback chain** (`Google Gemini → OpenRouter → Groq`) so the pipeline stays resilient.
- Persists user accounts, watchlists, research history, agent telemetry, and reports in a relational database (**PostgreSQL** in Docker/production, **SQLite** for local/tests).

---

## 3. Why Did I Build This Project?
1. To learn and demonstrate **Agentic AI & Multi-Agent Orchestration** using **LangGraph** (parallel fan-out, synchronization barriers, and conditional routing) rather than building a simple single-API wrapper chatbot.
2. To combine **Generative AI reasoning** with **deterministic quantitative finance** in Python—showing clear separation between *where LLMs shine* (summarization, sentiment, synthesis) and *where deterministic code is required* (financial math).
3. To implement production software engineering patterns: JWT authentication, user-scoped PostgreSQL persistence, live Server-Sent Events (SSE) progress streaming, automated LLM failover, Dockerization, and automated testing.

---

## 4. Main Objectives
- **Automated 360° Equity Research:** Generate structured company reports from a company name and ticker symbol.
- **Parallel & Conditional Execution:** Run independent agents (`Financial` + `News`) in parallel and execute `Portfolio Analyst` conditionally only when holdings are supplied.
- **Zero-Math-Hallucination Design:** Compute ratios, DCF, WACC sensitivity, and Sharpe ratio strictly in Python.
- **High Availability via LLM Fallback:** Automatically switch from Gemini to OpenRouter to Groq on timeouts, rate limits, or 5xx outages.
- **Full-Stack Persistence & Observability:** Provide a dark-mode institutional dashboard (`React + Vite + Recharts`) with real-time 7-agent monitoring, watchlist tracking, and persisted report history.

---

## 5. How Is It Different From a Normal AI Chatbot?

| Feature | Normal AI Chatbot (e.g., plain ChatGPT) | The Research Desk (This Project) |
| :--- | :--- | :--- |
| **Workflow** | Single prompt → single response | **7-agent LangGraph DAG** with parallel + conditional execution |
| **Financial Math** | LLM guesses or approximates ratios | **Deterministic Python (`Pandas`/`NumPy`)** calculates ratios, DCF, Sharpe |
| **Live Data** | Relies on training cutoff unless browsed manually | Fetches live data via **`yfinance`**, **`NewsAPI`**, and **`Tavily`** |
| **Output Structure** | Unstructured chat text | **Strict Pydantic JSON schemas** + JSON-repair retry pass |
| **LLM Reliability** | Single provider failure breaks the app | **Centralized `LLMManager` fallback** (`Gemini → OpenRouter → Groq`) |
| **Observability** | No step-by-step visibility | **Real-time SSE (`EventSource`)** agent status, timings, providers & logs |
| **Persistence** | Flat chat log | **SQLAlchemy DB** storing `Research`, `AgentExecution`, `ResearchReport`, `Watchlist` |

---

## 6. Real-World Applications
- **Retail Investor Due Diligence:** Quickly build a source-linked baseline dossier before investing in a listed equity.
- **Equity Research & FinTech Teams:** First-draft research automation combining quantitative snapshots with qualitative news & risk audits.
- **Portfolio Risk Checkups:** Evaluate concentration, sector weight, volatility, and Sharpe ratio across user holdings.
- **Academic & Financial Literacy:** Helps finance students inspect how DCF assumptions, WACC sensitivity, and income statement ratios connect to a company's story.

---

## 7. Current Limitations (Honest Assessment from Code Inspection)
Be ready to answer these honestly—examiners appreciate self-awareness backed by code facts:
1. **No Fallback for Market/News Data APIs:** Only LLM calls have a fallback chain (`Gemini → OpenRouter → Groq`). External data tools (`yfinance`, `NewsAPI`, `Tavily`) do **not** have secondary backup providers, though partial failures are handled gracefully (`completed_with_warnings`).
2. **In-Process Background Execution (`asyncio.create_task`):** Research jobs run inside FastAPI's in-process event loop rather than Celery + Redis; if the server restarts mid-run, running in-memory tasks stop (`self._runs` / `self._tasks`), even though the DB rows remain.
3. **In-Memory LLM Telemetry (`LLMMonitoringService`):** Request counts, token stats, and recent LLM events are stored in memory, so `/api/llm/status` counters reset on server restart.
4. **Settings `preferredProvider` & `research_type` Scope:** `Settings` lets users save `preferredProvider` to `User.preferences_json`, and `NewResearch` lets users pick `research_type`, but the backend `LLMManager` still uses the fixed global order (`Gemini → OpenRouter → Groq`) and `build_research_workflow()` always runs the full pipeline regardless of `research_type`.
5. **Offline Fallback & No RAG Vector Store:** If the backend is unreachable, `AgentMonitoring.jsx` falls back to `INITIAL_AGENTS` mock state from `src/data/mockAgents.js`, and the system uses live API retrieval rather than a persistent vector database (RAG) for SEC filings/PDFs.

---

## 8. Future Scope
- **Celery + Redis Worker Queue:** Offload long-running LangGraph workflows to separate worker containers for restart recovery and horizontal scaling.
- **RAG over SEC 10-K/10-Q Filings:** Add chunking, embeddings, and a vector DB (`pgvector` / `Qdrant`) so agents cite exact filing pages.
- **Dynamic Per-User Routing:** Wire `User.preferences_json["preferredProvider"]` into `LLMManager` and route selective subgraphs based on `research_type`.
- **Database-Backed LLM Audit Logs:** Persist `LLMMonitoringService` metrics to PostgreSQL and add WebSocket bidirectional control (pause/cancel runs).
- **Automated Cloud Deployment:** Execute the prepared Terraform/ECS (`infra/terraform/`) and Vercel/Railway pipeline with managed RDS PostgreSQL.

---

## Viva Speeches (Ready to Speak)

### A. 30-Second Introduction
> "Good morning/afternoon Sir/Ma'am. My project is **The Research Desk – Multi-Agent Investment Research Assistant**. It is an AI-powered equity research platform built with **React, FastAPI, LangGraph, and PostgreSQL**. Instead of relying on a single AI chatbot prompt, it coordinates **seven specialized AI agents**—handling company research, financial ratios, news sentiment, risk audit, DCF valuation, portfolio analysis, and final report synthesis. All financial math is computed deterministically in Python using `yfinance`, `Pandas`, and `NumPy`, while LLM reasoning runs through a **3-tier automatic fallback chain: Gemini, OpenRouter, and Groq**."

### B. 1-Minute Explanation
> "**The Research Desk** solves two big problems with normal AI tools in finance: hallucinated calculations and scattered data. When a user enters a company name and ticker like NVIDIA (`NVDA`), the React frontend sends an authenticated request to our FastAPI backend, which launches a **LangGraph** workflow in the background and streams live progress via **Server-Sent Events (SSE)**.
>
> First, the **Research Agent** collects company info from Yahoo Finance (`yfinance`) and web sources from **Tavily**. Next, **Financial Analyst** and **News & Sentiment** agents execute **in parallel**. Financial ratios and 5-year **DCF valuation** are calculated strictly in Python (`Pandas`/`NumPy`), never guessed by the LLM. Then the **Risk Analyst** and **Valuation** agents run, followed conditionally by the **Portfolio Analyst** if holdings were provided. Finally, the **Report Generator Agent** combines everything into a structured report saved in SQLAlchemy/PostgreSQL, backed by our **Gemini → OpenRouter → Groq** LLM fallback manager."

### C. 3-Minute Detailed Explanation
> "My project, **The Research Desk**, is a full-stack multi-agent investment research platform built across four structured phases: UI, LLM infrastructure, multi-agent intelligence, and production persistence.
>
> **Frontend:** Built in **React 19, Vite, Tailwind CSS, Recharts, and Framer Motion**, it provides authenticated pages for Dashboard summaries, starting New Research, live 7-agent monitoring, Research History, Watchlist tracking, Financial/Risk/Portfolio analytics, and LLM health monitoring.
>
> **Backend & Centralized LLM Layer:** The backend uses **FastAPI** with **SQLAlchemy async ORM** and **Argon2 + JWT** authentication. Every AI agent calls a single centralized **`LLMManager`** (`backend/llm/llm_manager.py`). It tries **Google Gemini** (`gemini-2.5-flash`) first; if a transient error like rate-limit (429), timeout, or 5xx outage occurs, Tenacity retries briefly and then automatically fails over to **OpenRouter**, and then **Groq**. Authentication/invalid-request errors fail fast so misconfigurations aren't masked.
>
> **Multi-Agent Orchestration (LangGraph):** Using LangGraph's `StateGraph` and a shared `ResearchState` `TypedDict` with custom reducers, execution begins with `research_agent`, fans out concurrently to `financial_agent` and `news_agent`, synchronizes at `risk_agent`, flows to `valuation_agent`, uses a conditional edge (`route_after_valuation`) to run or skip `portfolio_agent`, and finishes at `report_generator`.
>
> **Reliability & Grounding:** All numerical metrics—revenue growth, net margin, ROE, ROA, debt-to-equity, DCF intrinsic value, sensitivity grids, and Sharpe ratio—are computed deterministically in Python (`financial_metrics.py`, `valuation_tool.py`, `portfolio_tool.py`). Missing values stay `None` rather than being invented, and partial agent failures still produce a transparent report flagged as `completed_with_warnings`."

### D. 5-Minute Presentation Script
1. **Slide/Opening (0:00–0:45) – Problem & Motivation:** Explain why single-prompt chatbots fail at investment analysis (scattered financial statements/news, hallucinated ratios, single-LLM rate limits). Introduce **The Research Desk**.
2. **System Architecture (0:45–1:45):** Walk through the 4 layers: React SPA (`src/services/api.js` with JWT auto-refresh + SSE) → FastAPI API & Middleware (`backend/main.py`) → LangGraph 7-Agent Orchestrator (`backend/graph/workflow.py`) + Centralized `LLMManager` → SQLAlchemy DB (`User`, `Research`, `AgentExecution`, `ResearchReport`, `Watchlist`, `RevokedToken`) + External APIs (`yfinance`, `NewsAPI`, `Tavily`, `Gemini`/`OpenRouter`/`Groq`).
3. **Multi-Agent Graph & Quantitative Python Tools (1:45–3:00):** Explain the exact DAG (`Research → [Financial || News] → Risk → Valuation → Conditional Portfolio → Report`). Emphasize *why* Financial, Valuation, and Portfolio tools calculate numbers in Python (`Pandas`/`NumPy`) while LLMs only interpret and format structured Pydantic JSON schemas (`invoke_structured_llm` with 1 JSON-repair retry).
4. **Centralized LLM Fallback & Production Engineering (3:00–4:00):** Explain `Gemini → OpenRouter → Groq`, `SecretStr` + log redaction filter, rate limiting, `X-Request-ID`, Argon2 password hashing, refresh token rotation, and Docker Compose / Terraform AWS readiness.
5. **Live Demo Preview, Testing & Honest Limitations (4:00–5:00):** Summarize verified automated tests (`29 passed, 1 skipped` in `pytest`, `7 passed` in `vitest`), briefly show what pages you will demo, and conclude with honest scope boundaries (LLM-only fallback, in-process background tasks, no vector RAG yet) and future scope.
