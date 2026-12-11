# Database Schema & Migrations — The Research Desk

The production database is **PostgreSQL 16** managed through **SQLAlchemy 2.0 (async)** and **Alembic** (`backend/db/models.py`, `backend/db/migrations/`).

## Entity Relationship Diagram

```text
users (1) ───────────< (N) research (1) ───────────< (N) agent_executions
  │                           │
  │                           └────────────────────── (1) research_reports
  │
  └──────────────────< (N) watchlist

revoked_tokens (standalone JWT revocation store)
```

## Tables

### 1. `users`
- `id` (`VARCHAR(36)`, PK, UUID)
- `name` (`VARCHAR(120)`, NOT NULL)
- `email` (`VARCHAR(255)`, UNIQUE, INDEXED, NOT NULL)
- `hashed_password` (`VARCHAR(255)`, Argon2id hash, NOT NULL)
- `preferences_json` (`JSON`, nullable)
- `is_active` (`BOOLEAN`, default `true`)
- `created_at`, `updated_at` (`TIMESTAMPTZ`)

### 2. `research`
- `id` (`VARCHAR(64)`, PK, e.g. `run-YYYYMMDDHHMMSS-xxxxxx`)
- `user_id` (`VARCHAR(36)`, FK -> `users.id` ON DELETE CASCADE, INDEXED)
- `company_name`, `ticker_symbol` (INDEXED), `exchange`, `research_type`
- `research_status` (`queued` | `running` | `completed` | `completed_with_warnings` | `failed`, INDEXED)
- `progress_pct` (`INTEGER`, 0–100)
- `portfolio_holdings_json`, `agent_outputs_json`, `logs_json`, `error_summary` (`JSON`)
- `created_at`, `completed_at`, `execution_time` (`FLOAT`)
- Composite indexes: `ix_research_user_created`, `ix_research_user_ticker`

### 3. `agent_executions`
- `id` (`VARCHAR(36)`, PK)
- `research_id` (`VARCHAR(64)`, FK -> `research.id` ON DELETE CASCADE, INDEXED)
- `step_order`, `agent_id`, `agent_name`, `role`, `status`, `execution_time`
- `llm_provider`, `model`, `fallback_used`, `tokens_used`
- `last_activity`, `started_at`, `completed_at`, `error_message`
- Composite index: `ix_agent_exec_research_agent`

### 4. `research_reports`
- `id` (`VARCHAR(36)`, PK)
- `research_id` (`VARCHAR(64)`, UNIQUE FK -> `research.id` ON DELETE CASCADE)
- `report_content` (`JSON`), `executive_summary`, `valuation_summary`, `risk_summary`, `partial_report`, `created_at`

### 5. `watchlist`
- `id` (`VARCHAR(36)`, PK)
- `user_id` (`VARCHAR(36)`, FK -> `users.id` ON DELETE CASCADE, INDEXED)
- `company_name`, `ticker_symbol`, `exchange`, `sector`, `added_at`
- Unique constraint: `uq_watchlist_user_ticker (user_id, ticker_symbol)`

### 6. `revoked_tokens`
- `jti` (`VARCHAR(64)`, PK), `token_type`, `revoked_at`, `expires_at` (INDEXED)

## Alembic Commands

```bash
# Apply migrations to configured DATABASE_URL
alembic upgrade head

# Create a new migration after model edits
alembic revision --autogenerate -m "describe_change"

# Roll back one revision
alembic downgrade -1
```
