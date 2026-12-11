# Security Architecture & Hardening — The Research Desk

## Controls Implemented

1. **Password Security:** Passwords are hashed using **Argon2id** (`argon2-cffi`). Plaintext passwords are never stored, logged, or returned.
2. **JWT Authentication & Token Rotation:**
   - Short-lived access tokens (`ACCESS_TOKEN_EXPIRE_MINUTES=30`) and rotating refresh tokens (`REFRESH_TOKEN_EXPIRE_DAYS=7`) signed via `JWT_SECRET_KEY` (`SecretStr`).
   - Logout and refresh rotation record JTIs in `revoked_tokens`, preventing token replay.
3. **User Data Isolation:** All private endpoints (`/api/research/*`, `/api/watchlist/*`, `/api/agents/*`, `/api/analytics/*`) filter strictly by `current_user.id`. Cross-user access attempts return `404`.
4. **SQL Injection Prevention:** All database operations use parameterized SQLAlchemy ORM queries; raw unescaped string SQL interpolation is never used.
5. **Input Validation & Payload Limits:** Strict Pydantic v2 field validation (`EmailStr`, regex ticker validation, numeric bounds) and `MAX_REQUEST_BODY_BYTES` enforcement (`413` on oversized requests).
6. **Rate Limiting & Security Headers:** Sliding-window per-IP rate limiting (`429` with `Retry-After`) and response headers (`X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, `Referrer-Policy`, `X-Request-ID`).
7. **Secret Protection:**
   - Zero secret API keys or JWT secrets in frontend code, `VITE_*` variables, or Docker images.
   - `SecretMaskingFilter` strips configured secret values and common provider key patterns (`AIza...`, `sk-or-v1-...`, `gsk_...`, `tvly-...`, `Bearer ...`) from structured JSON logs.
8. **CORS & Network Isolation:** Explicit `CORS_ORIGINS` allowlist; PostgreSQL and RDS ports are never publicly exposed in `docker-compose.yml` or `infra/terraform/rds.tf`.

## Production Deployment Checklist

- Set `ENVIRONMENT=production` and a strong random 48+ byte `JWT_SECRET_KEY` in AWS Secrets Manager.
- Restrict `CORS_ORIGINS` to your production HTTPS CloudFront/custom domain.
- Terminate TLS 1.2/1.3 at ALB and CloudFront using ACM certificates.
- Regularly run `pip audit` / `npm audit` and ECR image scanning before releasing.
