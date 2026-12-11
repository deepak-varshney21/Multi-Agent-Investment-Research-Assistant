# THE RESEARCH DESK — Multi-Agent Investment Research Assistant

An institutional-grade, AI-powered investment research platform where seven specialized AI agents collaborate through **LangGraph** to analyze companies, financial statements, market news, investment risks, equity valuations, and user portfolios — backed by **FastAPI**, **PostgreSQL**, **JWT Authentication**, and a **React + Tailwind** dark terminal UI.

---

## Key Capabilities

- **Multi-Agent Intelligence (LangGraph DAG):**
  1. **Research Agent** — Company overview, business model, segments, competitors, and Tavily/Yahoo Finance sources.
  2. **Financial Analyst Agent** — Deterministic Python/Pandas financial ratios (Revenue Growth, Net Margin, ROE, ROA, Debt-to-Equity, EPS, FCF).
  3. **News & Sentiment Agent** — Deduplicated NewsAPI + Tavily recent news aggregation and LLM sentiment classification.
  4. **Risk Analyst Agent** — Evidence-grounded 8-pillar risk assessment (`confirmed` vs. `potential`, `Low` to `Critical`).
  5. **Valuation Agent** — Deterministic Python/NumPy P/E, P/B, EV/EBITDA, 5-year unlevered DCF, WACC × terminal growth sensitivity matrix, and peer comps.
  6. **Portfolio Analyst Agent** — Conditional analytics (weights, sector concentration, volatility, Sharpe ratio, correlations) executed only when portfolio holdings are provided.
  7. **Report Generator Agent** — Synthesizes all outputs into a source-attributed dossier with conflict detection and partial-report recovery.
- **Centralized LLM Fallback Infrastructure:** `Google Gemini → OpenRouter → Groq → Graceful Error` managed exclusively in `backend/llm/llm_manager.py`.
- **PostgreSQL Persistence & Alembic Migrations:** Permanent storage for Users, Research runs, Agent executions, Research Reports, Watchlists, and Revoked Tokens.
- **Security & Auth:** Argon2id password hashing, JWT access + rotating refresh tokens, user-scoped data isolation, sliding-window rate limiting, and structured secret-redacted logging.
- **Docker & AWS Ready:** Production Dockerfiles, `docker-compose.yml`, and modular Terraform AWS deployment definitions (`infra/terraform/`).

---

## Local Development Setup

### Prerequisites
- Python `3.11+`
- Node.js `18+`
- PostgreSQL `16+` (optional locally; SQLite async driver works out of the box for local dev, or use Docker Compose for full PostgreSQL)

### 1. Environment Configuration
```bash
cp .env.example .env
# Populate GEMINI_API_KEY, OPENROUTER_API_KEY, GROQ_API_KEY, NEWS_API_KEY, TAVILY_API_KEY, and JWT_SECRET_KEY
```

### 2. Backend Setup
```powershell
python -m venv backend/.venv
.\backend\.venv\Scripts\Activate.ps1
pip install -r backend/requirements.txt

# Apply database migrations
alembic upgrade head

# Start FastAPI server
uvicorn backend.main:app --host 0.0.0.0 --port 8000 --reload
```

### 3. Frontend Setup
```bash
npm install
npm run dev
```

Visit `http://localhost:5173`, register an analyst account, and start generating multi-agent investment reports.

---

## Documentation Index

- [ARCHITECTURE.md](ARCHITECTURE.md) — System, LangGraph, and LLM fallback architecture
- [DATABASE_SCHEMA.md](DATABASE_SCHEMA.md) — PostgreSQL tables, relationships, indexes, and Alembic migrations
- [API_DOCUMENTATION.md](API_DOCUMENTATION.md) — Full FastAPI endpoint specification
- [DOCKER_SETUP.md](DOCKER_SETUP.md) — Docker Compose build & runtime guide
- [AWS_DEPLOYMENT.md](AWS_DEPLOYMENT.md) — AWS ECS Fargate, RDS, S3/CloudFront & Terraform guide
- [SECURITY.md](SECURITY.md) — Auth, secret management, rate limiting, and security posture
- [TESTING.md](TESTING.md) — Backend, frontend, and end-to-end integration test guide
