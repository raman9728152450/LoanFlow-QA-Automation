# LoanFlow

LoanFlow is a fictional loan-management application and API quality-assurance project. It pairs a JWT-protected FastAPI backend and responsive React frontend with isolated API and browser automation. Loan decisions, KYC, and repayments are simulations only; the project does not connect to real lenders, banks, payment systems, OTP services, credit bureaus, or identity verification providers.

## Features

- Customer registration, login, JWT access/refresh, and customer-owned authorization.
- Customer profile retrieval and updates.
- Clearly labelled mock KYC verification.
- Loan eligibility checks using configured business rules, EMI/interest calculations, and application submission.
- Loan status, repayment schedules, and cancellation.
- Responsive LoanFlow web app with landing-page EMI calculator, protected customer pages, and API error handling.
- Swagger/OpenAPI documentation and health endpoint.
- Pytest backend tests, frontend unit tests, Newman API tests, Playwright end-to-end coverage, and GitHub Actions CI.

### Fictional business rules

| Rule | Value |
| --- | ---: |
| Loan amount | INR 10,000–500,000 |
| Minimum monthly income | INR 15,000 |
| Minimum age | 18 years |
| Loan tenure | 6–60 months |
| Annual interest rate | 12% |

Approval is a rules-only demonstration, not a real credit decision or offer.

## Technology

- **Backend:** Python 3.12, FastAPI, SQLAlchemy, SQLite, Pydantic, JWT, Argon2 password hashing.
- **Frontend:** React, TypeScript, Vite, Tailwind CSS, Axios, React Router, Lucide React.
- **Quality:** Pytest, Vitest, Newman, Playwright with TypeScript and Page Object Model, GitHub Actions.

## Architecture

```text
.
├── app/
│   ├── api/routes/       # Authentication, customers, loans, health
│   ├── core/             # Application configuration
│   ├── db/               # SQLAlchemy engine and session
│   ├── models/           # Customer, profile, loans, repayments
│   ├── schemas/          # Pydantic API contracts
│   └── services/         # Authentication and loan calculations
├── frontend/             # React application
├── tests/                # Backend unit/integration tests
├── testing/
│   ├── ci/               # Frontend lint tooling
│   ├── manual/            # Phase 3 manual test cases
│   ├── playwright/        # Isolated UI automation
│   ├── postman/           # Newman API collection and isolated runner
│   └── reports/           # Safe, non-sensitive test summaries
└── .github/workflows/    # Automated CI checks
```

The backend exposes `/api/v1` endpoints. SQLite is the local development database. The automated Newman and Playwright runners create temporary isolated databases and separate test servers; they do not need to write to the main or QA databases.

## Setup

### Requirements

- Python 3.12
- Node.js and npm (Node 22 is used in CI)
- macOS, Linux, or Windows with appropriate shell adjustments

### Backend

From the repository root, create or activate a virtual environment and install dependencies:

```bash
python3.12 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
cp .env.example .env
```

Set `JWT_SECRET_KEY` in `.env` to a long, unique random value. Optionally set a stable `RATE_LIMIT_HMAC_KEY` of at least 32 characters; otherwise the JWT secret is used to pseudonymize client identifiers for persistent rate limits. `CORS_ALLOWED_ORIGINS` should list exact origins, and production origins must use HTTPS. Do not commit `.env` or database files. Start the API:

```bash
.venv/bin/python -m uvicorn app.main:app --reload
```

- API base: `http://127.0.0.1:8000`
- Swagger UI: `http://127.0.0.1:8000/docs`
- Health: `http://127.0.0.1:8000/health`

### Frontend

In another terminal:

```bash
cd frontend
npm ci
npm run dev
```

Open `http://127.0.0.1:5173`. Vite proxies `/api` to the local backend by default. The optional `LOANFLOW_ALLOWED_HOST` is for the Vite development server only; do not put secrets in frontend environment variables.

## API overview

| Method | Path | Purpose |
| --- | --- | --- |
| `GET` | `/health` | Health check |
| `POST` | `/api/v1/auth/register` | Register a fictional customer |
| `POST` | `/api/v1/auth/login` | Authenticate and obtain tokens |
| `POST` | `/api/v1/auth/refresh` | Refresh tokens |
| `POST` | `/api/v1/auth/logout` | Revoke the supplied refresh-token session |
| `GET` | `/api/v1/auth/me` | Current authenticated customer |
| `GET`, `PATCH` | `/api/v1/customers/me` | Read or update own profile |
| `POST` | `/api/v1/customers/me/kyc/verify` | Simulated KYC |
| `POST` | `/api/v1/loans/eligibility` | Check eligibility and EMI |
| `POST` | `/api/v1/loans` | Submit a loan application |
| `GET` | `/api/v1/loans` | List own loans |
| `GET` | `/api/v1/loans/{loan_id}` | Get an owned loan |
| `GET` | `/api/v1/loans/{loan_id}/repayments` | Get an owned loan's schedule |
| `POST` | `/api/v1/loans/{loan_id}/cancel` | Cancel an owned loan |

