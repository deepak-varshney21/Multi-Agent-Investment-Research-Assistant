# 05. Actual Technology Stack (Verified Against Dependencies)

Every item below was verified directly in [package.json](file:///c:/Users/ACER/Documents/Projects/Multi-Agent%20Investment%20Research%20Assistant/package.json), [backend/requirements.txt](file:///c:/Users/ACER/Documents/Projects/Multi-Agent%20Investment%20Research%20Assistant/backend/requirements.txt), [docker-compose.yml](file:///c:/Users/ACER/Documents/Projects/Multi-Agent%20Investment%20Research%20Assistant/docker-compose.yml), and `infra/terraform/`.

---

## A. Backend Core, Web, Database & Security (`backend/requirements.txt`)

| Technology | What It Is | Why We Used It | Where Used in Project | Alternative |
| :--- | :--- | :--- | :--- | :--- |
| **Python 3.12** | High-level programming language | Dominant ecosystem for AI, LangGraph, Pandas, and finance APIs | Entire `backend/` | Node.js (Express/NestJS), Go |
| **FastAPI** | Async Python web framework with automatic OpenAPI/Swagger | Native `async/await` (critical for concurrent I/O & SSE), auto-validation via Pydantic, built-in Swagger `/docs` | `backend/main.py`, `backend/api/routes/*` | Flask, Django REST Framework |
| **Uvicorn** (`uvicorn[standard]`) | High-performance ASGI server | Required to serve async FastAPI apps and SSE streams | Local dev & `backend/Dockerfile` | Hypercorn, Daphne |
| **Pydantic** & **pydantic-settings** & **email-validator** | Data validation and typed `BaseSettings` library | Enforces strict API/agent JSON schemas, validates emails, keeps API keys safe in `SecretStr` | `backend/core/config.py`, `backend/schemas/*`, `backend/api/schemas/*` | Marshmallow, Cerberus |
| **python-dotenv** | `.env` file loader | Loads local environment variables cleanly without committing secrets | `backend/core/config.py` / Alembic | OS env exports only |
| **SQLAlchemy 2 (`sqlalchemy[asyncio]`)** | Async Python ORM & SQL toolkit | Relational models + connection pooling (`pool_size=10`) + dialect portability | `backend/db/models.py`, `backend/db/session.py` | Tortoise ORM, Prisma |
| **Alembic** | Database schema migration tool for SQLAlchemy | Version-controlled schema evolution (`0001_initial_schema.py`) | `alembic.ini`, `backend/db/migrations/` | Flyway, Liquibase |
| **psycopg2-binary** & **asyncpg** & **aiosqlite** | PostgreSQL sync/async & SQLite async DB drivers | `asyncpg` for async FastAPI PostgreSQL, `psycopg2` for sync Alembic migrations, `aiosqlite` for zero-setup tests/dev | `backend/db/session.py`, `backend/core/config.py` | `psycopg` (v3) |
| **PyJWT** | JSON Web Token encoder/decoder | Stateless `HS256` access & refresh tokens with `jti` claims for logout revocation | `backend/core/security.py`, `backend/api/deps.py` | `python-jose`, Authlib |
| **argon2-cffi** | Argon2id memory-hard password hashing library | Winner of Password Hashing Competition; resists GPU brute-force attacks | `backend/core/security.py` | `bcrypt`, `passlib` |

---

## B. AI, Agents, LLM Providers & External APIs

| Technology | What It Is | Why We Used It | Where Used in Project | Alternative |
| :--- | :--- | :--- | :--- | :--- |
| **LangChain** (`langchain`, `langchain-core`) | Unified LLM client abstraction | Same `ainvoke()` and `AIMessage` token metadata format across multiple vendors | `backend/llm/providers/*` | Raw REST calls, LlamaIndex |
| **LangGraph** | Graph-based multi-agent state orchestrator | Built-in parallel fan-out (`[financial, news]`), synchronization barriers, reducers, and conditional edges | `backend/graph/workflow.py`, `state.py`, `nodes.py`, `routing.py` | CrewAI, AutoGen |
| **Google Gemini** (`langchain-google-genai`) | Primary LLM (`gemini-2.5-flash`) | Fast reasoning, large context window, structured JSON instruction following | `backend/llm/providers/gemini_provider.py` | OpenAI GPT-4o, Anthropic Claude |
| **OpenRouter** (`langchain-openai`) | Unified OpenAI-compatible multi-model gateway | First fallback (`meta-llama/llama-3.3-70b-instruct`) via `ChatOpenAI` with custom `base_url` | `backend/llm/providers/openrouter_provider.py` | Together AI, Azure OpenAI |
| **Groq** (`langchain-groq`) | Ultra-low-latency LPU inference provider | Second fallback (`llama-3.3-70b-versatile`) for fast failover if Gemini & OpenRouter throttle | `backend/llm/providers/groq_provider.py` | Fireworks AI, Cerebras |
| **HTTPX** | Modern async HTTP client | Non-blocking API calls to Tavily, NewsAPI, and LLM healthcheck endpoints without blocking FastAPI's event loop | `search_tool.py`, `news_tool.py`, `backend/llm/providers/*` | `aiohttp`, `requests` (sync only) |
| **Tenacity** | Python retry library | Exponential-backoff retries (`LLM_MAX_RETRIES=2`) strictly for transient LLM errors | `backend/llm/llm_manager.py` | Manual retry loops, `backoff` |
| **yfinance** | Unofficial Yahoo Finance market data Python wrapper | Free company profiles, income/balance/cashflow statements, live quotes, peer multiples, 1Y price history | `company_info_tool.py`, `financial_data_tool.py`, `valuation_tool.py`, `portfolio_tool.py`, `watchlist.py` | Alpha Vantage, Polygon.io, FMP |
| **Tavily Search API** *(via HTTPX)* | AI-optimized web search API | Retrieves web & official corporate website results for `ResearchAgent` and supplemental news for `NewsTool` | `backend/tools/search_tool.py` | Serper, Brave Search API |
| **NewsAPI** *(via HTTPX)* | Financial/global news aggregation REST API | Pulls recent English-language articles (`publishedAt` sorted) for `NewsSentimentAgent` | `backend/tools/news_tool.py` | Finnhub News, Marketaux |

---

## C. Financial Quantitative Computing & Testing

| Technology | What It Is | Why We Used It | Where Used in Project | Alternative |
| :--- | :--- | :--- | :--- | :--- |
| **Pandas** | DataFrame data analysis library | Cleans `yfinance` financial statement DataFrames and aligns multi-stock historical price returns/correlations | `financial_data_tool.py`, `portfolio_tool.py` | Polars |
| **NumPy** | Numerical array/matrix library | Vectorized portfolio covariance/volatility/Sharpe math and `np.clip` bounds in CAPM WACC/DCF growth | `valuation_tool.py`, `portfolio_tool.py` | Pure Python `math` |
| **SciPy** | Scientific/statistical library | Installed in `backend/requirements.txt` for Phase 3 quantitative support | Listed in `backend/requirements.txt` *(not imported directly in current modules)* | `statsmodels` |
| **Pytest & pytest-asyncio** | Python unit & async integration test runner | Tests LLM fallback, LangGraph workflow, financial math, API auth, DB isolation (with mocked external APIs) | `backend/tests/*.py` | `unittest` |

*(Note: Prompt 3 mentioned `PyPortfolioOpt if needed`, and we intentionally implemented custom NumPy/Pandas portfolio math without adding `PyPortfolioOpt` to `requirements.txt`.)*

---

## D. Frontend Stack (`package.json`)

| Technology | What It Is | Why We Used It | Where Used in Project | Alternative |
| :--- | :--- | :--- | :--- | :--- |
| **React 19** (`react`, `react-dom`) | Component-based UI library | Modular reusable dashboard cards, live SSE state updates, forms | `src/App.jsx`, `src/pages/*`, `src/components/*` | Vue.js, Svelte, Next.js |
| **Vite 7** (`vite`, `@vitejs/plugin-react`) | Fast frontend bundler & dev server | Instant HMR and optimized split production bundles (`dist/`) | `vite.config.js`, `package.json` | Webpack, Parcel |
| **React Router DOM 7** | Client-side SPA routing | Protected/public route transitions without full-page reloads | `src/App.jsx`, `ProtectedRoute.jsx` | TanStack Router |
| **Tailwind CSS 3 + PostCSS + Autoprefixer** | Utility-first CSS framework | Rapid dark-first Bloomberg-inspired UI styling | `tailwind.config.js`, `src/index.css` | Bootstrap, Material UI |
| **Radix UI (`@radix-ui/react-*`) + `clsx` + `tailwind-merge` + `class-variance-authority`** | Accessible headless UI primitives (shadcn/ui style) | Accessible dialogs, tooltips, switches, progress bars without bloated themes | `src/components/ui/*`, `src/utils/cn.js` | Chakra UI, Ant Design |
| **Recharts** | Composable React SVG charting library | Revenue/Net Income, Portfolio Allocation, Sector Concentration, and LLM Provider charts | `FinancialAnalysis.jsx`, `PortfolioAnalysis.jsx`, `LLMStatus.jsx`, `ResearchReport.jsx` | Chart.js, ApexCharts |
| **Framer Motion** | React animation library | Subtle UI transitions and layout motion | Bundled (`motion-vendor` chunk in `vite.config.js`) | CSS transitions |
| **Lucide React** | Crisp SVG icon library | Clean financial/system icons in Sidebar, StatCards, StatusBadges | All pages & components | Heroicons, FontAwesome |
| **Vitest + React Testing Library + JSDOM + `@testing-library/jest-dom`** | Fast Vite-native frontend test runner | Tests login/register UI, protected route redirects, dashboard integration | `src/__tests__/app.test.jsx`, `src/test/setup.js` | Jest |

---

## E. DevOps & Deployment Tooling (Prepared in Repo)
- **Docker & Docker Compose** (`docker-compose.yml`, `backend/Dockerfile`, `frontend/Dockerfile`, `frontend/nginx.conf`) — multi-container local/prod stack (`postgres`, `backend`, `frontend` Nginx).
- **Vercel** (`vercel.json`) — static Vite SPA deployment config with client-side fallback rewrites.
- **Terraform & ECS Task Definition** (`infra/terraform/*.tf`, `infra/ecs/backend-task-definition.json`) — prepared AWS Infrastructure-as-Code (S3/CloudFront + ECS Fargate + RDS PostgreSQL + Secrets Manager).
