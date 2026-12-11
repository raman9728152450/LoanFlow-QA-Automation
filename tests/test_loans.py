from fastapi.testclient import TestClient
from decimal import Decimal


def test_eligibility_application_schedule_and_cancellation(
    client: TestClient, authenticated_headers: dict[str, str]
) -> None:
    kyc = client.post("/api/v1/customers/me/kyc/verify", headers=authenticated_headers)
    assert kyc.json()["status"] == "verified"

    request = {"amount": "100000.00", "tenure_months": 12}
    eligibility = client.post("/api/v1/loans/eligibility", json=request, headers=authenticated_headers)
    assert eligibility.status_code == 200
    assert eligibility.json()["eligible"] is True
    assert eligibility.json()["emi"] == "8884.88"

    application = client.post("/api/v1/loans", json=request, headers=authenticated_headers)
    assert application.status_code == 201
    loan = application.json()
    assert loan["status"] == "approved"

    schedule = client.get(f"/api/v1/loans/{loan['id']}/repayments", headers=authenticated_headers)
    assert schedule.status_code == 200
    assert len(schedule.json()) == 12
    assert sum(Decimal(row["principal_due"]) for row in schedule.json()) == Decimal("100000.00")
    assert sum(Decimal(row["interest_due"]) for row in schedule.json()) == Decimal(loan["total_interest"])
    assert sum(Decimal(row["total_due"]) for row in schedule.json()) == Decimal(loan["total_payment"])

    assert client.get(f"/api/v1/loans/{loan['id']}", headers=authenticated_headers).status_code == 200
    assert len(client.get("/api/v1/loans", headers=authenticated_headers).json()) == 1
    cancelled = client.post(f"/api/v1/loans/{loan['id']}/cancel", headers=authenticated_headers)
    assert cancelled.status_code == 200
    assert cancelled.json()["status"] == "cancelled"
    cancelled_schedule = client.get(
        f"/api/v1/loans/{loan['id']}/repayments", headers=authenticated_headers
    )
    assert {row["status"] for row in cancelled_schedule.json()} == {"cancelled"}
    assert client.post(f"/api/v1/loans/{loan['id']}/cancel", headers=authenticated_headers).status_code == 409


def test_loan_validation_eligibility_and_customer_isolation(
    client: TestClient, authenticated_headers: dict[str, str], customer_payload: dict
) -> None:
    assert client.post(
        "/api/v1/loans/eligibility",
        json={"amount": "9999", "tenure_months": 12},
        headers=authenticated_headers,
    ).status_code == 422
    ineligible = client.post(
        "/api/v1/loans/eligibility",
        json={"amount": "10000", "tenure_months": 6},
        headers=authenticated_headers,
    )
    assert ineligible.status_code == 200
    assert ineligible.json()["eligible"] is False
    assert "Mock KYC verification is required" in ineligible.json()["reasons"]
    assert client.post(
        "/api/v1/loans",
        json={"amount": "10000", "tenure_months": 6},
        headers=authenticated_headers,
    ).status_code == 422

    client.post("/api/v1/customers/me/kyc/verify", headers=authenticated_headers)
    created = client.post(
        "/api/v1/loans",
        json={"amount": "10000", "tenure_months": 6},
        headers=authenticated_headers,
    )
    assert created.status_code == 201

    other_payload = {**customer_payload, "email": "other.fictional@example.com"}
    client.post("/api/v1/auth/register", json=other_payload)
    login = client.post(
        "/api/v1/auth/login",
        json={
            "email": other_payload["email"],
            "password": other_payload["password"],
        },
    ).json()
    other_headers = {"Authorization": f"Bearer {login['access_token']}"}
    assert client.get(f"/api/v1/loans/{created.json()['id']}", headers=other_headers).status_code == 404
    assert client.get(
        f"/api/v1/loans/{created.json()['id']}/repayments", headers=other_headers
    ).status_code == 404


def test_eligibility_enforces_income_and_minimum_age(
    client: TestClient, authenticated_headers: dict[str, str]
) -> None:
    client.patch(
        "/api/v1/customers/me",
        json={"monthly_income": "14999.99"},
        headers=authenticated_headers,
    )
    client.post("/api/v1/customers/me/kyc/verify", headers=authenticated_headers)
    request = {"amount": "10000", "tenure_months": 6}
    low_income = client.post("/api/v1/loans/eligibility", json=request, headers=authenticated_headers)
    assert "Monthly income must be at least INR 15000.00" in low_income.json()["reasons"]

    client.patch(
        "/api/v1/customers/me",
        json={"date_of_birth": "2010-01-01", "monthly_income": "50000"},
        headers=authenticated_headers,
    )
    kyc = client.post("/api/v1/customers/me/kyc/verify", headers=authenticated_headers)
    assert kyc.json()["status"] == "rejected"
    underage = client.post("/api/v1/loans/eligibility", json=request, headers=authenticated_headers)
    assert "Customer must be at least 18 years old" in underage.json()["reasons"]


def test_health_and_openapi(client: TestClient) -> None:
    assert client.get("/health").json() == {"status": "ok"}
    spec = client.get("/openapi.json").json()
    assert "/api/v1/loans/eligibility" in spec["paths"]
