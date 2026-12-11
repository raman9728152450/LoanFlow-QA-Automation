import csv
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
POSTMAN = ROOT / "testing" / "postman"
MANUAL = ROOT / "testing" / "manual"

items = []
manual_cases = []


def assertion(case_id: str, label: str, code: str) -> str:
    return f'pm.test("{case_id} {label}", function () {{ {code} }});'


def add(
    case_id: str,
    title: str,
    method: str,
    path: str,
    expected_status: int,
    expected: str,
    *,
    body: dict | None = None,
    auth: str = "primary",
    checks: list[tuple[str, str]] | None = None,
    feature: str = "API",
) -> None:
    request: dict = {
        "method": method,
        "header": [],
        "url": f"{{{{baseUrl}}}}{path}",
    }
    if body is not None:
        request["header"].append({"key": "Content-Type", "value": "application/json"})
        request["body"] = {
            "mode": "raw",
            "raw": json.dumps(body, separators=(",", ":")),
            "options": {"raw": {"language": "json"}},
        }
    if auth == "none":
        request["auth"] = {"type": "noauth"}
    elif auth == "other":
        request["auth"] = {
            "type": "bearer",
            "bearer": [{"key": "token", "value": "{{otherAccessToken}}", "type": "string"}],
        }
    elif auth == "minor":
        request["auth"] = {
            "type": "bearer",
            "bearer": [{"key": "token", "value": "{{minorAccessToken}}", "type": "string"}],
        }
    elif auth != "primary":
        raise ValueError(f"Unknown auth selector: {auth}")

    tests = [
        assertion(case_id, "HTTP status", f"pm.response.to.have.status({expected_status});"),
        *[
            assertion(case_id, label, code)
            for label, code in (checks or [])
        ],
    ]
    item = {
        "name": f"[{case_id}] {title}",
        "request": request,
        "event": [
            {
                "listen": "test",
                "script": {"type": "text/javascript", "exec": tests},
            }
        ],
    }
    items.append(item)
    manual_cases.append(
        {
            "Test Case ID": case_id,
            "Feature": feature,
            "Test Case": title,
            "Preconditions": "LoanFlow API available; use the isolated test environment described in README.md.",
            "Steps": f"Send {method} {path}; inspect HTTP status and response body.",
            "Test Data": json.dumps(body, ensure_ascii=False) if body is not None else "As configured in the Postman environment.",
            "Expected Result": f"HTTP {expected_status}; {expected}",
            "Actual Result": "",
            "Manual Status": "Pending - manual execution not performed",
            "Evidence / Notes": f"Automated Postman counterpart: {case_id}.",
        }
    )


customer = {
    "full_name": "Phase Three Fictional Customer",
    "date_of_birth": "1990-04-15",
    "phone": "+15555550123",
    "address": "100 Example Avenue, Test City",
    "monthly_income": "15000.00",
    "email": "{{email}}",
    "password": "{{password}}",
}
loan_min = {"amount": "10000.00", "tenure_months": 6}
loan_max = {"amount": "500000.00", "tenure_months": 60}

add("TC-001", "Health endpoint", "GET", "/health", 200, "status is ok.", auth="none",
    checks=[("health body", 'pm.expect(pm.response.json().status).to.eql("ok");')], feature="Health")
add("TC-002", "Register valid customer", "POST", "/api/v1/auth/register", 201,
    "returns a customer ID, normalized email, and active account.",
    body=customer, auth="none",
    checks=[
        ("customer response shape", 'const b=pm.response.json(); pm.expect(b.id).to.be.a("number"); pm.expect(b.email).to.eql(pm.environment.get("email")); pm.expect(b.is_active).to.eql(true); pm.environment.set("customerId", String(b.id));'),
    ], feature="Authentication")
add("TC-003", "Reject malformed registration email", "POST", "/api/v1/auth/register", 422,
    "validation details identify invalid input; no account should be created.",
    body={**customer, "email": "not-an-email"}, auth="none",
    checks=[("validation response", 'pm.expect(pm.response.json().detail).to.be.an("array");')], feature="Validation")
