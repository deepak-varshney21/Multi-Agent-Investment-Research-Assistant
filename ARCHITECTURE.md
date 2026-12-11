# System Architecture — The Research Desk

## High-Level Overview

```text
+-----------------------+        HTTPS / SSE         +------------------------------+
|  React 19 + Vite UI   | <------------------------> |  FastAPI Production API      |
|  (Nginx / CloudFront) |    JWT Bearer Auth         |  (Uvicorn / ECS Fargate)     |
+-----------------------+                            +--------------+---------------+
                                                                    |
                        +-------------------------------------------+-----------------------------+
                        |                                           |                             |
                        v                                           v                             v
         +--------------+--------------+           +----------------+----------------+   +--------+--------+
         |  SQLAlchemy Async + Alembic |           |   LangGraph Orchestrator        |   |  Centralized    |
         |  (PostgreSQL / RDS)         |           |   (7 Specialized AI Agents)     |   |  LLMManager     |
         +-----------------------------+           +----------------+----------------+   +--------+--------+
                                                                    |                             |
                                                   +----------------+----------------+            |
                                                   | Deterministic Python Tools      |            v
                                                   | - yfinance (Financials/Quotes)  |   1. Google Gemini
                                                   | - Pandas/NumPy (Ratios/DCF/Port)|   2. OpenRouter
                                                   | - Tavily & NewsAPI (Web/News)   |   3. Groq
                                                   +---------------------------------+
```

## LangGraph Multi-Agent Execution Flow

1. **Research Agent** executes first (`yfinance` profile + Tavily search).
2. **Financial Analyst Agent** (Python/Pandas calculations + LLM interpretation) and **News & Sentiment Agent** (NewsAPI + Tavily + LLM classification) execute **in parallel**.
3. **Risk Analyst Agent** synchronizes on Research, Financial, and News findings to produce an evidence-grounded risk matrix.
4. **Valuation Agent** runs Python/NumPy DCF, sensitivity matrix, and multiples alongside scenario commentary.
5. **Portfolio Analyst Agent** runs **conditionally** only if `portfolio_holdings` are provided; otherwise marked `Skipped`.
6. **Report Generator Agent** synthesizes all findings into a unified, source-attributed institutional report (marking `partial_report=true` if any upstream agent encountered an error).

## Centralized LLM Infrastructure

Every AI agent calls `backend/llm/llm_manager.py` exclusively:
- **Primary:** Google Gemini (`langchain-google-genai`)
- **First Fallback:** OpenRouter (`langchain-openai` OpenRouter endpoint)
- **Second Fallback:** Groq (`langchain-groq`)
- **Fallback Rules:** Limited Tenacity retries + automatic failover on rate limits (`429`), timeouts, and `5xx` outages; immediate error reporting on authentication/invalid-request configuration errors.
