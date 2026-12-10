from datetime import date
from decimal import Decimal
from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field, StringConstraints
from pydantic import model_validator


Name = Annotated[str, StringConstraints(strip_whitespace=True, min_length=2, max_length=150)]
Phone = Annotated[str, StringConstraints(pattern=r"^\+?[0-9][0-9\- ]{7,18}$")]


class ProfileCreate(BaseModel):
    full_name: Name
    date_of_birth: date
    phone: Phone
    address: Annotated[str, StringConstraints(strip_whitespace=True, min_length=5, max_length=500)]
    monthly_income: Annotated[Decimal, Field(gt=0, max_digits=12, decimal_places=2)]


class ProfileUpdate(BaseModel):
    full_name: Name | None = None
    date_of_birth: date | None = None
    phone: Phone | None = None
    address: Annotated[str, StringConstraints(strip_whitespace=True, min_length=5, max_length=500)] | None = None
    monthly_income: Annotated[Decimal, Field(gt=0, max_digits=12, decimal_places=2)] | None = None

    @model_validator(mode="after")
    def reject_explicit_nulls(self) -> "ProfileUpdate":
        if any(getattr(self, field) is None for field in self.model_fields_set):
            raise ValueError("Profile fields cannot be null")
        return self


class ProfileResponse(BaseModel):
    id: int
    customer_id: int
    full_name: str
    date_of_birth: date
    phone: str
    address: str
    monthly_income: Decimal
    kyc_status: str

    model_config = ConfigDict(from_attributes=True)


class KycResponse(BaseModel):
    status: str
    message: str
