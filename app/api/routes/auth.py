from datetime import date

from fastapi import APIRouter, Depends, HTTPException, status
import jwt
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.api.dependencies import get_current_customer
from app.db.session import get_db
from app.models.customer import Customer
from app.models.profile import CustomerProfile
from app.schemas.auth import CustomerResponse, LoginRequest, RefreshRequest, RegisterRequest, TokenResponse
from app.services.security import create_token, decode_token, hash_password, verify_password

router = APIRouter(prefix="/auth", tags=["authentication"])


@router.post("/register", response_model=CustomerResponse, status_code=status.HTTP_201_CREATED)
def register(payload: RegisterRequest, db: Session = Depends(get_db)) -> Customer:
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
def login(payload: LoginRequest, db: Session = Depends(get_db)) -> TokenResponse:
    customer = db.scalar(select(Customer).where(Customer.email == payload.email.lower()))
    if customer is None or not verify_password(payload.password, customer.password_hash):
        raise HTTPException(status_code=401, detail="Incorrect email or password")
    if not customer.is_active:
        raise HTTPException(status_code=403, detail="Customer account is inactive")
    return TokenResponse(
        access_token=create_token(str(customer.id), "access"),
        refresh_token=create_token(str(customer.id), "refresh"),
    )


@router.post("/refresh", response_model=TokenResponse)
def refresh_tokens(payload: RefreshRequest, db: Session = Depends(get_db)) -> TokenResponse:
    try:
        decoded = decode_token(payload.refresh_token)
        if decoded.get("type") != "refresh" or not decoded.get("sub"):
            raise ValueError("Invalid token type")
        customer_id = int(decoded["sub"])
    except (jwt.InvalidTokenError, ValueError, TypeError) as exc:
        raise HTTPException(status_code=401, detail="Invalid or expired refresh token") from exc
    customer = db.get(Customer, customer_id)
    if customer is None or not customer.is_active:
        raise HTTPException(status_code=401, detail="Invalid or expired refresh token")
    return TokenResponse(
        access_token=create_token(str(customer.id), "access"),
        refresh_token=create_token(str(customer.id), "refresh"),
    )


@router.get("/me", response_model=CustomerResponse)
def get_current_account(customer: Customer = Depends(get_current_customer)) -> Customer:
    return customer
