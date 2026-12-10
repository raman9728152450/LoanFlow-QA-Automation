from datetime import date
from decimal import Decimal

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.dependencies import get_current_customer
from app.core.config import settings
from app.db.session import get_db
from app.models.customer import Customer
from app.models.loan import LoanApplication, RepaymentSchedule
from app.schemas.loan import EligibilityResponse, LoanRequest, LoanResponse, RepaymentResponse
from app.services.loans import build_repayment_schedule, calculate_emi

router = APIRouter(prefix="/loans", tags=["loans"])
MINIMUM_INCOME = Decimal("15000")
MINIMUM_AGE = 18


def _age(birth_date: date, today: date | None = None) -> int:
    today = today or date.today()
    return today.year - birth_date.year - (
        (today.month, today.day) < (birth_date.month, birth_date.day)
    )


def evaluate_eligibility(
    customer: Customer, payload: LoanRequest
) -> tuple[EligibilityResponse, Decimal, Decimal]:
    profile = customer.profile
    if profile is None:
        raise HTTPException(status_code=404, detail="Customer profile not found")
    reasons = []
    if profile.monthly_income < MINIMUM_INCOME:
        reasons.append(f"Monthly income must be at least INR {MINIMUM_INCOME:.2f}")
    if _age(profile.date_of_birth) < MINIMUM_AGE:
        reasons.append("Customer must be at least 18 years old")
    if profile.kyc_status != "verified":
        reasons.append("Mock KYC verification is required")
    annual_rate = Decimal(str(settings.annual_interest_rate))
    emi, total_interest, total_payment = calculate_emi(payload.amount, payload.tenure_months)
    result = EligibilityResponse(
        eligible=not reasons,
        reasons=reasons,
        amount=payload.amount,
        tenure_months=payload.tenure_months,
        annual_interest_rate=annual_rate,
        emi=emi,
        total_interest=total_interest,
        total_payment=total_payment,
        mock_kyc_status=profile.kyc_status,
    )
    return result, total_interest, total_payment


@router.post("/eligibility", response_model=EligibilityResponse)
def check_eligibility(
    payload: LoanRequest,
    customer: Customer = Depends(get_current_customer),
) -> EligibilityResponse:
    result, _, _ = evaluate_eligibility(customer, payload)
    return result


@router.post("", response_model=LoanResponse, status_code=status.HTTP_201_CREATED)
def apply_for_loan(
    payload: LoanRequest,
    customer: Customer = Depends(get_current_customer),
    db: Session = Depends(get_db),
) -> LoanApplication:
    result, total_interest, total_payment = evaluate_eligibility(customer, payload)
    if not result.eligible:
        raise HTTPException(status_code=422, detail={"message": "Customer is not eligible", "reasons": result.reasons})

    # Phase 1 uses a rules-only mock approval; no credit bureau or lender is contacted.
    application = LoanApplication(
        customer_id=customer.id,
        amount=payload.amount,
        tenure_months=payload.tenure_months,
        annual_interest_rate=result.annual_interest_rate,
        emi=result.emi,
        total_interest=total_interest,
        total_payment=total_payment,
        status="approved",
        applied_on=date.today(),
    )
    application.repayments = [
        RepaymentSchedule(**row)
        for row in build_repayment_schedule(
            payload.amount,
            payload.tenure_months,
            result.emi,
            result.annual_interest_rate,
            application.applied_on,
        )
    ]
    db.add(application)
    db.commit()
    db.refresh(application)
    return application


@router.get("", response_model=list[LoanResponse])
def list_loans(
    customer: Customer = Depends(get_current_customer),
    db: Session = Depends(get_db),
) -> list[LoanApplication]:
    return list(
        db.scalars(
            select(LoanApplication)
            .where(LoanApplication.customer_id == customer.id)
            .order_by(LoanApplication.id.desc())
        )
    )


@router.get("/{loan_id}", response_model=LoanResponse)
def get_loan(
    loan_id: int,
    customer: Customer = Depends(get_current_customer),
    db: Session = Depends(get_db),
) -> LoanApplication:
    loan = db.scalar(
        select(LoanApplication).where(
            LoanApplication.id == loan_id, LoanApplication.customer_id == customer.id
        )
    )
    if loan is None:
        raise HTTPException(status_code=404, detail="Loan application not found")
    return loan


@router.get("/{loan_id}/repayments", response_model=list[RepaymentResponse])
def get_repayment_schedule(
    loan_id: int,
    customer: Customer = Depends(get_current_customer),
    db: Session = Depends(get_db),
) -> list[RepaymentSchedule]:
    loan = db.scalar(
        select(LoanApplication).where(
            LoanApplication.id == loan_id, LoanApplication.customer_id == customer.id
        )
    )
    if loan is None:
        raise HTTPException(status_code=404, detail="Loan application not found")
    return list(
        db.scalars(
            select(RepaymentSchedule)
            .where(RepaymentSchedule.loan_application_id == loan_id)
            .order_by(RepaymentSchedule.installment_number)
        )
    )


@router.post("/{loan_id}/cancel", response_model=LoanResponse)
def cancel_loan(
    loan_id: int,
    customer: Customer = Depends(get_current_customer),
    db: Session = Depends(get_db),
) -> LoanApplication:
    loan = db.scalar(
        select(LoanApplication).where(
            LoanApplication.id == loan_id, LoanApplication.customer_id == customer.id
        )
    )
    if loan is None:
        raise HTTPException(status_code=404, detail="Loan application not found")
    if loan.status != "approved":
        raise HTTPException(status_code=409, detail=f"Loan cannot be cancelled from status '{loan.status}'")
    loan.status = "cancelled"
    for installment in loan.repayments:
        installment.status = "cancelled"
    db.commit()
    db.refresh(loan)
    return loan
