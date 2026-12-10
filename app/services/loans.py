import calendar
from datetime import date
from decimal import Decimal, ROUND_HALF_UP

from app.core.config import settings


CENT = Decimal("0.01")
ZERO = Decimal("0.00")


def money(value: Decimal) -> Decimal:
    return value.quantize(CENT, rounding=ROUND_HALF_UP)


def calculate_emi(principal: Decimal, tenure_months: int) -> tuple[Decimal, Decimal, Decimal]:
    annual_rate = Decimal(str(settings.annual_interest_rate))
    monthly_rate = annual_rate / Decimal("1200")
    factor = (Decimal("1") + monthly_rate) ** tenure_months
    raw_emi = principal * monthly_rate * factor / (factor - Decimal("1"))
    emi = money(raw_emi)
    total_payment = money(emi * tenure_months)
    total_interest = money(total_payment - principal)
    return emi, total_interest, total_payment


def _add_months(day: date, months: int) -> date:
    month_index = day.month - 1 + months
    year = day.year + month_index // 12
    month = month_index % 12 + 1
    return date(year, month, min(day.day, calendar.monthrange(year, month)[1]))


def build_repayment_schedule(
    principal: Decimal, tenure_months: int, emi: Decimal, annual_rate_percent: Decimal, start_date: date
) -> list[dict]:
    monthly_rate = annual_rate_percent / Decimal("1200")
    balance = principal
    rows = []
    target_total_interest = money(emi * tenure_months - principal)
    accrued_interest = ZERO
    for installment in range(1, tenure_months + 1):
        if installment == tenure_months:
            interest = money(target_total_interest - accrued_interest)
        else:
            interest = money(balance * monthly_rate)
            accrued_interest += interest
        principal_due = balance if installment == tenure_months else money(emi - interest)
        total_due = money(principal_due + interest)
        balance = money(balance - principal_due)
        rows.append(
            {
                "installment_number": installment,
                "due_date": _add_months(start_date, installment),
                "principal_due": principal_due,
                "interest_due": interest,
                "total_due": total_due,
                "status": "pending",
            }
        )
    return rows
