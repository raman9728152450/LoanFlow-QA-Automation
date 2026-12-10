from datetime import date
from decimal import Decimal

from app.services.loans import build_repayment_schedule, calculate_emi


def test_emi_calculation_returns_12_percent_amortized_payment() -> None:
    emi, interest, total_payment = calculate_emi(Decimal("100000.00"), 12)
    assert emi == Decimal("8884.88")
    assert interest == Decimal("6618.56")
    assert total_payment == Decimal("106618.56")


def test_repayment_schedule_reconciles_principal_and_month_end_dates() -> None:
    rows = build_repayment_schedule(
        Decimal("10000.00"),
        6,
        Decimal("1725.48"),
        Decimal("12.0"),
        date(2026, 1, 31),
    )
    assert len(rows) == 6
    assert rows[0]["due_date"] == date(2026, 2, 28)
    assert sum(row["principal_due"] for row in rows) == Decimal("10000.00")
    assert rows[-1]["due_date"] == date(2026, 7, 31)
    assert sum(row["interest_due"] for row in rows) == Decimal("352.88")