add("TC-004", "Reject duplicate registration email", "POST", "/api/v1/auth/register", 409,
    "reports that an account with the email already exists.",
    body=customer, auth="none",
    checks=[("duplicate message", 'pm.expect(pm.response.json().detail).to.include("already exists");')], feature="Validation")
add("TC-005", "Login valid customer", "POST", "/api/v1/auth/login", 200,
    "returns bearer access and refresh tokens that are saved to the environment.",
    body={"email": "{{email}}", "password": "{{password}}"}, auth="none",
    checks=[("capture JWT tokens", 'const b=pm.response.json(); pm.expect(b.access_token).to.be.a("string").and.not.empty; pm.expect(b.refresh_token).to.be.a("string").and.not.empty; pm.environment.set("accessToken", b.access_token); pm.environment.set("refreshToken", b.refresh_token);')], feature="Authentication")
add("TC-006", "Reject incorrect password", "POST", "/api/v1/auth/login", 401,
    "returns the incorrect email or password error.",
    body={"email": "{{email}}", "password": "WrongPassword!2026"}, auth="none",
    checks=[("error body", 'pm.expect(pm.response.json().detail).to.eql("Incorrect email or password");')], feature="Authentication")
add("TC-007", "Refresh valid tokens", "POST", "/api/v1/auth/refresh", 200,
    "returns non-empty access and refresh tokens and updates both environment variables.",
    body={"refresh_token": "{{refreshToken}}"}, auth="none",
    checks=[("capture rotated JWT tokens", 'const b=pm.response.json(); pm.expect(b.access_token).to.be.a("string").and.not.empty; pm.expect(b.refresh_token).to.be.a("string").and.not.empty; pm.environment.set("previousRefreshToken", pm.environment.get("refreshToken")); pm.environment.set("accessToken", b.access_token); pm.environment.set("refreshToken", b.refresh_token);')], feature="Authentication")
add("TC-008", "Reject invalid refresh token", "POST", "/api/v1/auth/refresh", 401,
    "returns an invalid or expired refresh token error.",
    body={"refresh_token": "not-a-valid-refresh-token"}, auth="none",
    checks=[("error body", 'pm.expect(pm.response.json().detail).to.include("Invalid or expired");')], feature="Authentication")
add("TC-009", "Get authenticated account", "GET", "/api/v1/auth/me", 200,
    "returns the registered customer's ID and email.",
    checks=[("account identity", 'const b=pm.response.json(); pm.expect(String(b.id)).to.eql(pm.environment.get("customerId")); pm.expect(b.email).to.eql(pm.environment.get("email"));')], feature="Authentication")
add("TC-010", "Reject unauthenticated account request", "GET", "/api/v1/auth/me", 401,
    "denies access when no bearer token is supplied.", auth="none",
    checks=[("unauthorized body", 'pm.expect(pm.response.json().detail).to.include("token");')], feature="Authorization")
add("TC-011", "Get newly registered profile", "GET", "/api/v1/customers/me", 200,
    "profile belongs to the registered customer and KYC begins pending.",
    checks=[("profile ownership and initial KYC", 'const b=pm.response.json(); pm.expect(String(b.customer_id)).to.eql(pm.environment.get("customerId")); pm.expect(b.kyc_status).to.eql("pending");')], feature="Customer profile")
add("TC-012", "Update profile fields", "PATCH", "/api/v1/customers/me", 200,
    "returns updated name and resets mock KYC status to pending.",
    body={"full_name": "Phase Three QA Customer"},
    checks=[("updated values", 'const b=pm.response.json(); pm.expect(b.full_name).to.eql("Phase Three QA Customer"); pm.expect(b.kyc_status).to.eql("pending");')], feature="Customer profile")
add("TC-013", "Reject explicit null profile field", "PATCH", "/api/v1/customers/me", 422,
    "rejects null values instead of overwriting profile data.",
    body={"full_name": None},
    checks=[("validation body", 'pm.expect(pm.response.json().detail).to.be.an("array");')], feature="Validation")
