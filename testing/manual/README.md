# Manual API test execution

`manual_test_cases.csv` is the full manual API test matrix corresponding to the Postman request IDs. It is an Excel-compatible UTF-8 CSV. It currently contains 49 pending template cases, not verified per-case results.

The previous workspace summary reported 49 manual passes, but regenerating Postman assets accidentally replaced the case-level actual results and evidence with the pending template. A read-only search of VS Code Local History found no matching snapshot. Do not rely on the prior aggregate pass summary or mark these cases passed without re-executing them and recording evidence.

The browser checks are recorded separately: `testing/reports/manual_browser_smoke.csv` is the manual landing-page check, while `testing/reports/automated_browser_smoke.csv` is the Playwright smoke result. `testing/reports/execution_report.csv` contains automated Newman assertions against an isolated database; it is not evidence that manual cases were run.

## Safe setup

Use an isolated copy of `loanflow_demo.db` when following the test cases. Do not point write operations at `loan_management.db` or the preserved QA database.

Example snapshot and isolated backend startup from the project root:

```bash
mkdir -p /tmp/loanflow-manual
.venv/bin/python - <<'PY'
import sqlite3
source = sqlite3.connect("file:loanflow_demo.db?mode=ro", uri=True)
target = sqlite3.connect("/tmp/loanflow-manual/loanflow.sqlite")
try:
    source.backup(target)
finally:
    target.close()
    source.close()
PY
DATABASE_URL=sqlite:////tmp/loanflow-manual/loanflow.sqlite \
  .venv/bin/uvicorn app.main:app --host 127.0.0.1 --port 8003
```

In the imported Postman environment, set `baseUrl` to `http://127.0.0.1:8003`. Use the fictional sample profile and dynamically unique `example.com` emails; do not enter real personal data. Stop the isolated server when finished. Keep the temporary snapshot separate from the QA database.

## Recording results

For a future rerun, perform each case, compare status and body with the expected result, then update **Actual Result**, **Manual Status**, and **Evidence / Notes** in a copy of the CSV. Use `Passed`, `Failed`, or `Blocked`; never mark a case passed without executing it. Record reproducible failures in `testing/reports/bug_reports.csv` with request/response evidence and the case ID.

The Postman automated execution results are in `testing/reports/execution_report.csv`. Manual cases remain pending until someone performs the manual steps.
