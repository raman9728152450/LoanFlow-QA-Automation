# LoanFlow Phase 3 API testing

## Import into Postman

1. In Postman, choose **Import** and select `LoanFlow_Phase3.postman_collection.json`.
2. Import `LoanFlow_QA.postman_environment.json` in the same way.
3. Select the **LoanFlow QA Local** environment.
4. The collection covers all 15 API operations in the current OpenAPI document. Its requests also include schema validation, business-rule boundaries, authentication, customer isolation, loan lifecycle, and response assertions.

The collection creates fictional customers and a loan. Do not run its write requests against a database that must remain unchanged. The environment's default URL is the existing QA backend (`http://127.0.0.1:8002`); override `baseUrl` to an isolated backend before sending requests manually.

## Run automated tests safely

From the project root:

```bash
bash testing/postman/run_isolated.sh
```

By default, the script uses SQLite's backup API to copy `loanflow_demo.db` into a temporary directory and verifies the copy. In fresh mode it creates an empty database without reading project databases. Both modes start a separate Uvicorn process on an available local port and run Newman against that isolated database. The QA backend, QA database, frontend, and ngrok tunnel are not used for test writes. The temporary server and database are removed by the script when it exits. No application business logic is changed.

For CI or a clean local run, set `LOANFLOW_TEST_DB_MODE=fresh` to create a new empty SQLite database instead of copying the local QA database. FastAPI creates its schema when the isolated server starts. Newman uses the checked-in lockfile with `npm ci --prefix testing/postman`; without that installation the runner falls back to `npx --yes newman`.

The script writes Excel-compatible UTF-8 CSV reports to `testing/reports/`:

- `phase3_summary.csv` — per-run Newman request/assertion totals and the count of manual cases not run, derived from each case's `Manual Status`.
- `execution_report.csv` — per-assertion Newman results.
- `database_consistency.csv` — integrity, ownership, schedule and accounting checks.
- `bug_reports.csv` — failed assertions/database checks for triage; header-only means none were observed.

The current manual execution totals and the separate browser/API execution categories are in `manual_execution_summary.csv`.

## JWT token capture

The successful login request saves `access_token` and `refresh_token` to the active Postman environment. The refresh test rotates both values and retains the old refresh token for replay detection. Subsequent requests use the access token through collection-level bearer authentication. Separate tokens are captured for the second customer and age-boundary accounts to test authorization without replacing the primary customer's token.

The generated collection also checks secure logout, access-token revocation after logout, rotated refresh-token reuse detection, and family-wide access-token revocation. These are automated Newman cases; regenerating the collection preserves the existing 49-row manual execution CSV and its results.

Fictional test credentials are created per run. Do not use real customer data or credentials.