add("TC-014", "Reject empty profile update", "PATCH", "/api/v1/customers/me", 422,
    "requires at least one profile field.",
    body={},
    checks=[("empty update message", 'pm.expect(pm.response.json().detail).to.include("At least one profile field");')], feature="Validation")
add("TC-015", "Block eligibility while KYC is pending", "POST", "/api/v1/loans/eligibility", 200,
    "returns eligible false and includes the mock KYC requirement.",
    body=loan_min,
    checks=[("KYC business rule", 'const b=pm.response.json(); pm.expect(b.eligible).to.eql(false); pm.expect(b.reasons.join(" ")).to.include("Mock KYC");')], feature="Eligibility")
add("TC-016", "Verify primary mock KYC", "POST", "/api/v1/customers/me/kyc/verify", 200,
    "returns verified and clearly identifies this as mock verification.",
    checks=[("mock verification response", 'const b=pm.response.json(); pm.expect(b.status).to.eql("verified"); pm.expect(b.message.toLowerCase()).to.include("mock");')], feature="Mock KYC")
add("TC-017", "Eligibility at minimum loan and income boundary", "POST", "/api/v1/loans/eligibility", 200,
    "INR 10,000 for 6 months at exactly INR 15,000 monthly income is eligible; EMI and totals are consistent.",
    body=loan_min,
    checks=[("minimum business boundaries and EMI", 'const b=pm.response.json(); pm.expect(b.eligible).to.eql(true); pm.expect(Number(b.amount)).to.eql(10000); pm.expect(b.tenure_months).to.eql(6); pm.expect(Number(b.annual_interest_rate)).to.eql(12); const r=0.12/12,n=6,expected=Math.round((10000*r*Math.pow(1+r,n)/(Math.pow(1+r,n)-1))*100)/100; pm.expect(Math.abs(Number(b.emi)-expected)).to.be.below(0.02); pm.expect(Math.abs(Number(b.total_payment)-Number(b.emi)*n)).to.be.below(0.02);')], feature="Eligibility")
add("TC-018", "Eligibility at maximum loan and tenure boundary", "POST", "/api/v1/loans/eligibility", 200,
    "INR 500,000 for 60 months is accepted and returns a positive EMI and total payment.",
    body=loan_max,
    checks=[("maximum boundary calculation", 'const b=pm.response.json(); pm.expect(b.eligible).to.eql(true); pm.expect(Number(b.amount)).to.eql(500000); pm.expect(b.tenure_months).to.eql(60); pm.expect(Number(b.emi)).to.be.above(0); pm.expect(Number(b.total_payment)).to.be.above(500000);')], feature="Eligibility")
add("TC-019", "Reject amount below minimum", "POST", "/api/v1/loans/eligibility", 422,
    "rejects amount INR 9,999.99 with request validation details.",
    body={"amount": "9999.99", "tenure_months": 6},
    checks=[("validation body", 'pm.expect(pm.response.json().detail).to.be.an("array");')], feature="Validation")
add("TC-020", "Reject amount above maximum", "POST", "/api/v1/loans/eligibility", 422,
    "rejects amount INR 500,000.01 with request validation details.",
    body={"amount": "500000.01", "tenure_months": 6},
    checks=[("validation body", 'pm.expect(pm.response.json().detail).to.be.an("array");')], feature="Validation")
add("TC-021", "Reject tenure below minimum", "POST", "/api/v1/loans/eligibility", 422,
    "rejects a 5-month tenure.",
    body={"amount": "10000.00", "tenure_months": 5},
    checks=[("validation body", 'pm.expect(pm.response.json().detail).to.be.an("array");')], feature="Validation")
add("TC-022", "Reject tenure above maximum", "POST", "/api/v1/loans/eligibility", 422,
    "rejects a 61-month tenure.",
    body={"amount": "10000.00", "tenure_months": 61},
    checks=[("validation body", 'pm.expect(pm.response.json().detail).to.be.an("array");')], feature="Validation")

adult18 = {**customer, "full_name": "Fictional 18 Year Old", "date_of_birth": "2008-12-10",
           "email": "{{adult18Email}}", "monthly_income": "20000.00"}
