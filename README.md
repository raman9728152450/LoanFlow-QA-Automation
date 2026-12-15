# LoanFlow QA Automation

An educational loan-management application and API quality-assurance project. LoanFlow combines a responsive React frontend, a FastAPI backend, and automated API and browser testing. Loan approval, KYC, and repayment schedules are simulations; this is **not a real financial service**.

![Python 3.12](https://img.shields.io/badge/Python-3.12-3776AB?logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/API-FastAPI-009688?logo=fastapi&logoColor=white)
![React](https://img.shields.io/badge/Frontend-React-20232A?logo=react&logoColor=61DAFB)
![TypeScript](https://img.shields.io/badge/Language-TypeScript-3178C6?logo=typescript&logoColor=white)
![Playwright](https://img.shields.io/badge/E2E-Playwright-2EAD33?logo=playwright&logoColor=white)
[![LoanFlow CI](https://github.com/raman9728152450/LoanFlow-QA-Automation/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/raman9728152450/LoanFlow-QA-Automation/actions/workflows/ci.yml)

**Live application:** [LoanFlow on Vercel](https://loan-flow-qa-automation.vercel.app/)

**Backend API:** [Render API](https://loanflow-main-api.onrender.com) · [Swagger / OpenAPI](https://loanflow-main-api.onrender.com/docs) · [Health check](https://loanflow-main-api.onrender.com/health)

> **Important:** All customers and loan data are fictional. Loan decisions are rules-only demonstrations. The project does not connect to banks, lenders, payment systems, OTP providers, credit bureaus, or external identity-verification services.

## Project overview

LoanFlow is built to demonstrate full-stack development and practical quality engineering in one portfolio project:

- Implement a modular API and customer-facing application.
- Define and exercise API contracts using OpenAPI and Postman.
- Automate backend, frontend, API, and end-to-end checks.
- Run CI against isolated test databases.
- Prepare a cloud Main environment while keeping the Dummy/QA environment local.

## Application Preview

The dashboard gives customers a clear overview of their loan activity, KYC status, and next steps in a responsive, easy-to-navigate workspace.

![LoanFlow application dashboard](docs/screenshots/dashboard.png)

### Demonstration loan rules

| Rule | Configured value |
|---|---:|
| Loan amount | INR 10,000–500,000 |
| Minimum monthly income | INR 15,000 |
| Minimum age | 18 years |
| Loan tenure | 6–60 months |
| Annual interest rate | 12% |

These are sample business rules, not a credit decision or financial offer.

## Features

Verified in the application source:

- Customer registration, login, JWT access/refresh tokens, refresh rotation, replay detection, and secure logout.
- Customer-scoped profile read/update and loan authorization.
- Simulated KYC that checks the demo age rule without collecting documents or calling an external provider.
- Eligibility evaluation with rejection reasons and EMI/interest calculations.
- Rules-only loan application approval, repayment schedule generation, status viewing, and cancellation.
- Responsive landing page with an EMI calculator, protected dashboard, profile, KYC, eligibility, application, and loan-detail pages.
- Swagger API documentation and a health endpoint.
- Persistent rate limiting, password hashing, request validation, CORS validation, and security headers.

## System architecture

```mermaid
flowchart LR
    subgraph Main["Main — cloud deployment"]
        Visitor[Customer browser]
        Vercel["Vercel<br/>React + TypeScript + Vite"]
        Render["Render<br/>FastAPI + SQLAlchemy"]
        Neon[("Neon<br/>PostgreSQL")]
        Visitor --> Vercel
        Vercel -->|"HTTPS API requests"| Render
        Render --> Neon
    end

    subgraph QA["Dummy / QA — local environment"]
        QABrowser[Local browser]
        LocalUI["Local React + Vite"]
        LocalAPI["Local FastAPI"]
        SQLite[("Local SQLite")]
        QABrowser --> LocalUI
        LocalUI -->|"Vite development proxy"| LocalAPI
        LocalAPI --> SQLite
    end

    subgraph Automation["Automated checks"]
        Actions["GitHub Actions<br/>backend · frontend · Newman · Playwright"]
        TempDB[("Temporary isolated SQLite databases")]
        Actions --> TempDB
    end
```

### Main and Dummy/QA environments

| Environment | Frontend | Backend | Database |
|---|---|---|---|
| **Main** | [Vercel deployment](https://loan-flow-qa-automation.vercel.app/) | [Render deployment](https://loanflow-main-api.onrender.com) | Neon PostgreSQL |
| **Dummy / QA** | Local React/Vite development server | Local FastAPI server | Existing local SQLite database |
| **CI tests** | Temporary test server where needed | Isolated test API | Temporary SQLite database per runner |

The local Vite proxy is for development only. The deployed frontend uses the public API base URL at build time. Main and QA data/configuration are separate; local database files are not uploaded to Neon.

## Technology stack

| Area | Technologies |
|---|---|
| Frontend | React, TypeScript, Vite, Tailwind CSS, Axios, React Router, Lucide React |
| Backend | Python 3.12, FastAPI, Pydantic, SQLAlchemy |
| Persistence | SQLite for local QA and tests; Neon PostgreSQL for cloud Main |
| Authentication | JWT access/refresh tokens, Argon2 password hashing, refresh-session tracking |
| API testing | Postman collection, Newman CLI, database consistency checks |
| Automated testing | Pytest, Vitest, Playwright with TypeScript and Page Object Model |
| CI | GitHub Actions |
| Hosting | Vercel frontend, Render backend, Neon PostgreSQL |

## API overview

All application endpoints use the `/api/v1` prefix except `/health`.

| Method | Route | Purpose |
|---|---|---|
| `GET` | `/health` | Health check |
| `POST` | `/api/v1/auth/register` | Register a customer |
| `POST` | `/api/v1/auth/login` | Sign in |
| `POST` | `/api/v1/auth/refresh` | Rotate tokens |
| `POST` | `/api/v1/auth/logout` | Revoke refresh-token session |
| `GET` | `/api/v1/auth/me` | Current customer |
| `GET`, `PATCH` | `/api/v1/customers/me` | Read/update own profile |
| `POST` | `/api/v1/customers/me/kyc/verify` | Simulated KYC |
| `POST` | `/api/v1/loans/eligibility` | Check eligibility and EMI |
| `POST`, `GET` | `/api/v1/loans` | Apply for or list own loans |
| `GET` | `/api/v1/loans/{loan_id}` | Get an owned loan |
| `GET` | `/api/v1/loans/{loan_id}/repayments` | Get repayment schedule |
| `POST` | `/api/v1/loans/{loan_id}/cancel` | Cancel an owned loan |

For schemas and interactive requests, use the [deployed Swagger UI](https://loanflow-main-api.onrender.com/docs).

## QA and automation strategy

- **Pytest:** backend unit/integration behavior, authentication/security controls, and database compatibility.
- **Vitest:** frontend API-client contract tests.
- **Newman:** checked-in Postman collection, API assertions, and database consistency checks against an isolated backend/database.
- **Playwright:** UI flows through Page Objects against separately started test servers and a temporary database.
- **Manual testing:** recorded separately from automated API/browser results.

### Reported verified results

| Check | Result |
|---|---:|
| Backend pytest | 30 passed |
| Frontend unit tests | 7 passed |
| Newman API collection | 53 requests |
| Newman assertions | 105 passed, 0 failed |
| Database consistency checks | 15 passed, 0 failed |
| Playwright E2E | 7 passed |
| GitHub Actions | All 4 CI jobs passed |

These are the latest reported regression/CI results, not tests run while editing this README. Newman reports are under `testing/reports/`; Playwright run output is generated locally and excluded from Git.

**Outstanding verification:** Vercel/Render deployment and live login have been verified, but the complete live loan journey through the deployed browser/API/Neon combination has not been completed. The 49 manual API test cases are still pending; automated Newman results are not counted as manual execution.

## GitHub Actions CI

The workflow at `.github/workflows/ci.yml` runs for pushes, pull requests, and manual dispatch. Required jobs:

1. **Backend pytest**
2. **Frontend checks** — Vitest, Oxlint, ESLint, TypeScript, production build
3. **Newman API and database checks**
4. **Playwright end-to-end**

Newman and Playwright use fresh temporary SQLite databases. The workflow does not deploy the application. Newman and Playwright reports are uploaded as artifacts. See [CI.md](CI.md) for local commands and monitoring details.

## Repository structure

```text
.
├── .github/workflows/ci.yml       # Four-job CI workflow
├── app/
│   ├── api/routes/                # Auth, customer, health, loan endpoints
│   ├── core/                      # Settings and validation
│   ├── db/                        # SQLAlchemy engine/session
│   ├── models/                    # Customer, profile, loan, security models
│   ├── schemas/                   # Pydantic request/response contracts
│   └── services/                  # Loan calculations, auth, sessions, rate limits
├── frontend/
│   ├── src/auth/                  # Frontend authentication/session state
│   ├── src/components/            # Shared layout, route guard, UI
│   ├── src/lib/                   # API client and frontend tests
│   └── src/pages/                 # Landing and customer workflows
├── tests/                         # Backend pytest suite
├── testing/
│   ├── ci/                        # Frontend ESLint setup
│   ├── manual/                    # Manual API case matrix and instructions
│   ├── playwright/                # TypeScript Page Objects and E2E suite
│   ├── postman/                   # Collection, environment, isolated runner
│   └── reports/                   # API/manual/browser summaries
├── CI.md                          # CI usage and monitoring
├── DEPLOYMENT.md                  # Main cloud and local QA configuration
├── SECURITY-REVIEW.md             # Dependency/security notes
└── requirements.txt               # Python dependencies
```

## Run locally

### Requirements

- Python 3.12
- Node.js and npm (Node 22 is used in CI)

### Backend

From the repository root:

```bash
python3.12 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
cp .env.example .env
```

Set a local JWT secret in the ignored `.env` file before use. The backend defaults to SQLite for local development.

```bash
.venv/bin/python -m uvicorn app.main:app --reload
```

Local URLs: API `http://127.0.0.1:8000`, Swagger `http://127.0.0.1:8000/docs`, health `http://127.0.0.1:8000/health`.

### Frontend

In another terminal:

```bash
cd frontend
npm ci
npm run dev
```

Open `http://127.0.0.1:5173`. Vite proxies `/api` to the local backend by default. Local Vite settings such as `LOANFLOW_BACKEND_URL` and `LOANFLOW_ALLOWED_HOST` are development-server configuration, not browser secrets.

### Run the checks

```bash
.venv/bin/python -m pytest -q
npm ci --prefix frontend
npm test --prefix frontend
npm run lint --prefix frontend
npm ci --prefix testing/ci
./testing/ci/node_modules/.bin/eslint frontend/src --config testing/ci/eslint.config.mjs
(cd frontend && npx tsc --noEmit -p tsconfig.app.json)
npm run build --prefix frontend
```

Install the corresponding Newman or Playwright npm dependencies before running their isolated scripts:

```bash
npm ci --prefix testing/postman
LOANFLOW_TEST_DB_MODE=fresh bash testing/postman/run_isolated.sh
npm ci --prefix testing/playwright
(cd testing/playwright && npx playwright install chromium)
LOANFLOW_TEST_DB_MODE=fresh bash testing/playwright/run_isolated.sh
```

The isolated runners create temporary servers and databases; they do not use project databases for test writes. See [testing/postman/README.md](testing/postman/README.md) and [testing/playwright/README.md](testing/playwright/README.md).

## Environment configuration

Never commit `.env` files, database URLs, JWT secrets, or credentials. Configure cloud secrets in the hosting provider's environment settings.

### Backend variables

| Variable | Purpose | Local default / production guidance |
|---|---|---|
| `APP_ENV` | Environment mode and production security validation | Local `development`; cloud Main `production` |
| `DATABASE_URL` | SQLAlchemy database connection | Local SQLite default; cloud Main uses the prepared Neon PostgreSQL URL |
| `JWT_SECRET_KEY` | JWT signing | Required secret in production; use an independent, strong value |
| `RATE_LIMIT_HMAC_KEY` | Pseudonymizes rate-limit client identifiers | Optional secret; if omitted, JWT secret is used |
| `CORS_ALLOWED_ORIGINS` | Allowed browser origins | Local Vite origin; production must be the exact HTTPS Vercel origin, no wildcard |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | Access-token lifetime | Default `15` |
| `REFRESH_TOKEN_EXPIRE_DAYS` | Refresh-token lifetime | Default `7` |
| `JWT_ALGORITHM` | JWT signing algorithm | Default `HS256` |
| `JWT_ISSUER`, `JWT_AUDIENCE` | JWT validation claims | Defaults `loanflow-api`, `loanflow-client` |
| `LOGIN_ATTEMPTS_PER_MINUTE` | Login rate limit | Default `10` |
| `REGISTRATION_ATTEMPTS_PER_HOUR` | Registration rate limit | Default `5` |
| `ANNUAL_INTEREST_RATE` | Demonstration loan calculation rate | Default `12.0` |
| `APP_NAME`, `API_V1_PREFIX` | API title and route prefix | Defaults `Loan Management API`, `/api/v1` |

`CORS_ALLOWED_ORIGINS` should be provided as a JSON list in the deployment environment. Example:

```text
CORS_ALLOWED_ORIGINS=["https://loan-flow-qa-automation.vercel.app"]
```

### Frontend variables

| Variable | Purpose | Value |
|---|---|---|
| `VITE_API_BASE_URL` | Browser API base URL | Local default `/api/v1`; cloud Main `https://loanflow-main-api.onrender.com/api/v1` |
| `LOANFLOW_BACKEND_URL` | Vite development proxy target | Optional; local default `http://127.0.0.1:8000` |
| `LOANFLOW_ALLOWED_HOST` | Optional hostname allowed by local Vite server | Leave unset for normal localhost use |

`VITE_*` values are public build-time configuration. Never put secrets in frontend variables.

## Cloud deployment

Only the Main environment is cloud-hosted:

- **Frontend:** Vercel static Vite build.
- **Backend:** Render Python web service, health check `/health`.
- **Database:** Neon PostgreSQL.
- **Python runtime:** pin Render to a fully qualified Python 3.12 patch release so it matches the project's tested runtime.
- **Render build:** `pip install -r requirements.txt`
- **Render start:** `uvicorn app.main:app --host 0.0.0.0 --port $PORT`
- **Frontend build-time API base:** `https://loanflow-main-api.onrender.com/api/v1`

The Dummy/QA environment remains local and uses React, FastAPI, and SQLite. The backend creates missing database tables at startup with SQLAlchemy `Base.metadata.create_all`; this is not a schema migration system. Full production operational/migration practices remain future work. See [DEPLOYMENT.md](DEPLOYMENT.md).

## Screenshots

No representative application screenshots are currently committed. Historical Playwright failure screenshots are excluded from the repository and are not presented as product screenshots. The live application is available at [loan-flow-qa-automation.vercel.app](https://loan-flow-qa-automation.vercel.app/).

## Limitations and security notes

- This is an educational simulation, not a lending, payment, KYC, or banking product.
- Mock KYC does not verify identity. Loan approval and repayment schedules do not trigger real financial activity.
- The complete live loan journey is pending verification; 49 manual API cases remain pending.
- `Base.metadata.create_all` creates missing tables but does not manage schema changes or replace migrations.
- The Newman dependency chain has a documented unresolved high-severity transitive Faker advisory. Newman is for the trusted, checked-in collection only and should run against isolated test databases. Details: [SECURITY-REVIEW.md](SECURITY-REVIEW.md).
- Keep production secrets in Render/hosting environment settings, restrict CORS to the exact frontend origin, and use fictional data only.

## Future scope

- Complete and record the full live frontend-to-API-to-Neon loan journey.
- Execute the remaining manual API cases and retain per-case evidence.
- Introduce a database migration strategy before evolving production schemas.
- Continue reviewing test-tool dependency advisories and compatible updates.

## Author

**Rajinder Kumar** — IIT Kanpur

## Further documentation

- [Phase 1 backend summary](PHASE_1_SUMMARY.md)
- [Phase 2 frontend summary](PHASE_2_SUMMARY.md)
- [CI workflow guide](CI.md)
- [Main deployment preparation](DEPLOYMENT.md)
- [Postman/Newman instructions](testing/postman/README.md)
- [Playwright instructions](testing/playwright/README.md)
- [Manual test-case status](testing/manual/README.md)
- [Security review](SECURITY-REVIEW.md)
