# 09. Practical Coding Viva Tasks (20 Real Scenarios)

Every answer below points to the **exact files and functions in your codebase** and shows concise changes without touching your live files.

---

### 1. How to Add a New AI Agent (e.g., ESG / Technical Analyst Agent)
- **What changes:** Create agent class + Pydantic output schema + register definition in `AGENT_DEFINITIONS`.
- **Files:** `backend/schemas/esg_schema.py`, `backend/agents/esg_agent.py`, `backend/services/research_service.py` (`AGENT_DEFINITIONS`).
- **Short Code:**
```python
class ESGAgent:
    def __init__(self, llm_manager: LLMManager):
        self.llm_manager = llm_manager
    async def run(self, *, company_name: str, ticker: str):
        return await invoke_structured_llm(
            llm_manager=self.llm_manager,
            system_prompt="Analyze ESG factors.",
            user_prompt=f"{company_name} ({ticker})",
            schema_cls=ESGOutput,
        )
```
- **Test:** Unit-test `ESGAgent.run()` with a mocked `LLMManager` in `backend/tests/` and assert `ESGOutput.model_validate(...)` passes.

---

### 2. How to Connect a New Agent to LangGraph
- **Files & Functions:** [backend/graph/nodes.py](file:///c:/Users/ACER/Documents/Projects/Multi-Agent%20Investment%20Research%20Assistant/backend/graph/nodes.py) (`ResearchGraphNodes`) & [backend/graph/workflow.py](file:///c:/Users/ACER/Documents/Projects/Multi-Agent%20Investment%20Research%20Assistant/backend/graph/workflow.py) (`build_research_workflow`).
- **Short Code:**
```python
graph.add_node("esg_agent", nodes.esg_node)
graph.add_edge("research_agent", "esg_agent")      # parallel fan-out
graph.add_edge("esg_agent", "risk_agent")          # join before risk_agent
```
- **Test:** Run `pytest backend/tests/test_phase3_agents_and_graph.py -v` and inspect `final_state["agent_statuses"]`.

---

### 3. How to Add a New FastAPI Endpoint
- **Files & Functions:** Create route in e.g. [backend/api/routes/analytics.py](file:///c:/Users/ACER/Documents/Projects/Multi-Agent%20Investment%20Research%20Assistant/backend/api/routes/analytics.py) (or register a new router in `create_app()` in `backend/main.py`).
- **Short Code:**
```python
@router.get("/peers/{ticker}")
async def get_peers(ticker: str, current_user: User = Depends(get_current_user)):
    return {"ticker": ticker.strip().upper(), "peers": []}
```
- **Test:** Check `/docs` Swagger UI or test with `AsyncClient` in `backend/tests/`.

---

### 4. How to Add a New Field to Shared `ResearchState`
- **File & Symbol:** [backend/graph/state.py](file:///c:/Users/ACER/Documents/Projects/Multi-Agent%20Investment%20Research%20Assistant/backend/graph/state.py) (`ResearchState`).
- **Short Code:**
```python
class ResearchState(TypedDict, total=False):
    esg_findings: Dict[str, Any]
    # If multiple parallel nodes update a list/dict, attach a reducer:
    custom_notes: Annotated[List[str], add]
```
- **Test:** Verify node return dict `{"esg_findings": findings}` is preserved in `workflow.ainvoke(initial_state)`.

---

### 5. How to Modify an Existing Agent Prompt
- **File & Symbol:** e.g., `RISK_SYSTEM_PROMPT` in [backend/agents/risk_agent.py](file:///c:/Users/ACER/Documents/Projects/Multi-Agent%20Investment%20Research%20Assistant/backend/agents/risk_agent.py) or `RESEARCH_SYSTEM_PROMPT` in `research_agent.py`.
- **Short Code:** Edit the module-level constant string (keep strict JSON & anti-hallucination rules intact).
- **Test:** Run `pytest backend/tests/test_phase3_agents_and_graph.py` and verify structured output still matches `RiskAnalystOutput`.

---

### 6. How to Add a New LLM Provider (e.g., Anthropic / DeepSeek)
- **Files & Functions:** Subclass `BaseLLMProvider` in `backend/llm/providers/`, register in `PROVIDER_REGISTRY` ([llm_manager.py](file:///c:/Users/ACER/Documents/Projects/Multi-Agent%20Investment%20Research%20Assistant/backend/llm/llm_manager.py#L40-L44)), add config spec in `build_provider_specs()` ([config.py](file:///c:/Users/ACER/Documents/Projects/Multi-Agent%20Investment%20Research%20Assistant/backend/llm/config.py)), and add `SecretStr` field in `Settings` (`backend/core/config.py`).
- **Short Code:**
```python
PROVIDER_REGISTRY["deepseek"] = DeepSeekProvider
# Add ProviderSpec(..., priority=4, role="Third Fallback") in build_provider_specs()
```
- **Test:** Add mocked failover unit test in `backend/tests/test_llm_manager.py`.

---

### 7. How to Handle an API Timeout
- **Files:** `backend/tools/company_info_tool.py` (`get_company_info`), `backend/tools/search_tool.py`, `backend/llm/providers/gemini_provider.py` (`generate`).
- **Short Code:** Wrap async I/O in `asyncio.wait_for(..., timeout=12.0)` or `httpx.AsyncClient(timeout=self.timeout)`, catch `asyncio.TimeoutError` / `httpx.TimeoutException`, and return a structured error dict (for tools) or raise `LLMTimeoutError` (for LLMs so `LLMManager` falls back).
- **Test:** Mock `asyncio.wait_for` or `httpx` raising `TimeoutException` in `pytest` and assert graceful fallback / non-crashing limitation entry.

---

### 8. How to Handle Missing Financial Data
- **File & Function:** [backend/tools/financial_metrics.py](file:///c:/Users/ACER/Documents/Projects/Multi-Agent%20Investment%20Research%20Assistant/backend/tools/financial_metrics.py) (`compute_financial_metrics`, `_safe_ratio_pct`).
- **Short Code:**
```python
def _safe_ratio_pct(numerator, denominator):
    if numerator is None or denominator is None or denominator == 0:
        return None  # Never replace missing values with 0
    return round((numerator / denominator) * 100.0, 2)
```
- **Test:** Run `test_financial_metrics_deterministic_calculations_and_edge_cases` in `test_phase3_agents_and_graph.py`.

---

### 9. How to Validate a Stock Ticker
- **Files:** [research_api_schema.py](file:///c:/Users/ACER/Documents/Projects/Multi-Agent%20Investment%20Research%20Assistant/backend/api/schemas/research_api_schema.py#L16-L22) (`ResearchStartRequest.normalize_ticker`) and [company_info_tool.py](file:///c:/Users/ACER/Documents/Projects/Multi-Agent%20Investment%20Research%20Assistant/backend/tools/company_info_tool.py#L38-L44).
- **Short Code:**
```python
cleaned = value.strip().upper()
if not cleaned or not all(c.isalnum() or c in ".-" for c in cleaned):
    raise ValueError("Ticker must contain only alphanumeric characters, dots, or hyphens.")
```
- **Test:** `POST /api/research/start` with `"NVDA!!"` returns HTTP `422`; nonexistent ticker like `"INVALID999"` triggers `test_invalid_ticker_handled_gracefully`.

---

### 10. How to Add a New Financial Metric (e.g., Operating Margin)
- **Files:** [financial_metrics.py](file:///c:/Users/ACER/Documents/Projects/Multi-Agent%20Investment%20Research%20Assistant/backend/tools/financial_metrics.py) (`compute_financial_metrics`) + [financial_schema.py](file:///c:/Users/ACER/Documents/Projects/Multi-Agent%20Investment%20Research%20Assistant/backend/schemas/financial_schema.py) (`FinancialAnalystOutput`).
- **Short Code:**
```python
op_inc_series = _find_line_item(inc, ("Operating Income", "EBIT"))
_, latest_op = _latest_two_non_null(op_inc_series)
operating_margin = _safe_ratio_pct(latest_op[1] if latest_op else None, latest_rev[1] if latest_rev else None)
```
- **Test:** Assert `operating_margin` calculation with known numbers and `None` edge case in `test_phase3_agents_and_graph.py`.

---

### 11. How to Modify the Research Report Structure
- **Files:** [report_schema.py](file:///c:/Users/ACER/Documents/Projects/Multi-Agent%20Investment%20Research%20Assistant/backend/schemas/report_schema.py) (`FinalReportOutput`) + [report_agent.py](file:///c:/Users/ACER/Documents/Projects/Multi-Agent%20Investment%20Research%20Assistant/backend/agents/report_agent.py) (`REPORT_SYSTEM_PROMPT` & fallback builder) + [ResearchReport.jsx](file:///c:/Users/ACER/Documents/Projects/Multi-Agent%20Investment%20Research%20Assistant/src/pages/ResearchReport.jsx).
- **Test:** Validate `FinalReportOutput.model_validate(...)` and inspect rendered section in `ResearchReport.jsx`.

---

### 12. How to Connect a Frontend Button to a Backend API
- **Files:** Add method in [src/services/api.js](file:///c:/Users/ACER/Documents/Projects/Multi-Agent%20Investment%20Research%20Assistant/src/services/api.js) (`apiService`), call it from a React page `onClick` handler with loading/error states.
- **Short Code:**
```javascript
// src/services/api.js
getCompanyPeers: (ticker) => request(`/api/analytics/peers/${encodeURIComponent(ticker)}`),
```
- **Test:** Verify Network tab in browser DevTools (`200 OK` with `Authorization: Bearer ...`) and run `npx vitest run`.

---

### 13. How to Debug a Failed Agent
- **Steps & Files:**
  1. Check `GET /api/agents/status?research_id=<id>` and `GET /api/agents/logs?research_id=<id>` (or **Agent Monitoring** page).
  2. Inspect `AgentExecution.error_message` and `Research.error_summary` in DB ([models.py](file:///c:/Users/ACER/Documents/Projects/Multi-Agent%20Investment%20Research%20Assistant/backend/db/models.py)).
  3. Inspect `invoke_structured_llm()` in [base.py](file:///c:/Users/ACER/Documents/Projects/Multi-Agent%20Investment%20Research%20Assistant/backend/agents/base.py) to see if JSON parsing/repair failed or if an external API timed out.

---

### 14. How to Test an API Endpoint
- **Options:**
  1. **Automated (`pytest`):** Use `httpx.AsyncClient` + FastAPI test app (`backend/tests/test_api_endpoints.py`, `test_phase4_production.py`) with mocked LLM/tools.
  2. **Manual:** Open Swagger UI (`http://localhost:8000/docs`) or run `Invoke-RestMethod http://localhost:8000/api/health`.

---

### 15. How to Manage Environment Variables Securely
- **Files:** `.env` (gitignored), `.env.example`, [backend/core/config.py](file:///c:/Users/ACER/Documents/Projects/Multi-Agent%20Investment%20Research%20Assistant/backend/core/config.py) (`Settings` with `SecretStr` and `get_secret_values()`).
- **Rule:** Never prefix secrets with `VITE_`; keep all keys backend-only and validate non-placeholder keys via `settings.has_valid_key(...)`.

---

### 16. How to Handle Invalid LLM / JSON API Responses
- **File & Function:** `invoke_structured_llm()` in [backend/agents/base.py](file:///c:/Users/ACER/Documents/Projects/Multi-Agent%20Investment%20Research%20Assistant/backend/agents/base.py#L59-L81).
- **Short Code:** Strips markdown code fences (`_extract_json_payload`), parses JSON, validates against `schema_cls.model_validate()`, and on `JSONDecodeError`/`ValidationError` runs **one repair prompt** at `temperature=0.0`.

---

### 17. How to Implement Conditional Agent Execution
- **Files:** [backend/graph/routing.py](file:///c:/Users/ACER/Documents/Projects/Multi-Agent%20Investment%20Research%20Assistant/backend/graph/routing.py) (`route_after_valuation`) & [workflow.py](file:///c:/Users/ACER/Documents/Projects/Multi-Agent%20Investment%20Research%20Assistant/backend/graph/workflow.py#L80-L87).
- **Short Code:**
```python
graph.add_conditional_edges(
    "valuation_agent",
    route_after_valuation,
    {"portfolio_agent": "portfolio_agent", "skip_portfolio": "skip_portfolio"},
)
```
- **Test:** Run workflow once with `portfolio_holdings=[]` (`status="Skipped"`) and once with holdings (`status="Completed"`).

---

### 18. How to Add a New Report Section (e.g., Peer Valuation Matrix)
- **Steps:** Add field to `FinalReportOutput` (`report_schema.py`) → mention field in `REPORT_SYSTEM_PROMPT` (`report_agent.py`) → map in `ReportGeneratorAgent.run()` fallback → render Card in `src/pages/ResearchReport.jsx`.

---

### 19. How to Improve Logging Without Leaking Secrets
- **Files:** [backend/core/logging.py](file:///c:/Users/ACER/Documents/Projects/Multi-Agent%20Investment%20Research%20Assistant/backend/core/logging.py) & `backend/core/middleware.py`.
- **Implementation:** Structured logging attaches `X-Request-ID` (`request.state.request_id`) and runs a custom redaction filter over `settings.get_secret_values()` so raw API keys or JWT secrets are masked as `***REDACTED***`. Never log `request.headers["authorization"]` or raw passwords.

---

### 20. How to Handle Partial Workflow Failures Gracefully
- **Files:** [backend/agents/financial_agent.py](file:///c:/Users/ACER/Documents/Projects/Multi-Agent%20Investment%20Research%20Assistant/backend/agents/financial_agent.py#L113-L136), [report_agent.py](file:///c:/Users/ACER/Documents/Projects/Multi-Agent%20Investment%20Research%20Assistant/backend/agents/report_agent.py#L174-L217), [nodes.py](file:///c:/Users/ACER/Documents/Projects/Multi-Agent%20Investment%20Research%20Assistant/backend/graph/nodes.py#L250).
- **Pattern:** If e.g. `NewsSentimentAgent` hits rate limits or `ReportGeneratorAgent` LLM fails, agents catch exceptions locally, return structured partial outputs + `limitations`, record errors in `ResearchState["error_info"]`, and `report_node` sets `execution_status = "completed_with_warnings"` instead of crashing the whole workflow.
- **Test:** Run `test_partial_report_preserved_when_news_agent_rate_limited` in `backend/tests/test_phase3_agents_and_graph.py`.
