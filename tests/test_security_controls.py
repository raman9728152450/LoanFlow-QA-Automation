from datetime import datetime, timedelta, timezone

import jwt
import pytest
from fastapi.testclient import TestClient
from pydantic import SecretStr, ValidationError
from sqlalchemy import inspect, select
from sqlalchemy.dialects import postgresql
from sqlalchemy.dialects.postgresql import insert as postgresql_insert

from app.core.config import Settings, settings
from app.db.base import Base
from app.db.session import build_engine
from app.main import create_app
from app.models.customer import Customer
from app.models.security import AuthRateLimitBucket


def test_repeated_login_attempts_are_rate_limited(
    client: TestClient, customer_payload: dict
) -> None:
    assert client.post("/api/v1/auth/register", json=customer_payload).status_code == 201
    request = {
        "email": customer_payload["email"],
        "password": "Incorrect-Fictional-Password",
    }

    responses = [client.post("/api/v1/auth/login", json=request) for _ in range(11)]

    assert [response.status_code for response in responses[:10]] == [401] * 10
    assert responses[10].status_code == 429
    assert responses[10].headers["Retry-After"].isdigit()


def test_registration_attempts_are_rate_limited(
    client: TestClient, customer_payload: dict
) -> None:
    responses = [
        client.post(
            "/api/v1/auth/register",
            json={**customer_payload, "email": f"fictional-{index}@example.com"},
        )
        for index in range(6)
    ]

    assert [response.status_code for response in responses[:5]] == [201] * 5
    assert responses[5].status_code == 429
    assert responses[5].headers["Retry-After"].isdigit()


def test_login_rate_limit_persists_across_app_instances(
    monkeypatch: pytest.MonkeyPatch, tmp_path
) -> None:
    monkeypatch.setattr(settings, "login_attempts_per_minute", 1)
    database_url = f"sqlite:///{tmp_path / 'shared-rate-limit.db'}"
    payload = {
        "email": "fictional.missing@example.com",
        "password": "Fictional-Password-123",
    }

    with TestClient(create_app(database_url)) as first_app:
        first_response = first_app.post("/api/v1/auth/login", json=payload)
    with TestClient(create_app(database_url)) as second_app:
        second_response = second_app.post("/api/v1/auth/login", json=payload)

    assert first_response.status_code == 401
    assert second_response.status_code == 429
    assert second_response.headers["Retry-After"].isdigit()


def test_refresh_rotation_and_reuse_detection_revoke_token_family(
    client: TestClient, customer_payload: dict
) -> None:
    assert client.post("/api/v1/auth/register", json=customer_payload).status_code == 201
    login = client.post(
        "/api/v1/auth/login",
        json={
            "email": customer_payload["email"],
            "password": customer_payload["password"],
        },
    )
    original = login.json()

    rotated_response = client.post(
        "/api/v1/auth/refresh",
        json={"refresh_token": original["refresh_token"]},
    )
    assert rotated_response.status_code == 200
    rotated = rotated_response.json()
    assert rotated["refresh_token"] != original["refresh_token"]
    assert client.get(
        "/api/v1/auth/me",
        headers={"Authorization": f"Bearer {rotated['access_token']}"},
    ).status_code == 200

    reuse_response = client.post(
        "/api/v1/auth/refresh",
        json={"refresh_token": original["refresh_token"]},
    )
    assert reuse_response.status_code == 401
    assert client.get(
        "/api/v1/auth/me",
        headers={"Authorization": f"Bearer {rotated['access_token']}"},
    ).status_code == 401
    assert client.post(
        "/api/v1/auth/refresh",
        json={"refresh_token": rotated["refresh_token"]},
    ).status_code == 401


