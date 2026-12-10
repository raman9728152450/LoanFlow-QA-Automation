# Phase 2: LoanFlow frontend

## Delivered

Built an API-connected React 19, TypeScript, Vite, Tailwind, Axios, React Router, and Lucide frontend in `frontend/`. The public LoanFlow landing page includes a local EMI calculator using the documented 12% annual rate. Authenticated pages provide a customer dashboard, profile editing, mock KYC, eligibility, loan review/submission, loan details, repayment schedule, and cancellation.

API contracts were checked from the generated Phase 1 OpenAPI document. Request and response types match the existing API; monetary response values are typed as decimal strings. Registration submits the existing profile fields and then logs in using the actual JSON login API. Eligibility, loan creation, dashboard, profile, KYC, refresh, detail, schedule, and cancellation all use the central Axios client.

The Vite development proxy forwards `/api` to `127.0.0.1:8000` by default; `LOANFLOW_BACKEND_URL` can select another local port. JWT tokens are stored in browser `sessionStorage`, refreshed on 401, and cleared if refresh fails. Mock KYC and automatic backend approval are clearly labelled simulations. No frontend secret, real financial integration, identity document collection, or Phase 3/Postman work was added.

## Pages and API connections

- Landing: local EMI estimate and links to registration/login.
- Register/login: `/auth/register`, `/auth/login`, `/auth/me`, `/auth/refresh`.
- Dashboard: `/customers/me`, `GET /loans`.
- Profile: `GET`/`PATCH /customers/me`.
- Mock KYC: `POST /customers/me/kyc/verify`.
- Eligibility: `POST /loans/eligibility`.
- Application: eligibility check followed by `POST /loans`.
- Loan details: `GET /loans/{loan_id}`, `GET /loans/{loan_id}/repayments`, and confirmed `POST /loans/{loan_id}/cancel`.

All paths above are under `/api/v1`.

## Local commands

Start backend from the repository root:

```bash
.venv/bin/python -m uvicorn app.main:app --reload
```

Start frontend from `frontend/`:

```bash
npm install
npm run dev
```

Local frontend URL: `http://127.0.0.1:5173`. Swagger remains at `http://127.0.0.1:8000/docs`.

## Verification

- `npm test`: **6 passed** (Axios API contract, all frontend operation paths, token refresh, and HTTP/network error mapping).
- `npm run build`: passed TypeScript compilation and Vite production build.
- `npm run lint`: passed with no warnings.
- Browser flow against the actual FastAPI API and an isolated SQLite database: registration, logout/login, profile update, mock KYC, eligibility, application review/submission, loan detail, 12-row repayment schedule, and cancellation all completed. Reopened the cancelled loan and confirmed all 12 installments showed cancelled.
- Mobile viewport checks of the landing page and authenticated dashboard at 390px both reported document width 390px (no horizontal overflow).
- Live local smoke checks passed on `http://127.0.0.1:5173` with the API proxy connected to the isolated backend on port 8001.
- Backend tests were not rerun because Phase 1 backend files were not changed.

The first E2E backend start attempt found port 8000 occupied by an existing service. It was left untouched; integration verification ran against an isolated backend on port 8001 with the Vite proxy directed there.

## Limitations

- The backend’s rules-only approval and mock KYC are simulations, not financial decisions or identity verification.
- Token storage is browser session storage; production deployment should evaluate a same-origin secure-cookie/BFF design and add standard production hardening.
- The default Vite proxy is for local development. Production requires an API reverse proxy or a narrowly scoped CORS configuration.
- No outstanding build or test blockers.
