# 03. Important AI, ML & GenAI Concepts (Mapped to This Project)

> **Important Viva Honesty Note:** Notice items **16, 17, and 18 (RAG, Embeddings, Vector Databases)**. Our codebase **does NOT currently implement a vector database or embedding-based RAG**. Instead, it uses **live API tool-grounded retrieval** (`yfinance`, `TavilySearchTool`, `NewsTool`) and injects fetched context directly into prompts. Explaining both the concept *and* why our project chose live API retrieval over static vector stores will score top marks!

---

### 1. Artificial Intelligence (AI)
- **Simple Definition:** The broad field of computer science focused on building systems capable of performing tasks that typically require human intelligence—such as reasoning, pattern recognition, planning, and decision support.
- **In Our Project:** Automating institutional investment research by combining rule-based financial computation with LLM reasoning across 7 cooperating software agents.

### 2. Machine Learning (ML)
- **Simple Definition:** A subset of AI where algorithms learn patterns from historical data rather than being explicitly programmed with `if-else` rules for every case.
- **In Our Project:** While we do not train custom ML models from scratch, the underlying foundation models (Gemini, Llama 3.3 via OpenRouter/Groq) are large-scale neural ML models trained on vast corpora.

### 3. Deep Learning (DL)
- **Simple Definition:** A subset of ML using multi-layered Artificial Neural Networks (especially the **Transformer** architecture with self-attention) to process complex unstructured data like text, images, and audio.
- **In Our Project:** Powers all three LLM inference providers via Transformer-based language models.

### 4. Generative AI (GenAI)
- **Simple Definition:** AI models capable of generating new content—text, structured JSON, code, images, or audio—rather than just classifying inputs into labels.
- **In Our Project:** Generates structured company overviews, news sentiment summaries, risk audits, bullish/bearish valuation commentary, and unified investment research reports (`FinalReportOutput`).

### 5. Large Language Models (LLMs)
- **Simple Definition:** Deep learning Transformer models trained on massive text datasets (billions of parameters) that understand instructions, summarize context, classify sentiment, and output structured text/JSON.
- **In Our Project:** We configure three LLM backends in `backend/core/config.py`: `gemini-2.5-flash` (Google Gemini), `meta-llama/llama-3.3-70b-instruct` (OpenRouter), and `llama-3.3-70b-versatile` (Groq).

### 6. AI Agents
- **Simple Definition:** An autonomous software component that perceives context (inputs/tools), reasons using an LLM or rules, calls external tools/APIs, and produces structured actions or outputs toward a defined goal.
- **In Our Project:** Each specialist class in `backend/agents/` (e.g., `ResearchAgent`, `FinancialAnalystAgent`, `RiskAnalystAgent`) has a single financial role, dedicated tools, and a Pydantic output contract.

### 7. Multi-Agent Systems (MAS)
- **Simple Definition:** A system where multiple specialized agents collaborate—passing findings downstream, running independent tasks in parallel, and merging perspectives—to solve a problem too complex for one agent alone.
- **In Our Project:** 7 agents collaborate via `ResearchState`. For example, `RiskAnalystAgent` synthesizes upstream outputs from `ResearchAgent`, `FinancialAnalystAgent`, and `NewsSentimentAgent`, and `ReportGeneratorAgent` combines all 6 upstream outputs and flags conflicting conclusions.

### 8. Agentic AI
- **Simple Definition:** AI systems designed around workflows with planning, tool use, state memory, conditional branching, and error recovery—moving beyond single-turn Q&A.
- **In Our Project:** Shown in `backend/graph/workflow.py` (parallel fan-out, conditional portfolio branch, partial-failure survival via `completed_with_warnings`, and JSON schema self-repair in `invoke_structured_llm()`).

### 9. LangChain
- **Simple Definition:** An open-source Python/JS framework providing unified abstractions (`ChatGoogleGenerativeAI`, `ChatOpenAI`, `ChatGroq`, `AIMessage`, prompts, token metadata) to talk to different LLM APIs consistently.
- **In Our Project:** Used inside `backend/llm/providers/` (`gemini_provider.py`, `openrouter_provider.py`, `groq_provider.py`) so `LLMManager` calls `await client.ainvoke(prompt)` identically regardless of provider.

### 10. LangGraph
- **Simple Definition:** A graph-based orchestration library built on top of LangChain for stateful, multi-actor agent workflows using directed graphs (DAGs/cycles), shared state reducers, and conditional routing.
- **In Our Project (Core Component):** `StateGraph(ResearchState)` in `backend/graph/workflow.py` orchestrates all 7 agents, runs `financial_agent` and `news_agent` concurrently, synchronizes them before `risk_agent`, and conditionally routes around `portfolio_agent`.

### 11. Nodes and Edges (in LangGraph)
- **Simple Definition:**
  - **Node:** A Python function/step that receives the current state, performs work (e.g., runs an agent), and returns partial state updates (`backend/graph/nodes.py` methods like `research_node`, `financial_node`).
  - **Edge:** A directed connection defining execution order (`graph.add_edge("research_agent", "financial_agent")`). Adding two outgoing edges from `research_agent` creates parallel execution.

