import argparse
import csv
import json
import sqlite3
from pathlib import Path


def load_environment(path: Path) -> dict[str, str]:
    data = json.loads(path.read_text(encoding="utf-8"))
    return {entry["key"]: str(entry.get("value", "")) for entry in data.get("values", [])}


def write_csv(path: Path, fields: list[str], rows: list[dict]) -> None:
    with path.open("w", newline="", encoding="utf-8-sig") as file:
        writer = csv.DictWriter(file, fieldnames=fields, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)


def check(condition: bool, label: str, details: str) -> dict:
    return {"Check": label, "Status": "PASS" if condition else "FAIL", "Details": details}


def database_checks(database: Path, env: dict[str, str]) -> list[dict]:
    connection = sqlite3.connect(f"file:{database}?mode=ro", uri=True)
    connection.row_factory = sqlite3.Row
    try:
        integrity = connection.execute("PRAGMA integrity_check").fetchone()[0]
        foreign_keys = connection.execute("PRAGMA foreign_key_check").fetchall()
        rows: list[dict] = [
            check(integrity == "ok", "SQLite integrity", integrity),
            check(not foreign_keys, "Foreign key consistency", f"violations={len(foreign_keys)}"),
        ]
        primary = connection.execute(
            "SELECT c.id, p.kyc_status FROM customers c "
            "JOIN customer_profiles p ON p.customer_id=c.id WHERE c.email=?",
            (env.get("email", ""),),
        ).fetchone()
        other = connection.execute(
            "SELECT c.id FROM customers c JOIN customer_profiles p ON p.customer_id=c.id "
            "WHERE c.email=?",
            (env.get("otherEmail", ""),),
        ).fetchone()
        adult = connection.execute(
            "SELECT p.kyc_status FROM customers c JOIN customer_profiles p ON p.customer_id=c.id "
            "WHERE c.email=?",
            (env.get("adult18Email", ""),),
        ).fetchone()
        minor = connection.execute(
            "SELECT p.kyc_status FROM customers c JOIN customer_profiles p ON p.customer_id=c.id "
            "WHERE c.email=?",
            (env.get("minorEmail", ""),),
        ).fetchone()
        rows.extend(
            [
                check(primary is not None, "Primary customer/profile relation", f"email={env.get('email', '')}; found={primary is not None}"),
                check(primary is not None and primary["kyc_status"] == "verified", "Primary KYC persistence", f"status={primary['kyc_status'] if primary else 'missing'}"),
                check(other is not None, "Second customer/profile relation", f"email={env.get('otherEmail', '')}; found={other is not None}"),
                check(adult is not None and adult["kyc_status"] == "verified", "18-year-old KYC persistence", f"status={adult['kyc_status'] if adult else 'missing'}"),
                check(minor is not None and minor["kyc_status"] == "rejected", "Underage KYC persistence", f"status={minor['kyc_status'] if minor else 'missing'}"),
            ]
        )

        loan_id = env.get("loanId", "")
        loan = None
        if loan_id.isdigit():
            loan = connection.execute(
                "SELECT id, customer_id, amount, tenure_months, total_interest, status "
                "FROM loan_applications WHERE id=?",
                (int(loan_id),),
            ).fetchone()
        rows.append(check(loan is not None, "Loan record persistence", f"loan_id={loan_id}; found={loan is not None}"))
        if loan:
            owner_matches = primary is not None and loan["customer_id"] == primary["id"]
            rows.append(check(owner_matches, "Loan owner consistency", f"loan_customer_id={loan['customer_id']}; primary_customer_id={primary['id'] if primary else 'missing'}"))
            rows.append(check(loan["status"] == "cancelled", "Loan cancellation persistence", f"status={loan['status']}"))
            schedule = connection.execute(
                "SELECT installment_number, principal_due, interest_due, status "
                "FROM repayment_schedules WHERE loan_application_id=? ORDER BY installment_number",
                (int(loan_id),),
            ).fetchall()
            rows.append(check(len(schedule) == loan["tenure_months"], "Repayment row count", f"rows={len(schedule)}; tenure={loan['tenure_months']}"))
            principal_sum = sum(float(item["principal_due"]) for item in schedule)
            interest_sum = sum(float(item["interest_due"]) for item in schedule)
            rows.append(check(abs(principal_sum - float(loan["amount"])) < 0.02, "Repayment principal reconciliation", f"sum={principal_sum:.2f}; loan_amount={float(loan['amount']):.2f}"))
            rows.append(check(abs(interest_sum - float(loan["total_interest"])) < 0.03, "Repayment interest reconciliation", f"sum={interest_sum:.2f}; loan_interest={float(loan['total_interest']):.2f}"))
            statuses = sorted({item["status"] for item in schedule})
            rows.append(check(statuses == ["cancelled"], "Repayment cancellation persistence", f"statuses={statuses}"))
        if other:
            other_loan_count = connection.execute(
                "SELECT COUNT(*) FROM loan_applications WHERE customer_id=?",
                (other["id"],),
            ).fetchone()[0]
            rows.append(check(other_loan_count == 0, "Customer loan isolation", f"second_customer_loan_count={other_loan_count}"))
        return rows
    finally:
        connection.close()


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--newman-json", type=Path, required=True)
    parser.add_argument("--environment", type=Path, required=True)
    parser.add_argument("--database", type=Path, required=True)
    parser.add_argument("--manual-cases", type=Path, required=True)
    parser.add_argument("--output-dir", type=Path, required=True)
    args = parser.parse_args()
    args.output_dir.mkdir(parents=True, exist_ok=True)

    report = json.loads(args.newman_json.read_text(encoding="utf-8"))
    env = load_environment(args.environment)
    execution_rows = []
    bug_rows = []
    request_count = len(report.get("run", {}).get("executions", []))
    for execution in report.get("run", {}).get("executions", []):
        name = execution.get("item", {}).get("name", "")
        case_id = name.split("]", 1)[0].lstrip("[") if name.startswith("[") else ""
        response = execution.get("response") or {}
        status_code = response.get("code", "")
        for result in execution.get("assertions", []):
            error = result.get("error")
            status = "FAIL" if error else ("SKIP" if result.get("skipped") else "PASS")
            actual = str(error.get("message", error)) if error else f"HTTP {status_code}"
            row = {
                "Test Case ID": case_id,
                "Request": name,
                "Assertion": result.get("assertion", ""),
                "Status": status,
                "HTTP Status": status_code,
                "Actual Result": actual,
            }
            execution_rows.append(row)
            if status == "FAIL":
                bug_rows.append(
                    {
                        "Bug ID": f"TRIAGE-{len(bug_rows) + 1:03d}",
                        "Severity": "Needs triage",
                        "Title": f"Assertion failed: {result.get('assertion', '')}",
                        "Test Case ID": case_id,
                        "Observed Result": actual,
                        "Expected Result": "See the matching manual test case and Postman assertion.",
                        "Status": "Untriaged",
                    }
                )

    write_csv(
        args.output_dir / "execution_report.csv",
        ["Test Case ID", "Request", "Assertion", "Status", "HTTP Status", "Actual Result"],
        execution_rows,
    )
    consistency_rows = database_checks(args.database, env)
    write_csv(
        args.output_dir / "database_consistency.csv",
        ["Check", "Status", "Details"],
        consistency_rows,
    )
    for row in consistency_rows:
        if row["Status"] == "FAIL":
            bug_rows.append(
                {
                    "Bug ID": f"TRIAGE-{len(bug_rows) + 1:03d}",
                    "Severity": "Needs triage",
                    "Title": f"Database consistency: {row['Check']}",
                    "Test Case ID": "DB-CHECK",
                    "Observed Result": row["Details"],
                    "Expected Result": "Database records and related schedules remain consistent.",
                    "Status": "Untriaged",
                }
            )
    write_csv(
        args.output_dir / "bug_reports.csv",
        ["Bug ID", "Severity", "Title", "Test Case ID", "Observed Result", "Expected Result", "Status"],
        bug_rows,
    )

    passed = sum(row["Status"] == "PASS" for row in execution_rows)
    failed = sum(row["Status"] == "FAIL" for row in execution_rows)
    skipped = sum(row["Status"] == "SKIP" for row in execution_rows)
    with args.manual_cases.open(newline="", encoding="utf-8-sig") as file:
        manual_rows = list(csv.DictReader(file))
    manual_not_run = sum(
        not status
        or status.startswith(("pending", "blocked", "not run", "not executed"))
        for status in (
            row.get("Manual Status", "").strip().casefold()
            for row in manual_rows
        )
    )
    summary = [
        {"Metric": "Postman requests executed", "Value": request_count},
        {"Metric": "Postman assertions total", "Value": len(execution_rows)},
        {"Metric": "Postman assertions passed", "Value": passed},
        {"Metric": "Postman assertions failed", "Value": failed},
        {"Metric": "Postman assertions skipped", "Value": skipped},
        {"Metric": "Manual cases not run manually", "Value": manual_not_run},
        {"Metric": "Database consistency checks", "Value": len(consistency_rows)},
        {"Metric": "Database consistency failures", "Value": sum(row["Status"] == "FAIL" for row in consistency_rows)},
        {"Metric": "Untriaged issues", "Value": len(bug_rows)},
    ]
    write_csv(args.output_dir / "phase3_summary.csv", ["Metric", "Value"], summary)

    print(f"Postman requests: {request_count}; assertions: {passed} passed, {failed} failed, {skipped} skipped.")
    print(f"Manual cases not run manually: {manual_not_run}.")
    print(f"Database checks: {len(consistency_rows)}; failures: {sum(row['Status'] == 'FAIL' for row in consistency_rows)}.")
    if bug_rows:
        print(f"Potential issues requiring triage: {len(bug_rows)}.")


if __name__ == "__main__":
    main()
