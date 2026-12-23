from datetime import date, timedelta

import pytest

import app as app_module
import database

DEMO_PASSWORDS = {"alice": "alice123", "bob": "bob123", "maria": "maria123"}


@pytest.fixture
def db(tmp_path, monkeypatch):
    monkeypatch.setattr(database, "DB_PATH", tmp_path / "test_leave.db")
    monkeypatch.setenv("LEAVE_DEMO_MODE", "1")
    database.init_db()
    return database


@pytest.fixture
def client(db, monkeypatch):
    monkeypatch.setattr(app_module, "DEMO_MODE", False)
    app_module.app.config.update(TESTING=True, WTF_CSRF_ENABLED=False)
    with app_module.app.test_client() as test_client:
        yield test_client


@pytest.fixture
def csrf_client(db, monkeypatch):
    monkeypatch.setattr(app_module, "DEMO_MODE", False)
    app_module.app.config.update(TESTING=True, WTF_CSRF_ENABLED=True)
    with app_module.app.test_client() as test_client:
        yield test_client
    app_module.app.config.update(WTF_CSRF_ENABLED=False)


@pytest.fixture
def login_as(client):
    def _login(username):
        return client.post(
            "/login", data={"username": username, "password": DEMO_PASSWORDS[username]}
        )

    return _login


@pytest.fixture
def insert_request(db):
    def _insert(employee_id, status="Pending", start=None, days=2):
        start = start or date.today() + timedelta(days=30)
        end = start + timedelta(days=days - 1)
        db.execute(
            "INSERT INTO leave_requests "
            "(employee_id, leave_type, start_date, end_date, days, reason, status) "
            "VALUES (?, ?, ?, ?, ?, ?, ?)",
            (employee_id, "Annual", start.isoformat(), end.isoformat(), days, "Test", status),
        )
        return db.fetch_one("SELECT id FROM leave_requests ORDER BY id DESC")["id"]

    return _insert
