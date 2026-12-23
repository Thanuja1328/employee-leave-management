from datetime import date, timedelta

import leave_service as service


def test_owner_can_withdraw_pending_request(db, insert_request):
    request_id = insert_request(employee_id=1)
    ok, _ = service.withdraw_leave(request_id, 1)
    row = db.fetch_one("SELECT status FROM leave_requests WHERE id = ?", (request_id,))
    assert ok
    assert row["status"] == "Withdrawn"
    assert all(r["id"] != request_id for r in service.get_pending_requests())


def test_approved_request_cannot_be_withdrawn(db, insert_request):
    request_id = insert_request(employee_id=1, status="Approved")
    ok, message = service.withdraw_leave(request_id, 1)
    assert not ok
    assert message == "Only pending requests can be withdrawn."


def test_employee_cannot_withdraw_others_request(db, insert_request):
    request_id = insert_request(employee_id=1)
    ok, message = service.withdraw_leave(request_id, 2)
    row = db.fetch_one("SELECT status FROM leave_requests WHERE id = ?", (request_id,))
    assert not ok
    assert row["status"] == "Pending"


def test_withdraw_route_rejects_other_employee(client, login_as, insert_request, db):
    request_id = insert_request(employee_id=1)
    login_as("bob")
    client.post(f"/my-leaves/withdraw/{request_id}")
    row = db.fetch_one("SELECT status FROM leave_requests WHERE id = ?", (request_id,))
    assert row["status"] == "Pending"


def test_withdraw_button_shown_only_for_pending(client, login_as, insert_request):
    pending_id = insert_request(employee_id=1, status="Pending")
    approved_id = insert_request(
        employee_id=1, status="Approved", start=date.today() + timedelta(days=60)
    )
    login_as("alice")
    html = client.get("/my-leaves").get_data(as_text=True)
    assert f"/my-leaves/withdraw/{pending_id}" in html
    assert f"/my-leaves/withdraw/{approved_id}" not in html
