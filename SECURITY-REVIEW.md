# LoanFlow dependency security review

## Scope and result

The review covers the Newman test-tool dependency tree in `testing/postman/`, repository ignore rules, and the local secret scan performed while preparing for publication. The backend and frontend production dependencies are not included in the Newman audit.

The initial Newman audit reported 19 package-level findings: 1 critical, 12 high, and 6 moderate. Same-major overrides were applied for `flatted`, `handlebars`, `jose`, `lodash`, `node-forge`, `qs`, and `underscore`. The `csv-parse` and `uuid` fixes required major-version overrides; the locked Newman run verified they work with the current collection.

The current `npm audit --prefix testing/postman` reports five high-severity package records, all inherited from one underlying Faker advisory. It reports no critical, moderate, or low findings. The active root advisory is:

| # | Severity | File | Lines | Vulnerability | Confidence |
|---|----------|------|-------|---------------|------------|
| 1 | 🟠 HIGH | testing/postman/package-lock.json | 1136 | GHSA-qxc2-j82w-r537: `@faker-js/faker` versions through 10.4.0 allow arbitrary code execution through `helpers.fake`; the vulnerable 5.5.3 copy is required by the current `postman-collection` dependency. The audit also reports inherited high findings for `postman-collection`, `newman`, `postman-runtime`, and `postman-sandbox`. | 9/10 |

## Remediation and compatibility

The dependency overrides in `testing/postman/package.json` pin patched releases for the seven same-major packages above, plus `csv-parse` 7.0.2 and `uuid` 11.1.1. `npm ci --prefix testing/postman` completed successfully. With those compatible fixes, the isolated Newman suite passed all 49 requests and 98 assertions, and all 15 database consistency checks passed.

An override to `@faker-js/faker` 10.6.0 was evaluated and rejected: the current `postman-collection` 4.4.0 initialization fails because it calls the removed `faker.address.city` API. The override was removed and the compatible 5.5.3 dependency retained. Forcing a Newman/Postman major downgrade or patching code under `node_modules` was not considered a safe fix. Upgrade this dependency chain only with a compatible upstream Newman/Postman release and regression testing.

A user-approved trial of the audit-suggested Newman 5.3.2 downgrade also failed validation. Its dependency chain imports the legacy `uuid/v4` subpath, which is not exported by the patched `uuid` 11.1.1 override; the isolated Newman run failed before tests started. That trial also increased the audit result to eight findings (5 high, 3 moderate). The lockfiles were restored to Newman 6.2.3, the historical API reports were restored, and the retained version passed the isolated API suite again.

The remaining dependency is used only by Newman, not by the LoanFlow runtime. CI uses a fresh temporary SQLite database and does not configure production credentials. However, CI executes repository-controlled collection and test code; review untrusted pull requests before allowing their workflows to run with any sensitive permissions.

## Repayment schedule ownership follow-up

A staged-code review raised a concern that the repayment-schedule endpoint did not check loan ownership. That alert was not reproducible against the current source: the endpoint's loan lookup filters on both the requested loan ID and the authenticated customer's ID, returning 404 when no owned loan matches. Added a regression assertion in `tests/test_loans.py` for cross-customer repayment-schedule access. No application business logic was changed; the regression assertion passed in the full 10-test backend suite.

## Repository publication checks

The `.gitignore` patterns cover environment files except `.env.example`, SQLite databases and journals, credentials and signing keys, ngrok configuration, dependency trees, and generated Playwright output. A high-confidence scan of the staged blobs found no API/private/cloud/active-ngrok token patterns; `.env.example` values are placeholders. Git is initialized on `main` with the requested `origin`; 103 project files are staged for review, with no commit or push made. Local environment files, databases, generated Playwright evidence, and the database-consistency report remain excluded.

The public ngrok hostname is no longer in source; Vite reads it from the ignored `frontend/.env.local` through `LOANFLOW_ALLOWED_HOST`. The frontend README and `.env.example` document this server-only setting. Applying the config change required one brief, user-approved Vite restart.
