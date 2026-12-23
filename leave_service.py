import sqlite3
from datetime import date, datetime

from database import execute, fetch_all, fetch_one

LEAVE_TYPES = ("Annual", "Sick", "Casual")
STATUS_PENDING = "Pending"
STATUS_APPROVED = "Approved"
STATUS_REJECTED = "Rejected"
STATUS_WITHDRAWN = "Withdrawn"
DATE_FORMAT = "%Y-%m-%d"
MAX_REASON_LENGTH = 500
MAX_COMMENT_LENGTH = 500


def parse_date(value):
    try:
        return datetime.strptime(value, DATE_FORMAT).date()
    except (TypeError, ValueError):
        return None


def calculate_days(start, end):
    return (end - start).days + 1


def validate_leave_input(leave_type, start_str, end_str, reason):
    errors = []

    if leave_type not in LEAVE_TYPES:
        errors.append("Please select a valid leave type.")

    start = parse_date(start_str)
    end = parse_date(end_str)

    if start is None:
        errors.append("Start date is required.")
    if end is None:
        errors.append("End date is required.")
    if start and end:
        if start < date.today():
            errors.append("Start date cannot be in the past.")
        if end < start:
            errors.append("End date cannot be before the start date.")

    reason = (reason or "").strip()
    if not reason:
        errors.append("Reason is required.")
    elif len(reason) > MAX_REASON_LENGTH:
        errors.append(f"Reason must be {MAX_REASON_LENGTH} characters or fewer.")

    return errors


def get_employee(employee_id):
    if employee_id is None:
        return None
    return fetch_one("SELECT * FROM employees WHERE id = ?", (employee_id,))


def get_all_employees():
    return fetch_all("SELECT * FROM employees ORDER BY name")


def get_leave_balance(employee_id):
    employee = get_employee(employee_id)
    if employee is None:
        return None

    row = fetch_one(
        "SELECT COALESCE(SUM(days), 0) AS used FROM leave_requests "
        "WHERE employee_id = ? AND status = ?",
        (employee_id, STATUS_APPROVED),
    )
    total = employee["annual_leave_quota"]
    used = row["used"]
    return {"total": total, "used": used, "remaining": total - used}


def apply_leave(employee_id, leave_type, start_str, end_str, reason):
    errors = validate_leave_input(leave_type, start_str, end_str, reason)
    if errors:
        return False, errors

    start = parse_date(start_str)
    end = parse_date(end_str)
    days = calculate_days(start, end)

    balance = get_leave_balance(employee_id)
    if balance is None:
        return False, ["Employee not found."]

    overlaps = find_overlapping_requests(employee_id, start_str, end_str)
    if overlaps:
        first = overlaps[0]
        message = (
            f"Overlaps an existing {first['status'].lower()} request "
            f"from {first['start_date']} to {first['end_date']}."
        )
        return False, [message]
    if days > balance["remaining"]:
        return False, [f"Not enough leave balance. You have {balance['remaining']} day(s) left."]

    try:
        execute(
            "INSERT INTO leave_requests "
            "(employee_id, leave_type, start_date, end_date, days, reason, status) "
            "VALUES (?, ?, ?, ?, ?, ?, ?)",
            (employee_id, leave_type, start_str, end_str, days, reason.strip(), STATUS_PENDING),
        )
    except sqlite3.IntegrityError:
        # The database trigger rejected a concurrent overlapping insert.
        return False, ["Overlaps an existing leave request."]
    return True, []


def find_overlapping_requests(employee_id, start_str, end_str):
    return fetch_all(
        "SELECT * FROM leave_requests "
        "WHERE employee_id = ? AND status IN (?, ?) AND start_date <= ? AND end_date >= ? "
        "ORDER BY start_date",
        (employee_id, STATUS_PENDING, STATUS_APPROVED, end_str, start_str),
    )


def get_leave_requests(employee_id):
    return fetch_all(
        "SELECT lr.*, e.name AS reviewer_name FROM leave_requests lr "
        "LEFT JOIN users u ON u.id = lr.reviewed_by_user_id "
        "LEFT JOIN employees e ON e.id = u.employee_id "
        "WHERE lr.employee_id = ? ORDER BY lr.created_at DESC, lr.id DESC",
        (employee_id,),
    )


def get_pending_requests():
    return fetch_all(
        "SELECT lr.*, e.name AS employee_name FROM leave_requests lr "
        "JOIN employees e ON e.id = lr.employee_id "
        "WHERE lr.status = ? ORDER BY lr.created_at, lr.id",
        (STATUS_PENDING,),
    )


def update_leave_status(request_id, new_status, reviewer_user_id, comment=""):
    if new_status not in (STATUS_APPROVED, STATUS_REJECTED):
        return False, "Invalid status."

    comment = (comment or "").strip()
    if len(comment) > MAX_COMMENT_LENGTH:
        return False, f"Comment must be {MAX_COMMENT_LENGTH} characters or fewer."
    if new_status == STATUS_REJECTED and not comment:
        return False, "A comment is required when rejecting a request."

    reviewer = fetch_one(
        "SELECT e.role FROM users u JOIN employees e ON e.id = u.employee_id WHERE u.id = ?",
        (reviewer_user_id,),
    )
    if reviewer is None or reviewer["role"] != "manager":
        return False, "Only managers can review leave requests."

    leave_request = fetch_one("SELECT * FROM leave_requests WHERE id = ?", (request_id,))
    if leave_request is None:
        return False, "Leave request not found."
    if leave_request["status"] != STATUS_PENDING:
        return False, "Only pending requests can be updated."

    if new_status == STATUS_APPROVED:
        balance = get_leave_balance(leave_request["employee_id"])
        if leave_request["days"] > balance["remaining"]:
            return False, "Employee does not have enough leave balance to approve this request."

    try:
        rows = execute(
            "UPDATE leave_requests SET status = ?, reviewed_by_user_id = ?, "
            "reviewed_at = datetime('now', 'localtime'), manager_comment = ? "
            "WHERE id = ? AND status = ?",
            (new_status, reviewer_user_id, comment or None, request_id, STATUS_PENDING),
        )
    except sqlite3.IntegrityError:
        # The database trigger rejected an approval that would exceed the quota.
        return False, "Employee does not have enough leave balance to approve this request."
    if rows == 0:
        return False, "Only pending requests can be updated."
    return True, f"Leave request {new_status.lower()}."


def withdraw_leave(request_id, employee_id):
    leave_request = fetch_one("SELECT * FROM leave_requests WHERE id = ?", (request_id,))
    if leave_request is None:
        return False, "Leave request not found."
    if leave_request["employee_id"] != employee_id:
        return False, "You can only withdraw your own leave requests."
    if leave_request["status"] != STATUS_PENDING:
        return False, "Only pending requests can be withdrawn."

    execute(
        "UPDATE leave_requests SET status = ? WHERE id = ? AND status = ?",
        (STATUS_WITHDRAWN, request_id, STATUS_PENDING),
    )
    return True, "Leave request withdrawn."
