import json
from secrets import token_urlsafe
from typing import Literal
from urllib.parse import urlsplit

from pydantic import Field, SecretStr, field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "Loan Management API"
    api_v1_prefix: str = "/api/v1"
    database_url: str = "sqlite:///./loan_management.db"
    app_environment: Literal["development", "test", "ci", "production"] = Field(
        default="development",
        validation_alias="APP_ENV",
    )
    jwt_secret_key: SecretStr = SecretStr("")
    rate_limit_hmac_key: SecretStr = SecretStr("")
    jwt_algorithm: Literal["HS256"] = "HS256"
    jwt_issuer: str = "loanflow-api"
    jwt_audience: str = "loanflow-client"
    access_token_expire_minutes: int = Field(default=15, ge=1, le=60)
    refresh_token_expire_days: int = Field(default=7, ge=1, le=30)
    annual_interest_rate: float = 12.0
    login_attempts_per_minute: int = Field(default=10, ge=1, le=100)
    registration_attempts_per_hour: int = Field(default=5, ge=1, le=100)
    cors_allowed_origins: list[str] = Field(default_factory=list)

    @field_validator("cors_allowed_origins", mode="before")
    @classmethod
    def parse_cors_allowed_origins(cls, value):
        if value is None or value == "":
            return []
        if isinstance(value, str):
            stripped = value.strip()
            if stripped.startswith("["):
                try:
                    parsed = json.loads(stripped)
                except json.JSONDecodeError as exc:
                    raise ValueError(
                        "CORS_ALLOWED_ORIGINS must be a valid JSON list or comma-separated origins."
                    ) from exc
                if not isinstance(parsed, list):
                    raise ValueError("CORS_ALLOWED_ORIGINS must be a JSON list or comma-separated origins.")
                return parsed
            return [origin.strip() for origin in stripped.split(",") if origin.strip()]
        return value

    @model_validator(mode="after")
    def validate_security_configuration(self) -> "Settings":
        jwt_secret = self.jwt_secret_key.get_secret_value()
        rate_limit_key = self.rate_limit_hmac_key.get_secret_value()
        if rate_limit_key and len(rate_limit_key) < 32:
            raise ValueError("RATE_LIMIT_HMAC_KEY must be at least 32 characters when configured.")

        if not jwt_secret:
            if self.app_environment == "production":
                raise ValueError("JWT_SECRET_KEY must be explicitly configured in production.")
            self.jwt_secret_key = SecretStr(token_urlsafe(48))
            jwt_secret = self.jwt_secret_key.get_secret_value()

        if self.app_environment == "production":
            if len(jwt_secret) < 32 or jwt_secret.startswith("replace-this"):
                raise ValueError("JWT_SECRET_KEY must be a non-placeholder value of at least 32 characters.")
            if not self.cors_allowed_origins or "*" in self.cors_allowed_origins:
                raise ValueError("Production CORS must list explicit trusted origins; wildcards are not allowed.")

        for origin in self.cors_allowed_origins:
            try:
                parsed_origin = urlsplit(origin)
                hostname = parsed_origin.hostname
                parsed_origin.port
            except ValueError as exc:
                raise ValueError("CORS origins must be valid HTTP(S) origins.") from exc

            if (
                not hostname
                or parsed_origin.scheme not in {"http", "https"}
                or parsed_origin.username is not None
                or parsed_origin.password is not None
                or parsed_origin.path
                or parsed_origin.query
                or parsed_origin.fragment
                or "*" in origin
            ):
                raise ValueError("CORS origins must be explicit origins without paths or wildcards.")
            if self.app_environment == "production" and parsed_origin.scheme != "https":
                raise ValueError("Production CORS origins must use HTTPS.")
            if (
                parsed_origin.scheme == "http"
                and hostname.lower() not in {"localhost", "127.0.0.1", "::1"}
            ):
                raise ValueError("Plain HTTP CORS origins are allowed only for localhost.")
        return self

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        populate_by_name=True,
        extra="ignore",
    )


settings = Settings()
