# The Research Desk — Backend & Multi-Agent Intelligence System (Phases 2 & 3)

FastAPI backend providing:
- **Phase 2:** Centralized multi-provider LLM orchestration (`Google Gemini → OpenRouter → Groq`) with automatic fallback, structured JSON logging, and secret masking.
- **Phase 3:** Seven specialized AI agents orchestrated through **LangGraph** with parallel execution, deterministic Python financial/valuation/portfolio engines, source-grounded news & web intelligence, and Server-Sent Events (SSE) live monitoring.

---

## Seven Specialized AI Agents (`backend/agents/`)

1. **Research Agent** (`research_agent.py`) — Retrieves Yahoo Finance profile (`company_info_tool.py`) and web/IR intelligence (`search_tool.py` via Tavily), producing company overview, business model, segments, competitors, and verified sources.
2. **Financial Analyst Agent** (`financial_agent.py`) — Pulls annual/quarterly financial statements (`financial_data_tool.py`), computes Revenue Growth, Net Margin, ROE, ROA, Debt-to-Equity, EPS, and Free Cash Flow deterministically in Python/Pandas (`financial_metrics.py`), and synthesizes findings.
3. **News & Sentiment Agent** (`news_agent.py`) — Aggregates deduplicated recent articles from NewsAPI & Tavily (`news_tool.py`), verifies publication timestamps, and classifies Positive/Negative/Neutral sentiment.
4. **Risk Analyst Agent** (`risk_agent.py`) — Synthesizes evidence-grounded risks across Financial, Market, Business, Competitive, Regulatory, Geopolitical, Operational, and Valuation categories with confirmed vs. potential classification.
5. **Valuation Agent** (`valuation_agent.py`) — Computes P/E, P/B, EV/EBITDA, a 5-year unlevered DCF model, WACC × terminal growth sensitivity grid, and peer comps in Python (`valuation_tool.py`).
6. **Portfolio Analyst Agent** (`portfolio_agent.py`) — Conditionally analyzes user-supplied portfolio holdings (`portfolio_tool.py`) for weights, sector concentration, annualized return/volatility, Sharpe ratio, and correlations (skips cleanly if no holdings are provided).
7. **Report Generator Agent** (`report_agent.py`) — Combines all outputs into a unified, source-attributed research report surfacing conflicting conclusions, preserving exact metrics, and flagging partial reports on upstream failures.

---

## LangGraph Workflow (`backend/graph/`)

```text
START
  └─▶ research_agent
        ├─▶ financial_agent ─┐  (Parallel Fan-Out)
        └─▶ news_agent      ─┴─▶ risk_agent ─▶ valuation_agent ─▶ [portfolio_agent | skip_portfolio] ─▶ report_generator ─▶ END
```

---

## API Endpoints

### Phase 2 (LLM Infrastructure)
| Method | Path | Description |
| :--- | :--- | :--- |
| `GET` | `/api/health` | Backend health, uptime, and configured LLM count |
| `GET` | `/api/system/info` | Version, phase, CORS, and boolean integration flags |
| `GET` | `/api/llm/providers` | Configured providers, priority order, and `configured` vs `verified` status |
| `GET` | `/api/llm/status` | Full LLM status snapshot, fallback chain, and request stats |
| `POST` | `/api/llm/chat` | Direct prompt execution through centralized `LLMManager` |

### Phase 3 (Multi-Agent Research & Monitoring)
| Method | Path | Description |
| :--- | :--- | :--- |
| `POST` | `/api/research/start` | Launch asynchronous LangGraph research workflow |
| `POST` | `/api/research/analyze` | Launch workflow (pass `?wait=true` to await completion) |
| `GET` | `/api/research/history` | List executed research runs in memory |
| `GET` | `/api/research/{research_id}` | Poll workflow progress, agent statuses, and partial outputs |
| `GET` | `/api/research/{research_id}/report` | Retrieve final structured report and all agent outputs |
| `GET` | `/api/research/{research_id}/stream` | Server-Sent Events (SSE) stream of live agent progress & logs |
| `GET` | `/api/agents/status` | Current status of all 7 agents (`Idle`, `Running`, `Completed`, `Failed`, `Skipped`) |
| `GET` | `/api/agents/logs` | Chronological activity logs for the active or specified run |

---

## Setup & Testing

```powershell
# Start Backend
.\backend\.venv\Scripts\uvicorn.exe backend.main:app --host 0.0.0.0 --port 8000 --reload

# Run Mocked Unit & Integration Test Suite (no paid credits spent)
.\backend\.venv\Scripts\python.exe -m pytest backend\tests -v
```
