# LoanFlow Phase 4 Playwright E2E Summary

## Final status

The invalid-login error mapping defect documented in [BUGS_FOUND.md](./BUGS_FOUND.md) is fixed.

| Verification | Result |
| --- | ---: |
| Focused invalid-login and session-expiry Playwright retest | 2 passed |
| Complete Playwright suite | 7 passed, 0 failed, 0 skipped |
| Frontend unit tests | 6 passed |
| Frontend production build | Passed |
| Newman API run | 49 requests; 98 assertions passed, 0 failed |
| Newman database checks | 15 passed, 0 failed |

The Playwright suite covers landing and navigation, registration, incorrect login, failed token refresh/session expiry, protected routes, profile updates, mock KYC, eligible and ineligible loan checks, application submission, dashboard and repayment schedule, loan cancellation, and desktop/tablet/mobile layouts. The existing incorrect-login assertion was retained unchanged.

## Root cause and session-expiry behavior

The login endpoint returns HTTP 401 with `Incorrect email or password`, but the shared error formatter treated every 401 as an expired session. The login page now requests login-specific formatting so the backend detail is shown. Other 401s continue to use the original session-expiry message. A focused regression test confirms a failed token refresh still redirects to `/login?reason=session-expired` and displays the expiry notice.

## Reports and evidence

- Current passing report: [playwright-report/index.html](./playwright-report/index.html) (local generated output; excluded from Git).
- Current machine-readable results: [test-results/results.json](./test-results/results.json) (local generated output; excluded from Git).
- Original failure report and evidence remain locally at [original-phase4-failure/](./original-phase4-failure/) and are excluded from Git staging.
- Newman reports: [phase3_summary.csv](../reports/phase3_summary.csv), [execution_report.csv](../reports/execution_report.csv), [database_consistency.csv](../reports/database_consistency.csv), and [bug_reports.csv](../reports/bug_reports.csv).

The manual API CSV currently contains **49 pending template cases**. The prior workspace summary reported 49 passes, but the per-case actual results and evidence were accidentally overwritten while regenerating Postman assets and could not be recovered from VS Code Local History. These manual results are not represented as verified in the current report summaries.

## Environment safety

Both automated runners used temporary copies of `loanflow_demo.db`; the source was opened read-only. Read-only integrity checks returned `ok` for `loan_management.db` and `loanflow_demo.db`. The existing QA services remained available, and the isolated test processes and temporary databases were cleaned up. No Phase 5 work was started.
