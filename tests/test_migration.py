import sqlite3

import database

OLD_SCHEMA = """
CREATE TABLE employees (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    role TEXT NOT NULL CHECK (role IN ('employee', 'manager')),
    annual_leave_quota INTEGER NOT NULL DEFAULT 20
);
CREATE TABLE leave_requests (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    employee_id INTEGER NOT NULL REFERENCES employees(id),
    leave_type TEXT NOT NULL,
    start_date TEXT NOT NULL,
    end_date TEXT NOT NULL,
    days INTEGER NOT NULL,
    reason TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'Pending'
        CHECK (status IN ('Pending', 'Approved', 'Rejected')),
    created_at TEXT NOT NULL DEFAULT (datetime('now', 'localtime'))
);
INSERT INTO employees (name, role, annual_leave_quota) VALUES
    ('Alice Johnson', 'employee', 20),
    ('Bob Smith', 'employee', 20),
    ('Maria Lopez', 'manager', 20);
INSERT INTO leave_requests (employee_id, leave_type, start_date, end_date, days, reason, status)
    VALUES (1, 'Annual', '2027-01-10', '2027-01-12', 3, 'Trip', 'Pending');
"""


def test_init_db_upgrades_existing_database(tmp_path, monkeypatch):
    path = tmp_path / "old.db"
    conn = sqlite3.connect(path)
    conn.executescript(OLD_SCHEMA)
    conn.close()
    monkeypatch.setattr(database, "DB_PATH", path)
    monkeypatch.setenv("LEAVE_DEMO_MODE", "1")

    database.init_db()

    row = database.fetch_one("SELECT * FROM leave_requests WHERE id = 1")
    assert row["reason"] == "Trip"
    assert row["status"] == "Pending"
    assert database.fetch_one("SELECT COUNT(*) AS n FROM users")["n"] == 3


def test_init_db_is_idempotent(db):
    db.init_db()
    db.init_db()
    assert db.fetch_one("SELECT COUNT(*) AS n FROM users")["n"] == 3
    assert db.fetch_one("SELECT COUNT(*) AS n FROM employees")["n"] == 3