See Swagger at `/docs` for request and response schemas.

## Tests and verification

Run backend tests:

```bash
.venv/bin/python -m pytest -q
```

Run frontend tests, lint, type-check, and production build:

```bash
npm test --prefix frontend
npm run lint --prefix frontend
./testing/ci/node_modules/.bin/eslint frontend/src --config testing/ci/eslint.config.mjs
npx --prefix frontend tsc --noEmit -p frontend/tsconfig.app.json
npm run build --prefix frontend
```

Run isolated Newman and Playwright suites:

```bash
LOANFLOW_TEST_DB_MODE=fresh bash testing/postman/run_isolated.sh
LOANFLOW_TEST_DB_MODE=fresh bash testing/playwright/run_isolated.sh
```

The runners use temporary databases and ports. Newman output is written to `testing/reports/`; Playwright reports, screenshots, and traces are generated under `testing/playwright/` and are excluded from Git.

### Recorded results

Phase 6 regression checks used temporary SQLite databases; the main and QA databases were not used for writes.

- Backend: **30 passed**; coverage includes SQLite/PostgreSQL compatibility, rate-limit persistence, refresh rotation/reuse revocation, secure logout, expiry, migration preservation, CORS, and authorization.
- Frontend unit tests: **7 passed**; Oxlint, ESLint, TypeScript check, and production build passed.
- Playwright: **7 passed**; the complete customer journey verifies that logout revokes the previous access token.
- Newman: **53 requests**, **105 assertions passed**, 0 failed; **15** database consistency checks passed.
- Manual API execution: **49 cases remain pending**. Earlier per-case manual evidence was overwritten and could not be recovered; no manual passes are claimed.

Some local FastAPI/Starlette/OpenTelemetry dependencies emitted deprecation warnings during pytest. No test failures were reported in the results above.

## Known limitation

`SECURITY-REVIEW.md` documents the remaining high-severity Newman dependency advisory affecting a transitive `@faker-js/faker` dependency. The tested patched override was incompatible with the current Postman dependency chain, so the current dependency versions are retained and the advisory remains documented; Newman is used only for testing, not by the application runtime. Run Newman only against the trusted, checked-in LoanFlow collection using the isolated runner and a temporary SQLite database. Do not execute arbitrary or untrusted collections, or target the main, QA, or production database.

## CI

GitHub Actions runs backend tests, frontend tests/lint/type-check/build, Newman API and database checks, and Playwright E2E tests. Test databases are isolated. Newman reports and Playwright reports/failure evidence are uploaded as workflow artifacts. See [CI.md](CI.md) for workflow behavior and monitoring instructions.

## Deployment scope

The cloud deployment target is only the Main website: Vercel for the React frontend, Render for FastAPI, and the existing prepared Neon PostgreSQL database.

The Dummy/QA website remains local and continues to use React, FastAPI, and the existing local SQLite database. It has no separate cloud frontend, cloud backend, or cloud database.

## Security and project scope

- Authentication uses password verification, persistent request limits, short-lived JWT access tokens, rotating refresh tokens, session revocation, and replay detection. KYC remains a local simulation; no external identity provider is called.
- Login and registration attempts are counted persistently using per-client keyed hashes and rolling-window limits. Set a stable `RATE_LIMIT_HMAC_KEY` (at least 32 characters) to keep client pseudonyms stable independently of JWT key rotation; if omitted, the configured JWT secret is used. A single SQLite or PostgreSQL database provides shared limits within that database, but this is not a distributed limiter across independent hosts.
- JWTs use a configured signing secret, fixed algorithm, issuer, audience, required expiry/type claims, and bounded lifetimes. Refresh tokens rotate on use, are stored only as hashes, and support server-side logout and replay detection; reusing a rotated refresh token revokes its entire session family, including its access tokens. Customers with pre-rotation refresh tokens must sign in again after deployment; legacy access tokens remain usable only until their short expiry.
- Production startup requires an explicit long JWT secret, exact HTTPS CORS origins, and adds HSTS. Development HTTP CORS is restricted to localhost.
- The Vite development server adds basic anti-sniffing, framing, referrer, and permissions headers. No production frontend hosting/deployment is configured; set an equivalent security-header policy at the eventual static host or reverse proxy.
- Use fictional test data only.
- Never commit `.env` files, databases, tokens, credentials, or generated sensitive evidence.
- Mock KYC and automatic approval do not constitute real identity verification or lending.
- This repository does not implement production deployment or real payments.
- Phase 3's manual test cases are pending; automated results are reported separately.
- No production deployment or real financial service integration is included.

## Additional documentation

- [Phase 1 backend summary](PHASE_1_SUMMARY.md)
- [Phase 2 frontend summary](PHASE_2_SUMMARY.md)
- [Postman/Newman instructions](testing/postman/README.md)
- [Playwright instructions](testing/playwright/README.md)
- [Manual test-case status](testing/manual/README.md)
- [Dependency security review](SECURITY-REVIEW.md)
- [Render and Neon deployment preparation](DEPLOYMENT.md)
