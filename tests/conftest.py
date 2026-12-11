import os

os.environ.update(
    {
        "APP_ENV": "test",
        "JWT_SECRET_KEY": "test-only-signing-key-not-for-any-deployment",
    }
)

from collections.abc import Iterator

import pytest
from fastapi.testclient import TestClient

from app.core.config import settings
from app.main import create_app


@pytest.fixture
def client(tmp_path, monkeypatch) -> Iterator[TestClient]:
    monkeypatch.setattr(settings, "cors_allowed_origins", ["http://localhost:5173"])
    app = create_app(f"sqlite:///{tmp_path / 'test.db'}")
    with TestClient(app) as test_client:
        yield test_client


@pytest.fixture
def customer_payload() -> dict:
    return {
        "email": "fictional.customer@example.com",
        "password": "Phase1-Secure-Password",
        "full_name": "Asha Fictional",
        "date_of_birth": "1990-04-15",
        "phone": "+919876543210",
        "address": "123 Example Road, Fictional City",
        "monthly_income": "50000.00",
    }


@pytest.fixture
def authenticated_headers(client: TestClient, customer_payload: dict) -> dict[str, str]:
    response = client.post("/api/v1/auth/register", json=customer_payload)
    assert response.status_code == 201
    login = client.post(
        "/api/v1/auth/login",
        json={
            "email": customer_payload["email"],
            "password": customer_payload["password"],
        },
    )
    assert login.status_code == 200
    return {"Authorization": f"Bearer {login.json()['access_token']}"}
