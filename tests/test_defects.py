"""Defect reproduction tests for docs/code-review.md.

Each test asserts the required behaviour. While the defect is present, the test FAILS.
These tests are intentionally not marked skip or xfail. Do not weaken them.
"""

import ast
import importlib
from datetime import date, timedelta
from pathlib import Path

import app as app_module
import database
import leave_service as service

ROOT = Path(__file__).resolve().parent.parent


def _user_id(db, username):
    return db.fetch_one("SELECT id FROM users WHERE username = ?", (username,))["id"]


def _approved_days(db, employee_id):
    row = db.fetch_one(
        "SELECT COALESCE(SUM(days), 0) AS n FROM leave_requests "
        "WHERE employee_id = ? AND status = 'Approved'",
        (employee_id,),
    )
    return row["n"]


# D-07: the service layer does not check the reviewer's role.
def test_service_refuses_non_manager_review(db, insert_request):
    request_id = insert_request(employee_id=1)
    ok, _ = service.update_leave_status(request_id, "Approved", _user_id(db, "alice"))
    assert not ok


# D-10: a CSRF failure on login shows the message and then a second redirect message.
def test_csrf_failure_on_login_shows_single_message(csrf_client, db):
    response = csrf_client.post(
        "/login",
        data={"username": "alice", "password": "alice123"},
        follow_redirects=True,
    )
    assert b"Your form session has expired" in response.data
    assert b"Please log in" not in response.data


# D-04: check-then-insert in apply_leave is not atomic. Interleaving is injected deterministically.
def test_concurrent_overlapping_applications_one_succeeds(db, monkeypatch):
    start = (date.today() + timedelta(days=40)).isoformat()
    end = (date.today() + timedelta(days=41)).isoformat()
    original_find = service.find_overlapping_requests
    calls = {"n": 0}
    results = {}

    def racing_find(employee_id, start_str, end_str):
        calls["n"] += 1
        if calls["n"] == 1:
            # Request A has checked for overlaps and found none. Request B runs now.
            real = original_find(employee_id, start_str, end_str)
            results["second"] = service.apply_leave(
                employee_id, "Annual", start_str, end_str, "Second"
            )
            return real
        return original_find(employee_id, start_str, end_str)

    monkeypatch.setattr(service, "find_overlapping_requests", racing_find)
    first = service.apply_leave(1, "Annual", start, end, "First")
    second_ok = results["second"][0]
    assert not (first[0] and second_ok)


# D-05: balance is checked, then the quota is consumed by a concurrent approval before the update.
def test_concurrent_approvals_cannot_exceed_balance(db, insert_request, monkeypatch):
    pending_id = insert_request(employee_id=1, start=date.today() + timedelta(days=30), days=3)
    original_balance = service.get_leave_balance
    state = {"done": False}

    def racing_balance(employee_id):
        real = original_balance(employee_id)
        if not state["done"]:
            state["done"] = True
            insert_request(
                employee_id=employee_id,
                status="Approved",
                start=date.today() + timedelta(days=90),
                days=19,
            )
        return real

    monkeypatch.setattr(service, "get_leave_balance", racing_balance)
    service.update_leave_status(pending_id, "Approved", _user_id(db, "maria"))
    assert _approved_days(db, 1) <= 20


# D-06: the UPDATE does not check that the row is still Pending, and its rowcount is ignored.
def test_stale_approval_reports_failure(db, insert_request, monkeypatch):
    request_id = insert_request(employee_id=1, start=date.today() + timedelta(days=30))
    original_fetch = service.fetch_one
    state = {"done": False}

    def stale_fetch(sql, params=()):
        row = original_fetch(sql, params)
        if not state["done"] and sql.startswith("SELECT * FROM leave_requests WHERE id"):
            state["done"] = True
            # The employee withdraws after the manager loaded the row.
            database.execute("UPDATE leave_requests SET status = 'Withdrawn' WHERE id = ?", (request_id,))
        return row

    monkeypatch.setattr(service, "fetch_one", stale_fetch)
    ok, _ = service.update_leave_status(request_id, "Approved", _user_id(db, "maria"))
    assert not ok
    row = db.fetch_one("SELECT status FROM leave_requests WHERE id = ?", (request_id,))
    assert row["status"] == "Withdrawn"


# D-01: the entry point runs with debug=True.
def test_entry_point_debug_is_off():
    tree = ast.parse((ROOT / "app.py").read_text(encoding="utf-8"))
    debug_on = False
    for node in ast.walk(tree):
        if (
            isinstance(node, ast.Call)
            and isinstance(node.func, ast.Attribute)
            and node.func.attr == "run"
        ):
            for keyword in node.keywords:
                if keyword.arg == "debug" and isinstance(keyword.value, ast.Constant):
                    debug_on = keyword.value.value is True
    assert not debug_on


# D-02: SECRET_KEY is a hard-coded literal.
def test_secret_key_is_not_hardcoded():
    assert app_module.app.config["SECRET_KEY"] != "change-me-for-production"


# D-03: demo users are seeded even when demo mode is off.
def test_no_demo_users_outside_demo_mode(tmp_path, monkeypatch):
    monkeypatch.delenv("LEAVE_DEMO_MODE", raising=False)
    monkeypatch.setattr(database, "DB_PATH", tmp_path / "fresh.db")
    database.init_db()
    row = database.fetch_one("SELECT COUNT(*) AS n FROM users")
    assert row["n"] == 0


# D-08: no throttling after repeated failed logins. Threshold N=5 is an assumed policy.
def test_repeated_failed_logins_are_throttled(client):
    for _ in range(5):
        client.post("/login", data={"username": "alice", "password": "wrong-password"})
    client.post("/login", data={"username": "alice", "password": "alice123"})
    assert client.get("/balance").status_code == 302


# D-11: session cookie has no explicit SameSite attribute.
def test_session_cookie_has_samesite_lax(client):
    response = client.post("/login", data={"username": "alice", "password": "alice123"})
    cookies = response.headers.getlist("Set-Cookie")
    session_cookie = [c for c in cookies if c.startswith("session=")]
    assert session_cookie
    assert "SameSite=Lax" in session_cookie[0]


# D-14: database path is fixed in code and cannot be set by environment.
def test_database_path_from_environment(tmp_path, monkeypatch):
    target = tmp_path / "env_leave.db"
    monkeypatch.setenv("LEAVE_DB_PATH", str(target))
    try:
        importlib.reload(database)
        assert Path(database.DB_PATH) == target
    finally:
        monkeypatch.delenv("LEAVE_DB_PATH", raising=False)
        importlib.reload(database)
