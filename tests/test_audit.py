import leave_service as service


def test_approve_stores_audit_fields(db, insert_request):
    request_id = insert_request(employee_id=1)
    ok, _ = service.update_leave_status(request_id, "Approved", 3, "Enjoy")
    row = db.fetch_one("SELECT * FROM leave_requests WHERE id = ?", (request_id,))
    assert ok
    assert row["status"] == "Approved"
    assert row["reviewed_by_user_id"] == 3
    assert row["reviewed_at"] is not None
    assert row["manager_comment"] == "Enjoy"


def test_reject_requires_comment(db, insert_request):
    request_id = insert_request(employee_id=1)
    ok, message = service.update_leave_status(request_id, "Rejected", 3, "   ")
    status = db.fetch_one("SELECT status FROM leave_requests WHERE id = ?", (request_id,))
    assert not ok
    assert "A comment is required" in message
    assert status["status"] == "Pending"


def test_approve_comment_is_optional(db, insert_request):
    request_id = insert_request(employee_id=1)
    ok, _ = service.update_leave_status(request_id, "Approved", 3, "")
    row = db.fetch_one("SELECT manager_comment FROM leave_requests WHERE id = ?", (request_id,))
    assert ok
    assert row["manager_comment"] is None


def test_comment_length_limit(db, insert_request):
    request_id = insert_request(employee_id=1)
    ok, _ = service.update_leave_status(request_id, "Rejected", 3, "x" * 501)
    assert not ok


def test_only_pending_requests_can_be_decided(db, insert_request):
    request_id = insert_request(employee_id=1, status="Approved")
    ok, message = service.update_leave_status(request_id, "Rejected", 3, "Too late")
    assert not ok
    assert message == "Only pending requests can be updated."


def test_employee_sees_reviewer_details(client, login_as, insert_request):
    request_id = insert_request(employee_id=1)
    service.update_leave_status(request_id, "Rejected", 3, "Not this month")
    login_as("alice")
    html = client.get("/my-leaves").get_data(as_text=True)
    assert "Maria Lopez" in html
    assert "Not this month" in html
