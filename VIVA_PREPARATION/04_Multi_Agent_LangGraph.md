# 04. All 7 AI Agents & LangGraph Implementation

All seven agents live in `backend/agents/`, validate outputs against Pydantic models in `backend/schemas/`, share `invoke_structured_llm()` in `backend/agents/base.py`, and are wired into `StateGraph(ResearchState)` by `ResearchGraphNodes` (`backend/graph/nodes.py`) and `build_research_workflow()` (`backend/graph/workflow.py`).

> **Important Code Reality Notes:**
> 1. **Portfolio Analyst Agent** is purely deterministic Python (`PortfolioTool`)—it accepts `llm_manager` in `__init__` for uniform signatures, **but does not invoke an LLM**.
> 2. **`research_type`** (e.g., `financial_analysis` vs `complete_analysis`) is passed to `ReportGeneratorAgent`, **but does not alter which nodes run in `workflow.py`**—all 7 steps always execute (with Portfolio conditionally skipped if holdings are empty).

---

## Agent 1: Research Agent
- **Source File & Important Symbols:** [research_agent.py](file:///c:/Users/ACER/Documents/Projects/Multi-Agent%20Investment%20Research%20Assistant/backend/agents/research_agent.py) (`ResearchAgent.run`, `RESEARCH_SYSTEM_PROMPT`); schema `ResearchAgentOutput` (`backend/schemas/research_schema.py`); wrapped by `ResearchGraphNodes.research_node`.
- **Purpose:** Acts as the Company Research Specialist—collects verified company metadata, business model, products, revenue segments, competitors, growth opportunities, and recent developments.
- **Input:** `company_name`, `ticker`.
- **Output:** Tuple `(research_output_dict, company_info_raw_dict, agent_meta_dict)` conforming to `ResearchAgentOutput` (`business_overview`, `business_model`, `products`, `revenue_segments`, `industry`, `competitors`, `competitive_advantages`, `growth_opportunities`, `recent_developments`, `sources`, `data_timestamp`, `limitations`).
- **Tools Used:** `CompanyInfoTool.get_company_info()` (`yfinance`), `TavilySearchTool.search()`, and `TavilySearchTool.search_company_website()`.
- **LLM Used:** Centralized `LLMManager` (`temperature=0.2`, `max_tokens=2200`).
- **Processing Logic:**
  1. Fetches `yfinance` profile via `CompanyInfoTool`.
  2. Searches general company context + official company website via `TavilySearchTool`.
  3. Deduplicates collected `SourceItem` URLs.
  4. **Short-circuit guard:** If ticker is invalid *and* Tavily returned zero results, returns `status="Failed"` immediately without wasting an LLM call.
  5. Calls `invoke_structured_llm()` with `ResearchAgentOutput`, merges back any `raw_sources` omitted by the LLM, and preserves raw summary fallback if LLM fails.
- **Inter-Agent Communication:** Populates `company_info_raw` (reused by `ValuationAgent` so it avoids duplicate `yfinance` profile calls unless missing) and `research_findings` (read by `RiskAnalystAgent`, `ValuationAgent`, and `ReportGeneratorAgent`).

---

## Agent 2: Financial Analyst Agent
- **Source File & Important Symbols:** [financial_agent.py](file:///c:/Users/ACER/Documents/Projects/Multi-Agent%20Investment%20Research Assistant/backend/agents/financial_agent.py) (`FinancialAnalystAgent.run`, `FINANCIAL_SYSTEM_PROMPT`, `_FinancialNarrativeOutput`); schema `FinancialAnalystOutput` (`backend/schemas/financial_schema.py`); wrapped by `financial_node`.
- **Purpose:** Evaluates multi-period income statements, balance sheets, cash flows, and financial health without ever letting the LLM compute ratios.
- **Input:** `company_name`, `ticker`.
- **Output:** `FinancialAnalystOutput` (`revenue`, `net_income`, `eps` dicts by period, `revenue_growth`, `net_profit_growth`, `profit_margin`, `roe`, `roa`, `debt_to_equity`, `cash_flow_analysis`, `balance_sheet_summary`, `financial_health`, `key_findings`, `data_period`, `currency`, `limitations`).
- **Tools Used:** `FinancialDataTool.get_financial_statements()` (`yfinance` annual statements with quarterly fallback) + deterministic `compute_financial_metrics()` (`backend/tools/financial_metrics.py`).
- **LLM Used:** `LLMManager` (`temperature=0.15`, `max_tokens=1000`) **only** to produce narrative `key_findings` from already-computed Python metrics.
- **Processing Logic:**
  1. Pulls statements from Yahoo Finance and computes every ratio and health rating (`Strong`, `Healthy`, `Moderate`, `Fragile`, `Insufficient Data`) deterministically in Python.
  2. If statement data is unavailable, returns early with `None` metrics and explicit limitations.
  3. Sends computed metrics JSON to `invoke_structured_llm()` for concise `key_findings`. If LLM fails, **preserves all Python ratios** and builds deterministic fallback bullet findings (`status="Completed"` with error recorded).
- **Inter-Agent Communication:** Runs **in parallel** with `NewsSentimentAgent` after `ResearchAgent`. Outputs `financial_findings` to `RiskAnalystAgent`, `ValuationAgent`, and `ReportGeneratorAgent`.

---

## Agent 3: News & Sentiment Agent
- **Source File & Important Symbols:** [news_agent.py](file:///c:/Users/ACER/Documents/Projects/Multi-Agent%20Investment%20Research%20Assistant/backend/agents/news_agent.py) (`NewsSentimentAgent.run`, `NEWS_SYSTEM_PROMPT`); schema `NewsSentimentOutput` (`backend/schemas/news_schema.py`); wrapped by `news_node`.
- **Purpose:** Collects recent financial news, removes duplicates, filters stale items, and classifies market-moving sentiment.
- **Input:** `company_name`, `ticker`.
- **Output:** `NewsSentimentOutput` (`overall_sentiment`, `positive_news`, `negative_news`, `neutral_news`, `important_events`, `sentiment_summary`, `sources`, `limitations`).
- **Tools Used:** `NewsTool.fetch_company_news()` (`backend/tools/news_tool.py`), combining **NewsAPI** (`https://newsapi.org/v2/everything`) + **Tavily Search** with `_is_duplicate_article()` (`difflib.SequenceMatcher` >= 0.82 or normalized URL match).
- **LLM Used:** `LLMManager` (`temperature=0.15`, `max_tokens=2400`).
- **Processing Logic:** Fetches deduplicated recent articles; if 0 articles found, skips LLM and returns `"Neutral"` with limitations. Otherwise passes deduplicated articles + current UTC timestamp to `invoke_structured_llm()` to classify each article (`Positive`/`Negative`/`Neutral`) and summarize impact. On LLM failure, returns `status="Failed"` while keeping raw `SourceItem` URLs.
- **Inter-Agent Communication:** Runs **in parallel** with `FinancialAnalystAgent`. Sends `news_findings` and `source_metadata` to `RiskAnalystAgent` and `ReportGeneratorAgent`.

---

## Agent 4: Risk Analyst Agent
- **Source File & Important Symbols:** [risk_agent.py](file:///c:/Users/ACER/Documents/Projects/Multi-Agent%20Investment%20Research%20Assistant/backend/agents/risk_agent.py) (`RiskAnalystAgent.run`, `RISK_SYSTEM_PROMPT`); schema `RiskAnalystOutput` (`backend/schemas/risk_schema.py`); wrapped by `risk_node`.
- **Purpose:** Performs an evidence-grounded 8-category investment risk audit (`Financial`, `Market`, `Business`, `Competitive`, `Regulatory`, `Geopolitical`, `Operational`, `Valuation`).
- **Input:** `company_name`, `ticker`, plus upstream `research_findings`, `financial_findings`, and `news_findings`.
- **Output:** `RiskAnalystOutput` (`overall_risk_level`, `risk_summary`, `risks` list of `RiskItem` with `severity` in `{Low, Medium, High, Critical}` and `confidence_status` in `{confirmed, potential}`, `evidence`, `potential_impact`, `source`, `uncertainties`, `limitations`).
- **Tools Used:** None directly—pure synthesis over upstream agents' verified findings.
- **LLM Used:** `LLMManager` (`temperature=0.2`, `max_tokens=2200`).
- **Processing Logic:** Extracts key fields from Research, Financial, and News state outputs and enforces evidence citations + confirmed vs potential separation via `RISK_SYSTEM_PROMPT`.
- **Inter-Agent Communication:** Executes after the `[financial_agent, news_agent]` synchronization barrier; feeds `risk_findings` forward toward `ReportGeneratorAgent` (via `valuation_agent`).

---

## Agent 5: Valuation Agent
- **Source File & Important Symbols:** [valuation_agent.py](file:///c:/Users/ACER/Documents/Projects/Multi-Agent%20Investment%20Research%20Assistant/backend/agents/valuation_agent.py) (`ValuationAgent.run`, `VALUATION_SYSTEM_PROMPT`, `_ValuationScenarios`); schema `ValuationOutput` (`backend/schemas/valuation_schema.py`); wrapped by `valuation_node`.
- **Purpose:** Estimates equity valuation using market multiples, 5-year unlevered DCF, WACC/terminal-growth sensitivity matrix, peer comps, and bull/bear narratives.
- **Input:** `company_name`, `ticker`, `company_info_raw`, `financial_findings`, `research_findings`.
- **Output:** `ValuationOutput` (`current_price`, `pe_ratio`, `pb_ratio`, `ev_ebitda`, `dcf_intrinsic_value`, `implied_upside_pct`, `valuation_status`, `assumptions`, `sensitivity_analysis`, `peer_comparison`, `bullish_scenario`, `bearish_scenario`, `currency`, `limitations`).
- **Tools Used:** `ValuationTool.run_valuation()` (`backend/tools/valuation_tool.py` using NumPy + `yfinance` peer lookups) + `CompanyInfoTool` fallback if `company_info_raw` wasn't populated.
- **LLM Used:** `LLMManager` (`temperature=0.2`, `max_tokens=900`) **only** for `_ValuationScenarios` (`bullish_scenario`, `bearish_scenario`). Never calculates or edits prices/DCF numbers.
- **Processing Logic:**
  1. Extracts uppercase peer tickers (if present in `research_findings["competitors"]`).
  2. Runs deterministic Python valuation (CAPM-inspired WACC from beta, 5-year FCF CAGR/revenue-growth projection, enterprise-to-equity bridge subtracting net debt, 3×3 sensitivity grid).
  3. Generates bull/bear scenarios via LLM; preserves quantitative model on LLM failure.
- **Inter-Agent Communication:** Passes `valuation_findings` downstream and precedes `route_after_valuation` conditional edge.

---

## Agent 6: Portfolio Analyst Agent
- **Source File & Important Symbols:** [portfolio_agent.py](file:///c:/Users/ACER/Documents/Projects/Multi-Agent%20Investment%20Research%20Assistant/backend/agents/portfolio_agent.py) (`PortfolioAnalystAgent.run`); schema `PortfolioAnalysisOutput` (`backend/schemas/portfolio_schema.py`); wrapped by `portfolio_node` and `skip_portfolio_node`.
- **Purpose:** Evaluates optional user-submitted portfolio holdings for allocation, sector concentration, return, volatility, Sharpe ratio, and pairwise correlation.
- **Input:** Optional `portfolio_holdings` (`[{"ticker", "quantity", "average_price"}, ...]`).
- **Output:** `PortfolioAnalysisOutput` (`available`, `status_message`, `total_value`, `total_cost_basis`, `total_return_pct`, `asset_allocation`, `sector_concentration`, `annualized_return_pct`, `annualized_volatility_pct`, `sharpe_ratio`, `correlation_matrix`, `diversification_issues`, `concentration_risks`, `holdings`, `limitations`).
- **Tools Used:** `PortfolioTool.analyze_portfolio()` (`backend/tools/portfolio_tool.py` using `yfinance`, `Pandas`, `NumPy`).
- **LLM Used:** **None.** (Purely quantitative Python analytics; `self.llm_manager` is accepted in constructor only for interface consistency.)
- **Processing Logic:** LangGraph conditional edge `route_after_valuation` sends empty holdings to `skip_portfolio_node` (`status="Skipped"`, `available=False`). Non-empty holdings go to `portfolio_node`, which runs 1-year `yf.download` + covariance/correlation math.
- **Inter-Agent Communication:** Feeds `portfolio_findings` into `ReportGeneratorAgent`.

---

## Agent 7: Report Generator Agent
- **Source File & Important Symbols:** [report_agent.py](file:///c:/Users/ACER/Documents/Projects/Multi-Agent%20Investment%20Research%20Assistant/backend/agents/report_agent.py) (`ReportGeneratorAgent.run`, `REPORT_SYSTEM_PROMPT`); schema `FinalReportOutput` (`backend/schemas/report_schema.py`); wrapped by `report_node`.
- **Purpose:** Combines outputs from all six upstream agents into a unified, non-repetitive, source-attributed institutional report that explicitly surfaces conflicting conclusions and partial failures.
- **Input:** `company_name`, `ticker`, `research_type`, all six `*_findings` dicts, and `error_info`.
- **Output:** `FinalReportOutput` (`executive_summary`, `company_overview`, `business_model_analysis`, `financial_performance`, `news_sentiment_analysis`, `risk_assessment`, `valuation_analysis`, `portfolio_analysis`, `bullish_scenario`, `bearish_scenario`, `key_findings`, `conflicting_conclusions`, `research_limitations`, `sources`, `key_metrics_snapshot`, `partial_report`, `generated_at`).
- **Tools Used:** Deterministic helpers `_collect_all_sources()` and `_collect_all_limitations()`, plus `metrics_snapshot` built in Python.
- **LLM Used:** `LLMManager` (`temperature=0.25`, `max_tokens=3200`).
- **Processing Logic:** Aggregates all sources and errors, sets `partial_report=bool(agent_errors)`, calls `invoke_structured_llm()`, locks `key_metrics_snapshot` and merged `sources`/`limitations`, and if LLM fails, constructs a deterministic fallback `FinalReportOutput` with `partial_report=True` so upstream quantitative work is never lost.
- **Inter-Agent Communication:** Terminal node (`report_generator -> END`), setting `execution_status` to `"completed"` or `"completed_with_warnings"`.
