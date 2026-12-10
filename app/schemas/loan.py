from datetime import date
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field


class LoanRequest(BaseModel):
    amount: Decimal = Field(ge=Decimal("10000"), le=Decimal("500000"), max_digits=12, decimal_places=2)
    tenure_months: int = Field(ge=6, le=60)


class EligibilityResponse(BaseModel):
    eligible: bool
    reasons: list[str]
    amount: Decimal
    tenure_months: int
    annual_interest_rate: Decimal
    emi: Decimal
    total_interest: Decimal
    total_payment: Decimal
    mock_kyc_status: str


class LoanResponse(BaseModel):
    id: int
    customer_id: int
    amount: Decimal
    tenure_months: int
    annual_interest_rate: Decimal
    emi: Decimal
    total_interest: Decimal
    total_payment: Decimal
    status: str
    applied_on: date

    model_config = ConfigDict(from_attributes=True)


class RepaymentResponse(BaseModel):
    installment_number: int
    due_date: date
    principal_due: Decimal
    interest_due: Decimal
    total_due: Decimal
    status: str

    model_config = ConfigDict(from_attributes=True)
