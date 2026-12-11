from datetime import date

from fastapi import APIRouter, Depends, HTTPException, Request, Response, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.api.dependencies import get_current_customer
from app.core.config import settings
from app.db.session import get_db
from app.models.customer import Customer
from app.models.profile import CustomerProfile
from app.schemas.auth import (
    CustomerResponse,
    LoginRequest,
    LogoutRequest,
    RefreshRequest,
    RegisterRequest,
    TokenResponse,
)
from app.services.rate_limit import PersistentRateLimiter
from app.services.security import hash_password, password_hasher, verify_password
from app.services.sessions import (
    InvalidRefreshToken,
    issue_token_pair,
    revoke_refresh_token_family,
    rotate_refresh_token,
)


router = APIRouter(prefix="/auth", tags=["authentication"])
_DUMMY_PASSWORD_HASH = password_hasher.hash("not-a-real-customer-password")


def _enforce_rate_limit(request: Request, db: Session, action: str) -> None:
    client_host = request.client.host if request.client else "unknown"
    if action == "login":
        limit = settings.login_attempts_per_minute
        window_seconds = 60
    else:
        limit = settings.registration_attempts_per_hour
        window_seconds = 60 * 60

    rate_limiter: PersistentRateLimiter = request.app.state.rate_limiter
    retry_after = rate_limiter.check(
        db,
        action,
        client_host,
        limit,
        window_seconds,
    )
    if retry_after is not None:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Too many authentication attempts. Try again later.",
            headers={"Retry-After": str(retry_after)},
        )


def _disable_token_caching(response: Response) -> None:
    response.headers["Cache-Control"] = "no-store"
    response.headers["Pragma"] = "no-cache"


@router.post("/register", response_model=CustomerResponse, status_code=status.HTTP_201_CREATED)
def register(
    payload: RegisterRequest,
    request: Request,
    db: Session = Depends(get_db),
) -> Customer:
    _enforce_rate_limit(request, db, "registration")
    if payload.date_of_birth >= date.today():
        raise HTTPException(status_code=422, detail="Date of birth must be in the past")
    customer = Customer(email=payload.email.lower(), password_hash=hash_password(payload.password))
    customer.profile = CustomerProfile(
        full_name=payload.full_name,
        date_of_birth=payload.date_of_birth,
        phone=payload.phone,
        address=payload.address,
        monthly_income=payload.monthly_income,
        kyc_status="pending",
    )
    db.add(customer)
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(status_code=409, detail="An account with this email already exists") from exc
    db.refresh(customer)
    return customer


@router.post("/login", response_model=TokenResponse)
def login(
    payload: LoginRequest,
    request: Request,
    response: Response,
    db: Session = Depends(get_db),
) -> TokenResponse:
    _enforce_rate_limit(request, db, "login")
    customer = db.scalar(select(Customer).where(Customer.email == payload.email.lower()))
    stored_hash = customer.password_hash if customer is not None else _DUMMY_PASSWORD_HASH
    password_is_valid = verify_password(payload.password, stored_hash)
    if customer is None or not password_is_valid:
        raise HTTPException(status_code=401, detail="Incorrect email or password")
    if not customer.is_active:
        raise HTTPException(status_code=403, detail="Customer account is inactive")
    _disable_token_caching(response)
    return issue_token_pair(db, customer.id)


@router.post("/refresh", response_model=TokenResponse)
def refresh_tokens(
    payload: RefreshRequest,
    response: Response,
    db: Session = Depends(get_db),
) -> TokenResponse:
    try:
        tokens = rotate_refresh_token(db, payload.refresh_token)
    except InvalidRefreshToken as exc:
        raise HTTPException(status_code=401, detail="Invalid or expired refresh token") from exc
    _disable_token_caching(response)
    return tokens


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
def logout(
    payload: LogoutRequest,
    db: Session = Depends(get_db),
) -> Response:
    try:
        revoke_refresh_token_family(db, payload.refresh_token)
    except InvalidRefreshToken as exc:
        raise HTTPException(
            status_code=401,
            detail="Invalid or expired refresh token",
        ) from exc
    response = Response(status_code=status.HTTP_204_NO_CONTENT)
    _disable_token_caching(response)
    return response


@router.get("/me", response_model=CustomerResponse)
def get_current_account(customer: Customer = Depends(get_current_customer)) -> Customer:
    return customer
