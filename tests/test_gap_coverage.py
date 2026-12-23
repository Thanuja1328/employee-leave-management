import re
from datetime import date, timedelta

import leave_service as service

TOKEN_PATTERN = re.compile(r'name="csrf_token" value="([^"]+)"')


def _token(client, path):
    return TOKEN_PATTERN.search(client.get(path).get_data(as_text=True)).group(1)


def _login_csrf(client, username, password):
    token = _token(client, "/login")
    client.post(
        "/login", data={"username": username, "password": password, "csrf_token": token}
    )


def _user_id(db, username):
    return db.fetch_one("SELECT id FROM users WHERE username = ?", (username,))["id"]


def _status(db, request_id):
    return db.fetch_one("SELECT status FROM leave_requests WHERE id = ?", (request_id,))["status"]


def test_unknown_username_is_rejected(client):
    response = client.post("/login", data={"username": "nobody", "password": "whatever"})
    assert b"Invalid username or password." in response.data
    assert client.get("/balance").status_code == 302


def test_passwords_are_hashed(db):
    row = db.fetch_one("SELECT password_hash FROM users WHERE username = ?", ("alice",))
    assert row["password_hash"] != "alice123"
    assert row["password_hash"].startswith(("scrypt:", "pbkdf2:"))


def test_logout_without_token_keeps_session(csrf_client, db):
    _login_csrf(csrf_client, "alice", "alice123")
    csrf_client.post("/logout")
    assert csrf_client.get("/balance").status_code == 200


def test_withdraw_without_token_keeps_pending(csrf_client, db, insert_request):
    request_id = insert_request(employee_id=1)
    _login_csrf(csrf_client, "alice", "alice123")
    csrf_client.post(f"/my-leaves/withdraw/{request_id}")
    assert _status(db, request_id) == "Pending"


def test_approve_without_token_keeps_pending(csrf_client, db, insert_request):
    request_id = insert_request(employee_id=1)
    _login_csrf(csrf_client, "maria", "maria123")
    csrf_client.post(f"/manager/approve/{request_id}", data={"comment": ""})
    assert _status(db, request_id) == "Pending"


def test_reject_without_token_keeps_pending(csrf_client, db, insert_request):
    request_id = insert_request(employee_id=1)
    _login_csrf(csrf_client, "maria", "maria123")
    csrf_client.post(f"/manager/reject/{request_id}", data={"comment": "No"})
    assert _status(db, request_id) == "Pending"


def test_apply_route_shows_overlap_message(client, login_as, insert_request):
    start = date.today() + timedelta(days=30)
    insert_request(employee_id=1, start=start, days=2)
    login_as("alice")
    response = client.post(
        "/apply",
        data={
            "leave_type": "Annual",
            "start_date": start.isoformat(),
            "end_date": start.isoformat(),
            "reason": "Overlap check",
        },
    )
    assert b"Overlaps an existing pending request" in response.data


def test_approval_rechecks_balance(db, insert_request):
    start_a = date.today() + timedelta(days=30)
    start_b = date.today() + timedelta(days=90)
    insert_request(employee_id=1, status="Approved", start=start_a, days=19)
    pending_id = insert_request(employee_id=1, start=start_b, days=3)
    ok, _ = service.update_leave_status(pending_id, "Approved", _user_id(db, "maria"))
    assert not ok
    assert _status(db, pending_id) == "Pending"


def test_withdrawn_request_leaves_manager_queue(client, login_as, insert_request, db):
    withdrawn_id = insert_request(employee_id=1)
    pending_id = insert_request(employee_id=1, start=date.today() + timedelta(days=60))
    db.execute("UPDATE leave_requests SET reason = 'MARKER-WITHDRAWN' WHERE id = ?", (withdrawn_id,))
    db.execute("UPDATE leave_requests SET reason = 'MARKER-PENDING' WHERE id = ?", (pending_id,))
    service.withdraw_leave(withdrawn_id, 1)
    login_as("maria")
    html = client.get("/manager").get_data(as_text=True)
    assert "MARKER-PENDING" in html
    assert "MARKER-WITHDRAWN" not in html
