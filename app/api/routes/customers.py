from datetime import date

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.api.dependencies import get_current_customer
from app.db.session import get_db
from app.models.customer import Customer
from app.models.profile import CustomerProfile
from app.schemas.customer import KycResponse, ProfileResponse, ProfileUpdate

router = APIRouter(prefix="/customers", tags=["customers"])


@router.get("/me", response_model=ProfileResponse)
def get_profile(customer: Customer = Depends(get_current_customer)) -> CustomerProfile:
    if customer.profile is None:
        raise HTTPException(status_code=404, detail="Customer profile not found")
    return customer.profile


@router.patch("/me", response_model=ProfileResponse)
def update_profile(
    payload: ProfileUpdate,
    customer: Customer = Depends(get_current_customer),
    db: Session = Depends(get_db),
) -> CustomerProfile:
    profile = customer.profile
    if profile is None:
        raise HTTPException(status_code=404, detail="Customer profile not found")
    updates = payload.model_dump(exclude_unset=True)
    if not updates:
        raise HTTPException(status_code=422, detail="At least one profile field must be provided")
    if "date_of_birth" in updates and updates["date_of_birth"] >= date.today():
        raise HTTPException(status_code=422, detail="Date of birth must be in the past")
    for field, value in updates.items():
        setattr(profile, field, value)
    if any(field in updates for field in ("full_name", "date_of_birth", "phone", "address")):
        profile.kyc_status = "pending"
    db.commit()
    db.refresh(profile)
    return profile


@router.post("/me/kyc/verify", response_model=KycResponse)
def verify_mock_kyc(
    customer: Customer = Depends(get_current_customer),
    db: Session = Depends(get_db),
) -> KycResponse:
    profile = customer.profile
    if profile is None:
        raise HTTPException(status_code=404, detail="Customer profile not found")
    age = date.today().year - profile.date_of_birth.year
    age -= (date.today().month, date.today().day) < (profile.date_of_birth.month, profile.date_of_birth.day)
    if age < 18:
        profile.kyc_status = "rejected"
        db.commit()
        return KycResponse(status="rejected", message="Mock KYC requires the customer to be at least 18 years old")
    profile.kyc_status = "verified"
    db.commit()
    return KycResponse(status="verified", message="Mock KYC verification passed; no external service was contacted")
