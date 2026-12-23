import re
from datetime import date, timedelta

TOKEN_PATTERN = re.compile(r'name="csrf_token" value="([^"]+)"')


def get_token(client, path):
    return TOKEN_PATTERN.search(client.get(path).get_data(as_text=True)).group(1)


def login_with_token(client, username, password):
    token = get_token(client, "/login")
    return client.post(
        "/login", data={"username": username, "password": password, "csrf_token": token}
    )


def apply_form(token=None):
    start = (date.today() + timedelta(days=30)).isoformat()
    data = {"leave_type": "Annual", "start_date": start, "end_date": start, "reason": "Trip"}
    if token is not None:
        data["csrf_token"] = token
    return data


def test_login_form_contains_csrf_token(csrf_client):
    assert TOKEN_PATTERN.search(csrf_client.get("/login").get_data(as_text=True))


def test_login_without_token_is_rejected(csrf_client):
    response = csrf_client.post(
        "/login", data={"username": "alice", "password": "alice123"}, follow_redirects=True
    )
    assert b"Your form session has expired" in response.data
    assert "/login" in csrf_client.get("/apply").headers["Location"]


def test_apply_without_token_creates_nothing(csrf_client, db):
    login_with_token(csrf_client, "alice", "alice123")
    csrf_client.post("/apply", data=apply_form())
    assert db.fetch_one("SELECT COUNT(*) AS n FROM leave_requests")["n"] == 0


def test_apply_with_valid_token_creates_request(csrf_client, db):
    login_with_token(csrf_client, "alice", "alice123")
    token = get_token(csrf_client, "/apply")
    csrf_client.post("/apply", data=apply_form(token))
    assert db.fetch_one("SELECT COUNT(*) AS n FROM leave_requests")["n"] == 1


def test_manager_approve_with_invalid_token_keeps_pending(csrf_client, db, insert_request):
    request_id = insert_request(employee_id=1)
    login_with_token(csrf_client, "maria", "maria123")
    csrf_client.post(f"/manager/approve/{request_id}", data={"csrf_token": "bad", "comment": ""})
    status = db.fetch_one("SELECT status FROM leave_requests WHERE id = ?", (request_id,))
    assert status["status"] == "Pending"


def test_manager_page_forms_contain_csrf_tokens(csrf_client, insert_request):
    insert_request(employee_id=1)
    login_with_token(csrf_client, "maria", "maria123")
    html = csrf_client.get("/manager").get_data(as_text=True)
    assert len(TOKEN_PATTERN.findall(html)) >= 2
