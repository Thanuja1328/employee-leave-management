from datetime import date, timedelta

import leave_service as service


def future(days):
    return date.today() + timedelta(days=days)


def test_calculate_days_is_inclusive():
    assert service.calculate_days(date(2026, 1, 10), date(2026, 1, 12)) == 3


def test_validation_rejects_past_start_date():
    yesterday = (date.today() - timedelta(days=1)).isoformat()
    errors = service.validate_leave_input("Annual", yesterday, future(1).isoformat(), "Trip")
    assert "Start date cannot be in the past." in errors


def test_validation_rejects_end_before_start():
    errors = service.validate_leave_input(
        "Annual", future(5).isoformat(), future(2).isoformat(), "Trip"
    )
    assert "End date cannot be before the start date." in errors


def test_validation_rejects_unknown_leave_type():
    errors = service.validate_leave_input("Vacation", future(1).isoformat(), future(1).isoformat(), "Trip")
    assert "Please select a valid leave type." in errors


def test_validation_rejects_bad_date_format():
    errors = service.validate_leave_input("Annual", "10/01/2027", future(1).isoformat(), "Trip")
    assert "Start date is required." in errors


def test_validation_requires_reason():
    errors = service.validate_leave_input("Annual", future(1).isoformat(), future(1).isoformat(), "   ")
    assert "Reason is required." in errors


def test_validation_rejects_long_reason():
    errors = service.validate_leave_input("Annual", future(1).isoformat(), future(1).isoformat(), "x" * 501)
    assert "Reason must be 500 characters or fewer." in errors


def test_apply_leave_creates_pending_request(db):
    day = future(1).isoformat()
    ok, errors = service.apply_leave(1, "Annual", day, day, "Trip")
    row = db.fetch_one("SELECT status, days FROM leave_requests")
    assert ok and errors == []
    assert row["status"] == "Pending"
    assert row["days"] == 1


def test_apply_leave_rejects_when_balance_insufficient(db):
    ok, errors = service.apply_leave(1, "Annual", future(30).isoformat(), future(50).isoformat(), "Trip")
    assert not ok
    assert any("Not enough leave balance" in e for e in errors)


def test_apply_leave_unknown_employee(db):
    day = future(1).isoformat()
    ok, errors = service.apply_leave(999, "Annual", day, day, "Trip")
    assert not ok
    assert "Employee not found." in errors


def test_balance_counts_only_approved_days(db, insert_request):
    insert_request(employee_id=1, status="Approved", days=5)
    insert_request(
        employee_id=1, status="Pending", days=3, start=date.today() + timedelta(days=60)
    )
    balance = service.get_leave_balance(1)
    assert balance == {"total": 20, "used": 5, "remaining": 15}
