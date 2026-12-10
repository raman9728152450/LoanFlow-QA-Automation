# Phase 1: Loan Management API

## Scope delivered

This is a fictional, API-only loan management backend. It includes customer registration and login, JWT access/refresh tokens, Argon2 password hashing, customer-owned profiles and loans, mock KYC, loan eligibility, EMI/interest calculations, simulated loan approval, repayment schedules, cancellation, and health/OpenAPI endpoints.

The Phase 1 approval is a local rules-only simulation after mock KYC. It is not a lending decision and makes no external banking, OTP, payment, credit-bureau, or KYC calls. All configured business limits are validated: INR 10,000–500,000, monthly income at least INR 15,000, age at least 18, tenure 6–60 months, and 12% annual interest.

## Structure

- `app/api/routes/`: HTTP endpoints
- `app/core/`: configuration
- `app/db/`: SQLAlchemy base, engine, and request sessions
- `app/models/`: customer, profile, loan, and repayment records
- `app/schemas/`: Pydantic request/response validation
- `app/services/`: security and loan calculations
- `tests/`: backend unit/integration coverage

## Start locally

```bash
cp .env.example .env
# Set JWT_SECRET_KEY to a long random secret in .env.
.venv/bin/python -m uvicorn app.main:app --reload
```

The local SQLite database is `loan_management.db`. API docs are served at `http://127.0.0.1:8000/docs`; health check is `http://127.0.0.1:8000/health`.

Run tests with:

```bash
.venv/bin/python -m pytest -q
```

## Verification

- `.venv/bin/python -m pytest -q`: **10 passed**.
- `.venv/bin/python -m compileall -q app tests`: passed.
- Live Uvicorn smoke check: `GET /health` returned `{"status":"ok"}` and `/openapi.json` returned the API schema with 12 paths.
- Pytest emitted two deprecation warnings from the installed FastAPI/Starlette/OpenTelemetry dependency versions; there were no test failures.

No outstanding Phase 1 implementation blockers. The simulated approval and mock KYC are intentionally not production lending/KYC integrations.

## API endpoints

- `GET /health`
- `POST /api/v1/auth/register`
- `POST /api/v1/auth/login`
- `POST /api/v1/auth/refresh`
- `GET /api/v1/auth/me`
- `GET /api/v1/customers/me`
- `PATCH /api/v1/customers/me`
- `POST /api/v1/customers/me/kyc/verify`
- `POST /api/v1/loans/eligibility`
- `POST /api/v1/loans`
- `GET /api/v1/loans`
- `GET /api/v1/loans/{loan_id}`
- `GET /api/v1/loans/{loan_id}/repayments`
- `POST /api/v1/loans/{loan_id}/cancel`

## Configuration and security notes

Copy `.env.example` to `.env` for local configuration and replace its placeholder with a long random `JWT_SECRET_KEY`. `.env`, databases, and `.venv` are excluded from version control. If no key is configured, the process generates an ephemeral local-development key, so tokens will not survive a restart. Phase 1 does not implement refresh-token revocation, migrations, production deployment hardening, or frontend functionality.