add("TC-023", "Register 18-year-old boundary customer", "POST", "/api/v1/auth/register", 201,
    "accepts a customer whose birth date makes them exactly 18 on 2026-12-10.",
    body=adult18, auth="none",
    checks=[("customer created", 'pm.expect(pm.response.json().id).to.be.a("number");')], feature="Age boundary")
add("TC-024", "Login 18-year-old boundary customer", "POST", "/api/v1/auth/login", 200,
    "returns tokens for the boundary-age customer.",
    body={"email": "{{adult18Email}}", "password": "{{password}}"}, auth="none",
    checks=[("capture age-boundary token", 'const b=pm.response.json(); pm.expect(b.access_token).to.be.a("string").and.not.empty; pm.environment.set("adult18AccessToken", b.access_token);')], feature="Age boundary")
add("TC-025", "KYC accepts exactly 18 years of age", "POST", "/api/v1/customers/me/kyc/verify", 200,
    "mock KYC returns verified for the 18-year-old boundary customer.",
    auth="none",
    checks=[("age boundary KYC", 'const b=pm.response.json(); pm.expect(b.status).to.eql("verified");')],
    feature="Age boundary")
items[-1]["request"]["auth"] = {
    "type": "bearer",
    "bearer": [{"key": "token", "value": "{{adult18AccessToken}}", "type": "string"}],
}

minor = {**customer, "full_name": "Fictional Minor Customer", "date_of_birth": "2009-12-10",
         "email": "{{minorEmail}}", "monthly_income": "20000.00"}
add("TC-026", "Register underage customer for KYC rejection", "POST", "/api/v1/auth/register", 201,
    "registration accepts valid historical DOB; age rejection is enforced by mock KYC.",
    body=minor, auth="none",
    checks=[("customer created", 'pm.expect(pm.response.json().id).to.be.a("number");')], feature="Age boundary")
add("TC-027", "Login underage customer", "POST", "/api/v1/auth/login", 200,
    "returns tokens for the underage test account.",
    body={"email": "{{minorEmail}}", "password": "{{password}}"}, auth="none",
    checks=[("capture minor token", 'const b=pm.response.json(); pm.expect(b.access_token).to.be.a("string").and.not.empty; pm.environment.set("minorAccessToken", b.access_token);')], feature="Age boundary")
add("TC-028", "Mock KYC rejects underage customer", "POST", "/api/v1/customers/me/kyc/verify", 200,
    "returns rejected with the minimum age reason.",
    auth="minor",
    checks=[("underage rejection", 'const b=pm.response.json(); pm.expect(b.status).to.eql("rejected"); pm.expect(b.message).to.include("at least 18");')], feature="Mock KYC")

add("TC-029", "Submit eligible minimum loan", "POST", "/api/v1/loans", 201,
    "creates an approved INR 10,000 six-month loan and captures its ID.",
    body=loan_min,
    checks=[("loan response and capture ID", 'const b=pm.response.json(); pm.expect(b.status).to.eql("approved"); pm.expect(Number(b.amount)).to.eql(10000); pm.expect(b.tenure_months).to.eql(6); pm.environment.set("loanId", String(b.id)); pm.environment.set("loanEmi", b.emi); pm.environment.set("loanInterest", b.total_interest);')], feature="Loan application")
add("TC-030", "Set income below eligibility threshold", "PATCH", "/api/v1/customers/me", 200,
    "accepts positive income INR 14,999.99 for eligibility-rule testing.",
    body={"monthly_income": "14999.99"},
    checks=[("income update", 'pm.expect(Number(pm.response.json().monthly_income)).to.eql(14999.99);')], feature="Eligibility")
add("TC-031", "Reject eligibility below income minimum", "POST", "/api/v1/loans/eligibility", 200,
    "returns eligible false with the INR 15,000 minimum income reason.",
    body={"amount": "10000.00", "tenure_months": 6},
    checks=[("income business rule", 'const b=pm.response.json(); pm.expect(b.eligible).to.eql(false); pm.expect(b.reasons.join(" ")).to.include("15000");')], feature="Eligibility")
