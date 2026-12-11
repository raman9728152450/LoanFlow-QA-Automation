from contextlib import asynccontextmanager
from collections.abc import AsyncIterator

from fastapi import FastAPI, Request, Response
from fastapi.middleware.cors import CORSMiddleware

from app.api.routes import auth, customers, health, loans
from app.core.config import settings
from app.db.base import Base
from app.db.session import build_engine, create_session_factory
from app.models import Customer, CustomerProfile, LoanApplication, RepaymentSchedule
from app.services.rate_limit import PersistentRateLimiter


def create_app(database_url: str | None = None) -> FastAPI:
    engine = build_engine(database_url or settings.database_url)
    session_factory = create_session_factory(engine)

    @asynccontextmanager
    async def lifespan(_: FastAPI) -> AsyncIterator[None]:
        Base.metadata.create_all(bind=engine)
        yield
        engine.dispose()

    app = FastAPI(
        title=settings.app_name,
        description=(
            "Fictional loan-management API. Authentication uses persistent rate limits and JWT sessions. "
            "Approval and KYC are local simulations; "
            "no banking, payment, OTP, credit-bureau, or external KYC service is used."
        ),
        version="1.0.0",
        lifespan=lifespan,
    )
    app.state.session_factory = session_factory
    app.state.rate_limiter = PersistentRateLimiter(
        settings.rate_limit_hmac_key.get_secret_value()
        or settings.jwt_secret_key.get_secret_value()
    )
    app.state.settings = settings
    if settings.cors_allowed_origins:
        app.add_middleware(
            CORSMiddleware,
            allow_origins=settings.cors_allowed_origins,
            allow_credentials=False,
            allow_methods=["GET", "POST", "PATCH", "OPTIONS"],
            allow_headers=["Authorization", "Content-Type"],
            max_age=600,
        )

    @app.middleware("http")
    async def add_security_headers(request: Request, call_next) -> Response:
        response = await call_next(request)
        response.headers.setdefault("X-Content-Type-Options", "nosniff")
        response.headers.setdefault("X-Frame-Options", "DENY")
        response.headers.setdefault("Referrer-Policy", "no-referrer")
        response.headers.setdefault("Permissions-Policy", "camera=(), microphone=(), geolocation=()")
        if settings.app_environment == "production":
            response.headers.setdefault(
                "Strict-Transport-Security", "max-age=31536000; includeSubDomains"
            )
        return response

    app.include_router(health.router)
    for router in (auth.router, customers.router, loans.router):
        app.include_router(router, prefix=settings.api_v1_prefix)
    return app


app = create_app()
