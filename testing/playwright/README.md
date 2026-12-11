# LoanFlow Phase 4 Playwright E2E

This TypeScript Playwright suite uses a Page Object Model and covers the React UI and FastAPI contract through a separate Vite proxy.

## Install and run

```bash
cd testing/playwright
npm install
npx playwright install chromium
npm run test:isolated
```

`run_isolated.sh` makes a consistent SQLite snapshot of `loanflow_demo.db` using SQLite's backup API, verifies the copy, and starts separate API and Vite test servers on dynamically selected ports. Playwright runs only against those test servers. Set `LOANFLOW_TEST_DB_MODE=fresh` to use a new empty temporary database instead; CI uses this mode and does not read local project databases. The existing QA website/backend and ngrok tunnel are not stopped. The isolated test database and servers are removed when the runner exits.

The runner sets `APP_ENV=ci` and points the backend at a temporary SQLite database. It requires no external authentication credentials.

## Coverage

The suite includes landing/navigation and calculator behavior; valid registration and browser-side invalid form validation; valid and invalid login; failed-refresh session expiry; server-backed logout with access-token revocation, session clearing, and protected-route redirects; profile reads/updates; simulated KYC; eligible and rejected eligibility checks; application review/confirmation; dashboard loan details and repayment schedule; cancellation and cancelled installments; and desktop, tablet, and mobile layouts.

The end-to-end journey uses a unique fictional `example.com` customer each run. Test data is stored only in the temporary SQLite snapshot.

Playwright CLI arguments can be passed through the isolated runner for a focused retest, for example:

```bash
bash testing/playwright/run_isolated.sh tests/loanflow.spec.ts -g "login shows an error"
```

## Reports and failures

- HTML report: `playwright-report/index.html`
- Machine-readable test results: `test-results/results.json`
- Screenshots, traces, and video: `test-results/artifacts/` for failed tests only

Playwright failures are kept visible in the command exit status and HTML report. Do not edit the report to turn a failed test into a pass. Inspect the trace and screenshot before filing a defect. The automated UI results are separate from Phase 3 manual cases and Newman API results under `testing/reports/`.

The suite runs with one worker to avoid SQLite write contention. You may set `PLAYWRIGHT_BASE_URL` when running tests against a separately prepared environment, but the recommended command is the isolated runner above.