add("TC-032", "Reject ineligible loan application", "POST", "/api/v1/loans", 422,
    "does not create a loan while the customer income is below the eligibility threshold.",
    body=loan_min,
    checks=[("business rejection response", 'const b=pm.response.json(); pm.expect(JSON.stringify(b.detail)).to.include("not eligible"); pm.expect(JSON.stringify(b.detail)).to.include("15000");')], feature="Loan application")
add("TC-033", "Restore income after negative eligibility tests", "PATCH", "/api/v1/customers/me", 200,
    "restores test customer's monthly income to INR 15,000.",
    body={"monthly_income": "15000.00"},
    checks=[("income restored", 'pm.expect(Number(pm.response.json().monthly_income)).to.eql(15000);')], feature="Eligibility")

other = {**customer, "full_name": "Second Fictional QA Customer", "email": "{{otherEmail}}"}
add("TC-034", "Register second customer for isolation checks", "POST", "/api/v1/auth/register", 201,
    "creates a separate account with a different customer ID.",
    body=other, auth="none",
    checks=[("second customer ID", 'const b=pm.response.json(); pm.expect(b.id).to.be.a("number"); pm.expect(String(b.id)).not.to.eql(pm.environment.get("customerId")); pm.environment.set("otherCustomerId", String(b.id));')], feature="Authorization")
add("TC-035", "Login second customer", "POST", "/api/v1/auth/login", 200,
    "captures a second customer's JWT without replacing the primary token.",
    body={"email": "{{otherEmail}}", "password": "{{password}}"}, auth="none",
    checks=[("capture second JWT", 'const b=pm.response.json(); pm.expect(b.access_token).to.be.a("string").and.not.empty; pm.environment.set("otherAccessToken", b.access_token); pm.environment.set("otherRefreshToken", b.refresh_token);')], feature="Authorization")
add("TC-036", "Get second customer's own profile", "GET", "/api/v1/customers/me", 200,
    "returns only the second customer's profile.",
    auth="other",
    checks=[("profile ownership", 'pm.expect(String(pm.response.json().customer_id)).to.eql(pm.environment.get("otherCustomerId"));')], feature="Authorization")
add("TC-037", "Deny cross-customer loan detail", "GET", "/api/v1/loans/{{loanId}}", 404,
    "does not disclose the primary customer's loan to a different authenticated customer.",
    auth="other",
    checks=[("not found response", 'pm.expect(pm.response.json().detail).to.eql("Loan application not found");')], feature="Authorization")
add("TC-038", "Deny cross-customer repayment schedule", "GET", "/api/v1/loans/{{loanId}}/repayments", 404,
    "does not disclose another customer's repayment schedule.",
    auth="other",
    checks=[("not found response", 'pm.expect(pm.response.json().detail).to.eql("Loan application not found");')], feature="Authorization")
add("TC-039", "Deny cross-customer loan cancellation", "POST", "/api/v1/loans/{{loanId}}/cancel", 404,
    "does not allow another customer to cancel the primary customer's loan.",
    auth="other",
    checks=[("not found response", 'pm.expect(pm.response.json().detail).to.eql("Loan application not found");')], feature="Authorization")
add("TC-040", "Get owned loan details", "GET", "/api/v1/loans/{{loanId}}", 200,
    "returns the loan for its owner with the captured ID and approved status.",
    checks=[("loan detail", 'const b=pm.response.json(); pm.expect(String(b.id)).to.eql(pm.environment.get("loanId")); pm.expect(b.status).to.eql("approved"); pm.expect(String(b.customer_id)).to.eql(pm.environment.get("customerId"));')], feature="Loan tracking")
add("TC-041", "Get repayment schedule", "GET", "/api/v1/loans/{{loanId}}/repayments", 200,
    "returns six ordered installments whose principal and interest sums reconcile to the loan.",
    checks=[("schedule and financial reconciliation", 'const rows=pm.response.json(); pm.expect(rows).to.be.an("array").with.lengthOf(6); pm.expect(rows.map(x=>x.installment_number)).to.eql([1,2,3,4,5,6]); const principal=rows.reduce((s,x)=>s+Number(x.principal_due),0); const interest=rows.reduce((s,x)=>s+Number(x.interest_due),0); pm.expect(Math.abs(principal-10000)).to.be.below(0.02); pm.expect(Math.abs(interest-Number(pm.environment.get("loanInterest")))).to.be.below(0.03);')], feature="Repayments")