### 12. State Management
- **Simple Definition:** Maintaining a single shared memory object across all workflow steps so later agents can read earlier agents' outputs without re-fetching data.
- **In Our Project (Deep Detail):** `ResearchState(TypedDict, total=False)` in `backend/graph/state.py` stores inputs (`company_name`, `ticker`, `portfolio_holdings`), raw data (`company_info_raw`), findings from all 7 agents, and reducer-annotated telemetry (`agent_statuses` with `_merge_dicts`, `error_info` with `_merge_dicts`, `source_metadata` and `execution_logs` with `operator.add`) so parallel nodes never overwrite each other.

### 13. Conditional Edges
- **Simple Definition:** A dynamic graph branch where a routing function inspects the current state at runtime and decides which node executes next.
- **In Our Project:** `route_after_valuation(state)` in `backend/graph/routing.py` checks `len(state.get("portfolio_holdings") or []) > 0`. If true → `"portfolio_agent"`; if false → `"skip_portfolio"`.

### 14. Tool Calling
- **Simple Definition:** Giving AI agents deterministic functions or external API wrappers to fetch live facts and perform exact calculations instead of guessing from LLM memory.
- **In Our Project (Important Distinction!):** Rather than letting the LLM decide arbitrary function calls dynamically (autonomous ReAct loops), our agents use **deterministic pipeline tool invocation**: Python tools (`CompanyInfoTool`, `FinancialDataTool`, `compute_financial_metrics`, `NewsTool`, `TavilySearchTool`, `ValuationTool`, `PortfolioTool`) fetch and calculate verified JSON first, and then pass that verified context to `invoke_structured_llm()`. This makes execution faster, safer, and cheaper.

### 15. Prompt Engineering
- **Simple Definition:** Crafting clear system instructions, role definitions, rules, and output formatting constraints so an LLM generates accurate, structured responses.
- **In Our Project:** Every LLM-backed agent defines a strict system prompt (e.g., `FINANCIAL_SYSTEM_PROMPT`, `RISK_SYSTEM_PROMPT`, `REPORT_SYSTEM_PROMPT`) instructing the model: *"NEVER recalculate, alter, or invent financial figures"* and appends the exact **Pydantic JSON Schema** (`schema_cls.model_json_schema()`) inside `invoke_structured_llm()`. If JSON parsing fails, `invoke_structured_llm()` triggers **one automated JSON-repair prompt** at `temperature=0.0`.

### 16. RAG (Retrieval-Augmented Generation)
- **Simple Definition:** A pattern where external documents are retrieved at query time and inserted into the LLM prompt so answers stay grounded in up-to-date facts rather than stale training weights.
- **In Our Project (Honest Distinction):** We do **not** use vector-database RAG over PDFs/10-K filings. Instead, we use **Live API Retrieval Grounding**: fetching fresh web pages (`TavilySearchTool`), news (`NewsTool`), and live Yahoo Finance statements (`yfinance`) and injecting them into the prompt before generation.

### 17. Embeddings
- **Simple Definition:** Dense numerical vectors (arrays of floats, e.g., 768 or 1536 dimensions) that capture semantic meaning of text so similar concepts lie close together in vector space.
- **In Our Project:** **Not currently used.** Mentioning that embeddings would be added in future scope to index SEC 10-K/10-Q filings for semantic search shows clear engineering maturity.

### 18. Vector Databases
- **Simple Definition:** Specialized databases (e.g., Pinecone, Qdrant, Chroma, `pgvector`) optimized for storing embeddings and running fast similarity search (cosine similarity / ANN).
- **In Our Project:** **Not currently used.** All persistence currently uses relational tables in PostgreSQL/SQLite (`backend/db/models.py`) with JSON columns for agent outputs and reports.

### 19. Hallucination
- **Simple Definition:** When an LLM confidently outputs false, fabricated, or unverified facts, URLs, or numbers.
- **How Our Project Minimizes Hallucination:**
  1. All financial metrics, DCF intrinsic value, sensitivity tables, and Sharpe ratios are calculated in **Python**, never by the LLM.
  2. Missing data stays `None` (`null`), never replaced with `0`.
  3. URLs and sources are collected in Python (`raw_sources`) and preserved even if LLM formatting skips them.
  4. Strict system rules + `low temperature` (`0.15–0.25`) + Pydantic schema validation (`invoke_structured_llm`).

### 20. Temperature in LLMs
- **Simple Definition:** A hyperparameter (typically `0.0` to `2.0`) controlling randomness/creativity when sampling the next token. Lower temperature (`0.0–0.25`) makes output deterministic and factual; higher temperature (`0.7+`) increases variety.
- **In Our Project (Actual Values from Code):**
  - JSON repair pass (`backend/agents/base.py`): **`0.0`** (strict schema fixing)
  - `FinancialAnalystAgent` & `NewsSentimentAgent`: **`0.15`** (high precision)
  - `ResearchAgent`, `RiskAnalystAgent`, `ValuationAgent`: **`0.20`** (balanced grounding)
  - `ReportGeneratorAgent`: **`0.25`** (smooth executive prose without inventing figures)
  - `/api/llm/chat` diagnostic endpoint default: **`0.7`** (`Settings.LLM_DEFAULT_TEMPERATURE`)
