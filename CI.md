# LoanFlow CI/CD

This repository's GitHub Actions workflow runs tests and checks only; it does not deploy to production.

## What runs

The workflow at `.github/workflows/ci.yml` runs for pushes, pull requests, and manual `workflow_dispatch` requests. It has four independent jobs:

- **Backend:** installs the Python 3.12 requirements and runs pytest.
- **Frontend:** runs Vitest, the existing Oxlint check, ESLint, a TypeScript check, and the production Vite build.
- **Newman:** runs the Postman collection and database consistency checks.
- **Playwright:** runs the complete Chromium end-to-end suite.

Any failed required command fails its job and the workflow. Newman reports and Playwright's HTML report, JSON results, screenshots, traces, and videos are uploaded even when their test step fails. Artifacts are retained for 14 days.

## Isolated databases

CI sets `LOANFLOW_TEST_DB_MODE=fresh` for both API and UI automation. Each runner creates a new SQLite database inside its own temporary directory, starts a separate local API server, and removes the database and server on exit. FastAPI creates the schema at startup. Neither workflow needs `loan_management.db`, `loanflow_demo.db`, or a local `.env`.

No external authentication credentials are required by the Newman or Playwright jobs. GitHub secrets are not passed to these jobs.

For local use, the runners default to the existing QA database snapshot mode. They use `.venv/bin/python` when available; otherwise, they use `python3` or `python` from `PATH`, as configured by GitHub Actions. To use the CI-style empty database locally, run:

```bash
LOANFLOW_TEST_DB_MODE=fresh bash testing/postman/run_isolated.sh
LOANFLOW_TEST_DB_MODE=fresh bash testing/playwright/run_isolated.sh
```

## Local checks

Run the local checks from the project root:

```bash
.venv/bin/python -m pytest -q
npm ci --prefix frontend
npm ci --prefix testing/ci
npm test --prefix frontend
npm run lint --prefix frontend
./testing/ci/node_modules/.bin/eslint frontend/src --config testing/ci/eslint.config.mjs
(cd frontend && npx tsc --noEmit -p tsconfig.app.json)
npm run build --prefix frontend
npm ci --prefix testing/postman
LOANFLOW_TEST_DB_MODE=fresh bash testing/postman/run_isolated.sh
npm ci --prefix testing/playwright
(cd testing/playwright && npx playwright install chromium)
LOANFLOW_TEST_DB_MODE=fresh bash testing/playwright/run_isolated.sh
```

Python and npm dependencies use their checked-in manifests/lockfiles. GitHub Actions caches pip and npm downloads using those dependency files.

## Monitoring runs

Open the repository's **Actions** tab, choose **LoanFlow CI**, and inspect the four job results and step logs. Download `newman-reports-<run id>` for API assertions and database checks, or `playwright-report-<run id>` for the HTML UI report and failure evidence. Check failures in the job logs before relying on an artifact; artifact upload is configured with `always()` so results remain available after a failed test.

Branch protection can require the `Backend pytest`, `Frontend checks`, `Newman API and database checks`, and `Playwright end-to-end` statuses. Configure that in GitHub after the repository and workflow exist; this change does not alter repository settings.

## Repository preparation and scope

The workflow has no deployment job and requires no production credentials. Newman and Playwright run against fresh temporary databases in CI and do not read or write local main or QA databases.

The local text scan found no high-confidence API-key, private-key, cloud-token, or ngrok-token patterns. The `.env.example` files contain placeholders, and the unreferenced `file.jpe` image OCRs only as “LoanFlow / Log in / Create account.” Vite's ngrok host allowlist is configured through the ignored `frontend/.env.local` file and is documented in the frontend README.

The Newman dependency audit and its remaining Faker advisory are documented in [SECURITY-REVIEW.md](./SECURITY-REVIEW.md). The safe dependency overrides are locked and the isolated API suite was rerun; the current audit still reports one high-severity root advisory inherited across five package records. Newman is restricted to the trusted, checked-in LoanFlow collection in isolated testing environments. Do not execute arbitrary or untrusted collections, or target a main, QA, or production database.
