def test_employee_cannot_open_manager_queue(client, login_as):
    login_as("alice")
    response = client.get("/manager", follow_redirects=True)
    assert b"Manager access only." in response.data


def test_employee_cannot_approve_request(client, login_as, insert_request, db):
    request_id = insert_request(employee_id=2)
    login_as("alice")
    client.post(f"/manager/approve/{request_id}", data={"comment": "ok"})
    status = db.fetch_one("SELECT status FROM leave_requests WHERE id = ?", (request_id,))
    assert status["status"] == "Pending"


def test_employee_cannot_reject_request(client, login_as, insert_request, db):
    request_id = insert_request(employee_id=2)
    login_as("alice")
    client.post(f"/manager/reject/{request_id}", data={"comment": "no"})
    status = db.fetch_one("SELECT status FROM leave_requests WHERE id = ?", (request_id,))
    assert status["status"] == "Pending"


def test_manager_can_open_queue(client, login_as, insert_request):
    insert_request(employee_id=1)
    login_as("maria")
    response = client.get("/manager")
    assert response.status_code == 200
    assert b"Alice Johnson" in response.data
