# Phase 4 UI Defect

## Invalid login showed a misleading session-expiry message

- **Status:** Fixed and retested.
- **Reproduction:** Submit an unregistered fictional email and an incorrect password on `/login`.
- **Expected:** The backend's `Incorrect email or password` detail.
- **Previously observed:** `Your session has expired. Please sign in again.`

### Root cause

The login endpoint correctly returns HTTP 401 with `detail: "Incorrect email or password"`. `authApi.login` marks that request `skipAuthRefresh`, so it is rejected as a normal login failure. However, `LoginPage` passed the error to `getApiErrorMessage` without endpoint context, and that shared formatter mapped every HTTP 401 to the generic session-expiry message. The formatter therefore discarded the login endpoint's more specific response.

Genuine protected-request expiry follows a separate path in the Axios response interceptor: it attempts token refresh and, if refresh fails, clears stored tokens and navigates to `/login?reason=session-expired`. That logic and the login page's session-expiry notice remain unchanged.

### Fix

`getApiErrorMessage` now accepts an optional login context. In that context, a 401 displays the backend detail (with an incorrect-credentials fallback); all other 401 errors retain the session-expiry message. The login page supplies that context. The prior Playwright assertion was not changed; a separate test was added to verify the failed-refresh expiry redirect remains active.

### Verification

- Focused Playwright retest: **2 passed** (incorrect credentials and failed token refresh).
- Full isolated Playwright suite: **7 passed, 0 failed, 0 skipped**.
- Frontend unit tests: **6 passed**; production build passed.
- Newman against its isolated temporary database: **49 requests, 98 assertions passed, 0 failed; 15 database checks passed**.
- Both main and QA database integrity checks returned `ok`; the Newman and Playwright runners opened the QA database read-only and tested against temporary copies.

The original failing report and evidence remain locally under [original-phase4-failure/](./original-phase4-failure/) but are excluded from Git staging as sensitive test evidence.

## Related API report accuracy correction

The previous workspace summary reported 49 manual API passes, but regenerating Postman assets accidentally replaced the case-level actual results and evidence with a pending template. A read-only VS Code Local History search found no original snapshot. The current case CSV has 49 pending cases; no prior per-case results are being represented as verified, and the manual execution summary has been corrected accordingly.
