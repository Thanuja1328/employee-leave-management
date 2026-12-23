import pytest

import app as app_module


def test_login_success_redirects_to_home(client):
    response = client.post("/login", data={"username": "alice", "password": "alice123"})
    assert response.status_code == 302
    assert response.headers["Location"].endswith("/")
    assert client.get("/my-leaves").status_code == 200


def test_invalid_password_is_rejected(client):
    response = client.post("/login", data={"username": "alice", "password": "wrong"})
    assert response.status_code == 200
    assert b"Invalid username or password." in response.data
    assert client.get("/apply").status_code == 302


def test_missing_fields_show_validation_messages(client):
    response = client.post("/login", data={"username": "", "password": ""})
    assert b"Username is required." in response.data
    assert b"Password is required." in response.data


@pytest.mark.parametrize("path", ["/", "/apply", "/my-leaves", "/balance", "/manager"])
def test_protected_routes_redirect_when_logged_out(client, path):
    response = client.get(path)
    assert response.status_code == 302
    assert "/login" in response.headers["Location"]


def test_logout_ends_session(client, login_as):
    login_as("alice")
    assert client.post("/logout").status_code == 302
    assert "/login" in client.get("/apply").headers["Location"]


def test_inactive_user_cannot_log_in(client, login_as, db):
    db.execute("UPDATE users SET is_active = 0 WHERE username = 'bob'")
    response = login_as("bob")
    assert b"Invalid username or password." in response.data


def test_switch_user_is_disabled_by_default(client, login_as, db):
    login_as("alice")
    bob_user_id = db.fetch_one("SELECT id FROM users WHERE username = 'bob'")["id"]
    response = client.post("/switch-user", data={"user_id": bob_user_id})
    assert response.status_code == 404
    assert b"Alice Johnson" in client.get("/balance").data


def test_switch_user_works_in_demo_mode(client, login_as, db, monkeypatch):
    monkeypatch.setattr(app_module, "DEMO_MODE", True)
    login_as("alice")
    bob_user_id = db.fetch_one("SELECT id FROM users WHERE username = 'bob'")["id"]
    client.post("/switch-user", data={"user_id": bob_user_id})
    assert b"Bob Smith" in client.get("/balance").data
