from datetime import date
from decimal import Decimal

from sqlalchemy import Date, ForeignKey, Integer, Numeric, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base


class LoanApplication(Base):
    __tablename__ = "loan_applications"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    customer_id: Mapped[int] = mapped_column(ForeignKey("customers.id"), nullable=False, index=True)
    amount: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    tenure_months: Mapped[int] = mapped_column(Integer, nullable=False)
    annual_interest_rate: Mapped[Decimal] = mapped_column(Numeric(5, 2), nullable=False)
    emi: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    total_interest: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    total_payment: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    status: Mapped[str] = mapped_column(String(20), default="approved", nullable=False)
    applied_on: Mapped[date] = mapped_column(Date, default=date.today, nullable=False)

    customer: Mapped["Customer"] = relationship(back_populates="loan_applications")
    repayments: Mapped[list["RepaymentSchedule"]] = relationship(
        back_populates="loan_application", cascade="all, delete-orphan"
    )


class RepaymentSchedule(Base):
    __tablename__ = "repayment_schedules"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    loan_application_id: Mapped[int] = mapped_column(
        ForeignKey("loan_applications.id", ondelete="CASCADE"), nullable=False, index=True
    )
    installment_number: Mapped[int] = mapped_column(Integer, nullable=False)
    due_date: Mapped[date] = mapped_column(Date, nullable=False)
    principal_due: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    interest_due: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    total_due: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    status: Mapped[str] = mapped_column(String(20), default="pending", nullable=False)

    loan_application: Mapped["LoanApplication"] = relationship(back_populates="repayments")
