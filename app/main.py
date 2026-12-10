from contextlib import asynccontextmanager
from collections.abc import AsyncIterator

from fastapi import FastAPI

from app.api.routes import auth, customers, health, loans
from app.core.config import settings
from app.db.base import Base
from app.db.session import build_engine, create_session_factory
from app.models import Customer, CustomerProfile, LoanApplication, RepaymentSchedule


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
            "Phase 1 fictional loan-management API. Approval and KYC are local simulations; "
            "no banking, payment, OTP, credit-bureau, or external KYC service is used."
        ),
        version="1.0.0",
        lifespan=lifespan,
    )
    app.state.session_factory = session_factory
    app.include_router(health.router)
    for router in (auth.router, customers.router, loans.router):
        app.include_router(router, prefix=settings.api_v1_prefix)
    return app


app = create_app()