add("TC-042", "List loans for owner", "GET", "/api/v1/loans", 200,
    "includes the created loan for the primary customer.",
    checks=[("owned loan list", 'const rows=pm.response.json(); pm.expect(rows).to.be.an("array"); pm.expect(rows.some(x=>String(x.id)===pm.environment.get("loanId"))).to.eql(true);')], feature="Loan tracking")
add("TC-043", "Return empty loan list for second customer", "GET", "/api/v1/loans", 200,
    "does not include loans belonging to the primary customer.",
    auth="other",
    checks=[("customer isolation", 'const rows=pm.response.json(); pm.expect(rows).to.be.an("array").that.is.empty;')], feature="Authorization")
add("TC-044", "Return 404 for unknown loan", "GET", "/api/v1/loans/999999999", 404,
    "returns Loan application not found.",
    checks=[("not found body", 'pm.expect(pm.response.json().detail).to.eql("Loan application not found");')], feature="Loan tracking")
add("TC-045", "Return 404 for unknown loan schedule", "GET", "/api/v1/loans/999999999/repayments", 404,
    "returns Loan application not found.",
    checks=[("not found body", 'pm.expect(pm.response.json().detail).to.eql("Loan application not found");')], feature="Repayments")
add("TC-046", "Cancel owned loan", "POST", "/api/v1/loans/{{loanId}}/cancel", 200,
    "changes the owned loan status to cancelled.",
    checks=[("cancelled loan body", 'const b=pm.response.json(); pm.expect(String(b.id)).to.eql(pm.environment.get("loanId")); pm.expect(b.status).to.eql("cancelled");')], feature="Cancellation")
add("TC-047", "Verify cancellation updates all installments", "GET", "/api/v1/loans/{{loanId}}/repayments", 200,
    "all six installments have cancelled status after loan cancellation.",
    checks=[("cancelled schedule", 'const rows=pm.response.json(); pm.expect(rows).to.have.lengthOf(6); pm.expect(rows.every(x=>x.status==="cancelled")).to.eql(true);')], feature="Cancellation")
add("TC-048", "Reject repeated cancellation", "POST", "/api/v1/loans/{{loanId}}/cancel", 409,
    "returns a conflict because the loan is no longer approved.",
    checks=[("conflict response", 'pm.expect(pm.response.json().detail).to.include("cannot be cancelled");')], feature="Cancellation")
add("TC-049", "Reject unauthenticated loan listing", "GET", "/api/v1/loans", 401,
    "denies loan listing without a bearer token.",
    auth="none",
    checks=[("unauthorized response", 'pm.expect(pm.response.json().detail).to.include("token");')], feature="Authorization")
add("TC-050", "Log out second customer and revoke its session", "POST", "/api/v1/auth/logout", 204,
    "revokes the second customer's refresh-token family and returns no content.",
    body={"refresh_token": "{{otherRefreshToken}}"}, auth="none",
    feature="Authentication")
add("TC-051", "Reject access token after logout", "GET", "/api/v1/auth/me", 401,
    "rejects the second customer's access token after server-side logout.",
    auth="other",
    checks=[("revoked session response", 'pm.expect(pm.response.json().detail).to.include("token");')],
    feature="Authentication")
add("TC-052", "Detect reuse of rotated refresh token", "POST", "/api/v1/auth/refresh", 401,
    "rejects the previous refresh token and revokes the primary customer's token family.",
    body={"refresh_token": "{{previousRefreshToken}}"}, auth="none",
    checks=[("reuse rejection", 'pm.expect(pm.response.json().detail).to.include("Invalid or expired");')],
    feature="Authentication")
