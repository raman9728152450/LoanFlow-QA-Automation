from fastapi.testclient import TestClient


def test_registration_login_and_profile_access(client: TestClient, customer_payload: dict) -> None:
    registered = client.post("/api/v1/auth/register", json=customer_payload)
    assert registered.status_code == 201
    assert registered.json()["email"] == customer_payload["email"]
    assert "password_hash" not in registered.json()

    duplicate = client.post("/api/v1/auth/register", json=customer_payload)
    assert duplicate.status_code == 409

    login = client.post(
        "/api/v1/auth/login",
        json={
            "email": customer_payload["email"],
            "password": customer_payload["password"],
        },
    )
    assert login.status_code == 200
    tokens = login.json()
    assert tokens["access_token"] and tokens["refresh_token"]

    profile = client.get("/api/v1/customers/me", headers={"Authorization": f"Bearer {tokens['access_token']}"})
    assert profile.status_code == 200
    assert profile.json()["kyc_status"] == "pending"


def test_authentication_refresh_profile_update_and_kyc(
    client: TestClient, customer_payload: dict, authenticated_headers: dict[str, str]
) -> None:
    assert client.get("/api/v1/customers/me").status_code == 401
    assert client.patch("/api/v1/customers/me", json={"address": "456 Fictional Avenue"}, headers=authenticated_headers).json()["address"] == "456 Fictional Avenue"

    auth = client.post(
        "/api/v1/auth/login",
        json={
            "email": customer_payload["email"],
            "password": customer_payload["password"],
        },
    ).json()
    refreshed = client.post("/api/v1/auth/refresh", json={"refresh_token": auth["refresh_token"]})
    assert refreshed.status_code == 200
    assert client.post("/api/v1/auth/refresh", json={"refresh_token": auth["access_token"]}).status_code == 401

    kyc = client.post("/api/v1/customers/me/kyc/verify", headers=authenticated_headers)
    assert kyc.status_code == 200
    assert kyc.json()["status"] == "verified"


def test_profile_validation_and_bad_login(client: TestClient, customer_payload: dict) -> None:
    invalid = {**customer_payload, "monthly_income": "-10"}
    assert client.post("/api/v1/auth/register", json=invalid).status_code == 422
    assert client.post(
        "/api/v1/auth/login",
        json={
            "email": "nobody@example.com",
            "password": "incorrect",
        },
    ).status_code == 401


def test_profile_cannot_be_cleared_to_null(
    client: TestClient, authenticated_headers: dict[str, str]
) -> None:
    response = client.patch(
        "/api/v1/customers/me",
        json={"monthly_income": None},
        headers=authenticated_headers,
    )
    assert response.status_code == 422