def test_logout_revokes_refresh_and_access_tokens(client: TestClient, customer_payload: dict) -> None:
    assert client.post("/api/v1/auth/register", json=customer_payload).status_code == 201
    login = client.post(
        "/api/v1/auth/login",
        json={
            "email": customer_payload["email"],
            "password": customer_payload["password"],
        },
    ).json()
    logout_payload = {"refresh_token": login["refresh_token"]}

    response = client.post("/api/v1/auth/logout", json=logout_payload)

    assert response.status_code == 204
    assert response.headers["Cache-Control"] == "no-store"
    assert client.get(
        "/api/v1/auth/me",
        headers={"Authorization": f"Bearer {login['access_token']}"},
    ).status_code == 401
    assert client.post("/api/v1/auth/refresh", json=logout_payload).status_code == 401
    assert client.post("/api/v1/auth/logout", json=logout_payload).status_code == 204


def test_additive_schema_migration_preserves_existing_customer(tmp_path) -> None:
    database_url = f"sqlite:///{tmp_path / 'legacy-loanflow.db'}"
    legacy_engine = build_engine(database_url)
    Base.metadata.create_all(bind=legacy_engine, tables=[Customer.__table__])
    with legacy_engine.begin() as connection:
        connection.execute(
            Customer.__table__.insert().values(
                email="fictional.legacy@example.com",
                password_hash="legacy-fictional-hash",
                is_active=True,
            )
        )
    legacy_engine.dispose()

    with TestClient(create_app(database_url)):
        pass

    migrated_engine = build_engine(database_url)
    try:
        table_names = set(inspect(migrated_engine).get_table_names())
        with migrated_engine.connect() as connection:
            preserved = connection.execute(
                select(Customer.email, Customer.password_hash)
            ).one()
            integrity = connection.exec_driver_sql("PRAGMA integrity_check").scalar_one()
    finally:
        migrated_engine.dispose()

    assert {"auth_rate_limit_buckets", "refresh_token_sessions"} <= table_names
    assert preserved == ("fictional.legacy@example.com", "legacy-fictional-hash")
    assert integrity == "ok"