add("TC-053", "Reject primary access token after refresh-token reuse", "GET", "/api/v1/auth/me", 401,
    "rejects the primary access token after refresh-token reuse revoked the family.",
    checks=[("revoked family response", 'pm.expect(pm.response.json().detail).to.include("token");')],
    feature="Authentication")

collection = {
    "info": {
        "_postman_id": "f70e9f74-c7a0-4fa9-9f57-ffb0ddbb0123",
        "name": "LoanFlow Phase 3 API QA",
        "description": "Manual and automated API verification for the fictional LoanFlow API. Run Newman only against an isolated database; the collection creates test customers and a loan.",
        "schema": "https://schema.getpostman.com/json/collection/v2.1.0/collection.json",
    },
    "variable": [
        {"key": "baseUrl", "value": "http://127.0.0.1:8002"},
        {"key": "password", "value": ""},
        {"key": "accessToken", "value": ""},
        {"key": "refreshToken", "value": ""},
        {"key": "previousRefreshToken", "value": ""},
        {"key": "otherRefreshToken", "value": ""},
        {"key": "customerId", "value": ""},
        {"key": "loanId", "value": ""},
    ],
    "auth": {
        "type": "bearer",
        "bearer": [{"key": "token", "value": "{{accessToken}}", "type": "string"}],
    },
    "event": [
        {
            "listen": "prerequest",
            "script": {
                "type": "text/javascript",
                "exec": [
                    'if (!pm.environment.get("email")) { const stamp = Date.now() + Math.floor(Math.random()*100000); pm.environment.set("email", "phase3.qa."+stamp+"@example.com"); pm.environment.set("otherEmail", "phase3.other."+stamp+"@example.com"); pm.environment.set("minorEmail", "phase3.minor."+stamp+"@example.com"); pm.environment.set("adult18Email", "phase3.adult18."+stamp+"@example.com"); pm.environment.set("password", "LoanFlowTest!"+stamp); }',
                ],
            },
        }
    ],
    "item": items,
}

environment = {
    "id": "6a41c6d3-83ea-4b30-879f-b6e8ac62f034",
    "name": "LoanFlow QA Local",
    "values": [
        {"key": "baseUrl", "value": "http://127.0.0.1:8002", "type": "default", "enabled": True},
        {"key": "email", "value": "", "type": "default", "enabled": True},
        {"key": "otherEmail", "value": "", "type": "default", "enabled": True},
        {"key": "minorEmail", "value": "", "type": "default", "enabled": True},
        {"key": "adult18Email", "value": "", "type": "default", "enabled": True},
        {"key": "password", "value": "", "type": "secret", "enabled": True},
        *[
            {"key": key, "value": "", "type": "secret" if "Token" in key else "default", "enabled": True}
            for key in ("accessToken", "refreshToken", "customerId", "loanId", "otherCustomerId",
                        "previousRefreshToken", "otherRefreshToken", "otherAccessToken", "minorAccessToken",
                        "adult18AccessToken", "loanEmi", "loanInterest")
        ],
    ],
    "_postman_variable_scope": "environment",
    "_postman_exported_at": "2026-12-10T00:00:00.000Z",
    "_postman_exported_using": "LoanFlow Phase 3 QA asset generator",
}

POSTMAN.mkdir(parents=True, exist_ok=True)
MANUAL.mkdir(parents=True, exist_ok=True)
(POSTMAN / "LoanFlow_Phase3.postman_collection.json").write_text(
    json.dumps(collection, indent=2) + "\n", encoding="utf-8"
)
(POSTMAN / "LoanFlow_QA.postman_environment.json").write_text(
    json.dumps(environment, indent=2) + "\n", encoding="utf-8"
)
manual_cases_path = MANUAL / "manual_test_cases.csv"
try:
    with manual_cases_path.open("x", newline="", encoding="utf-8-sig") as file:
        writer = csv.DictWriter(file, fieldnames=list(manual_cases[0]))
        writer.writeheader()
        writer.writerows(manual_cases)
except FileExistsError:
    print(f"Preserved existing manual test cases and execution results: {manual_cases_path}")

print(f"Generated {len(items)} Postman requests.")