def test_expired_access_token_is_rejected(client: TestClient) -> None:
    now = datetime.now(timezone.utc)
    token = jwt.encode(
        {
            "sub": "1",
            "type": "access",
            "iat": now - timedelta(minutes=2),
            "exp": now - timedelta(minutes=1),
            "iss": settings.jwt_issuer,
            "aud": settings.jwt_audience,
        },
        settings.jwt_secret_key.get_secret_value(),
        algorithm=settings.jwt_algorithm,
    )

    response = client.get(
        "/api/v1/auth/me",
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 401
    assert response.headers["WWW-Authenticate"] == "Bearer"


@pytest.mark.parametrize(
    ("claim", "invalid_value"),
    [("iss", "untrusted-api"), ("aud", "untrusted-client")],
)
def test_access_tokens_reject_untrusted_issuer_and_audience(
    client: TestClient, claim: str, invalid_value: str
) -> None:
    now = datetime.now(timezone.utc)
    claims = {
        "sub": "1",
        "type": "access",
        "iat": now,
        "exp": now + timedelta(minutes=5),
        "iss": settings.jwt_issuer,
        "aud": settings.jwt_audience,
    }
    claims[claim] = invalid_value
    token = jwt.encode(
        claims,
        settings.jwt_secret_key.get_secret_value(),
        algorithm=settings.jwt_algorithm,
    )

    response = client.get(
        "/api/v1/auth/me",
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 401
    assert response.headers["WWW-Authenticate"] == "Bearer"


def test_security_headers_and_cors_are_configured(client: TestClient) -> None:
    response = client.options(
        "/api/v1/auth/login",
        headers={
            "Origin": "http://localhost:5173",
            "Access-Control-Request-Method": "POST",
            "Access-Control-Request-Headers": "content-type",
        },
    )

    assert response.status_code == 200
    assert response.headers["Access-Control-Allow-Origin"] == "http://localhost:5173"
    assert response.headers["X-Content-Type-Options"] == "nosniff"
    assert response.headers["X-Frame-Options"] == "DENY"
    assert response.headers["Referrer-Policy"] == "no-referrer"
    assert response.headers["Permissions-Policy"] == "camera=(), microphone=(), geolocation=()"


def test_production_settings_require_explicit_jwt_secret(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.delenv("JWT_SECRET_KEY", raising=False)
    with pytest.raises(ValidationError, match="JWT_SECRET_KEY must be explicitly configured"):
        Settings(
            _env_file=None,
            app_environment="production",
        )


def test_rate_limit_hash_key_requires_minimum_length() -> None:
    with pytest.raises(ValidationError, match="RATE_LIMIT_HMAC_KEY must be at least 32 characters"):
        Settings(
            _env_file=None,
            rate_limit_hmac_key=SecretStr("too-short"),
        )


def test_app_env_variable_selects_ci_environment(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("APP_ENV", "ci")
    configured = Settings(
        _env_file=None,
        jwt_secret_key=SecretStr("fictional-ci-secret"),
    )

    assert configured.app_environment == "ci"


def test_cors_environment_value_accepts_json_and_csv_formats() -> None:
    configured_json = Settings(
        _env_file=None,
        cors_allowed_origins='["https://main.example.com","https://qa.example.com"]',
    )
    configured_csv = Settings(
        _env_file=None,
        cors_allowed_origins="https://main.example.com, https://qa.example.com",
    )

    assert configured_json.cors_allowed_origins == [
        "https://main.example.com",
        "https://qa.example.com",
    ]
    assert configured_csv.cors_allowed_origins == [
        "https://main.example.com",
        "https://qa.example.com",
    ]


@pytest.mark.parametrize(
    ("database_url", "expected_driver"),
    [
        ("postgres://fictional.example/loanflow", "psycopg"),
        ("postgresql://fictional.example/loanflow", "psycopg"),
    ],
)
def test_postgres_urls_use_psycopg_and_connection_pool_settings(
    database_url: str,
    expected_driver: str,
) -> None:
    engine = build_engine(database_url)
    try:
        assert engine.url.drivername == f"postgresql+{expected_driver}"
        assert engine.pool._pre_ping is True
    finally:
        engine.dispose()


def test_postgres_rate_limit_upsert_and_refresh_update_compile() -> None:
    table = AuthRateLimitBucket.__table__
    statement = postgresql_insert(table).values(
        action="login",
        client_hash="fictional-client-hash",
        bucket_start=1,
        attempts=1,
        last_attempt_at=1,
    ).on_conflict_do_update(
        index_elements=[
            AuthRateLimitBucket.action,
            AuthRateLimitBucket.client_hash,
            AuthRateLimitBucket.bucket_start,
        ],
        set_={
            "attempts": table.c.attempts + 1,
            "last_attempt_at": 1,
        },
    )

    compiled = statement.compile(dialect=postgresql.dialect())
    sql = str(compiled)

    assert "ON CONFLICT" in sql
    assert "auth_rate_limit_buckets" in sql


def test_cors_rejects_malformed_and_nonlocal_http_origins() -> None:
    with pytest.raises(ValidationError, match="Plain HTTP CORS origins are allowed only for localhost"):
        Settings(
            _env_file=None,
            app_environment="development",
            cors_allowed_origins=["http://localhost.attacker.example"],
        )

    with pytest.raises(ValidationError, match="explicit origins"):
        Settings(
            _env_file=None,
            app_environment="development",
            cors_allowed_origins=["https://loanflow.example/path"],
        )


def test_production_cors_requires_https() -> None:
    with pytest.raises(ValidationError, match="Production CORS origins must use HTTPS"):
        Settings(
            _env_file=None,
            app_environment="production",
            jwt_secret_key=SecretStr("fictional-production-secret-" * 2),
            cors_allowed_origins=["http://localhost:5173"],
        )


def test_auth_token_responses_are_not_cacheable(client: TestClient, customer_payload: dict) -> None:
    assert client.post("/api/v1/auth/register", json=customer_payload).status_code == 201
    response = client.post(
        "/api/v1/auth/login",
        json={
            "email": customer_payload["email"],
            "password": customer_payload["password"],
        },
    )

    assert response.status_code == 200
    assert response.headers["Cache-Control"] == "no-store"
    assert response.headers["Pragma"] == "no-cache"
