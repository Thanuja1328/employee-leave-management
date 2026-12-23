import os
import sqlite3
from pathlib import Path

from werkzeug.security import generate_password_hash

DB_PATH = Path(os.environ.get("LEAVE_DB_PATH", Path(__file__).resolve().parent / "leave.db"))

SEED_EMPLOYEES = [
    ("Alice Johnson", "employee", 20),
    ("Bob Smith", "employee", 20),
    ("Maria Lopez", "manager", 20),
]

# (username, demo password, employee name). Demo passwords are for local use only.
SEED_USERS = [
    ("alice", "alice123", "Alice Johnson"),
    ("bob", "bob123", "Bob Smith"),
    ("maria", "maria123", "Maria Lopez"),
]


def get_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def fetch_all(sql, params=()):
    conn = get_connection()
    try:
        return conn.execute(sql, params).fetchall()
    finally:
        conn.close()


def fetch_one(sql, params=()):
    conn = get_connection()
    try:
        return conn.execute(sql, params).fetchone()
    finally:
        conn.close()


def execute(sql, params=()):
    conn = get_connection()
    try:
        with conn:
            cursor = conn.execute(sql, params)
            return cursor.rowcount
    finally:
        conn.close()


def _create_employees_table(conn):
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS employees (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            role TEXT NOT NULL CHECK (role IN ('employee', 'manager')),
            annual_leave_quota INTEGER NOT NULL DEFAULT 20
        )
        """
    )


def _create_users_table(conn):
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            employee_id INTEGER NOT NULL UNIQUE REFERENCES employees(id),
            username TEXT NOT NULL UNIQUE,
            password_hash TEXT NOT NULL,
            is_active INTEGER NOT NULL DEFAULT 1 CHECK (is_active IN (0, 1)),
            created_at TEXT NOT NULL DEFAULT (datetime('now', 'localtime'))
        )
        """
    )


def _create_leave_requests_table(conn, table_name):
    conn.execute(
        f"""
        CREATE TABLE IF NOT EXISTS {table_name} (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            employee_id INTEGER NOT NULL REFERENCES employees(id),
            leave_type TEXT NOT NULL,
            start_date TEXT NOT NULL,
            end_date TEXT NOT NULL,
            days INTEGER NOT NULL,
            reason TEXT NOT NULL,
            status TEXT NOT NULL DEFAULT 'Pending'
                CHECK (status IN ('Pending', 'Approved', 'Rejected', 'Withdrawn')),
            created_at TEXT NOT NULL DEFAULT (datetime('now', 'localtime')),
            reviewed_by_user_id INTEGER REFERENCES users(id),
            reviewed_at TEXT,
            manager_comment TEXT
        )
        """
    )


def _leave_requests_need_rebuild(conn):
    # SQLite cannot alter a CHECK constraint, so an older table without 'Withdrawn' is rebuilt.
    row = conn.execute(
        "SELECT sql FROM sqlite_master WHERE type = 'table' AND name = 'leave_requests'"
    ).fetchone()
    return row is not None and "Withdrawn" not in row["sql"]


def _rebuild_leave_requests(conn):
    conn.execute("DROP TABLE IF EXISTS leave_requests_new")
    _create_leave_requests_table(conn, "leave_requests_new")
    conn.execute(
        "INSERT INTO leave_requests_new "
        "(id, employee_id, leave_type, start_date, end_date, days, reason, status, created_at) "
        "SELECT id, employee_id, leave_type, start_date, end_date, days, reason, status, created_at "
        "FROM leave_requests"
    )
    conn.execute("DROP TABLE leave_requests")
    conn.execute("ALTER TABLE leave_requests_new RENAME TO leave_requests")


def _create_indexes(conn):
    conn.execute(
        "CREATE INDEX IF NOT EXISTS idx_leave_employee_dates "
        "ON leave_requests (employee_id, start_date, end_date)"
    )
    conn.execute("CREATE INDEX IF NOT EXISTS idx_leave_status ON leave_requests (status)")


def _create_leave_triggers(conn):
    # Enforced by the database so that concurrent writers cannot bypass the rules.
    conn.execute(
        """
        CREATE TRIGGER IF NOT EXISTS trg_leave_no_overlap
        BEFORE INSERT ON leave_requests
        WHEN NEW.status IN ('Pending', 'Approved') AND EXISTS (
            SELECT 1 FROM leave_requests
            WHERE employee_id = NEW.employee_id AND status IN ('Pending', 'Approved')
              AND start_date <= NEW.end_date AND end_date >= NEW.start_date
        )
        BEGIN
            SELECT RAISE(ABORT, 'Leave request overlaps an existing request.');
        END
        """
    )
    conn.execute(
        """
        CREATE TRIGGER IF NOT EXISTS trg_leave_quota_on_approve
        BEFORE UPDATE OF status ON leave_requests
        WHEN NEW.status = 'Approved' AND OLD.status = 'Pending' AND (
            SELECT COALESCE(SUM(days), 0) FROM leave_requests
            WHERE employee_id = NEW.employee_id AND status = 'Approved'
        ) + NEW.days > (
            SELECT annual_leave_quota FROM employees WHERE id = NEW.employee_id
        )
        BEGIN
            SELECT RAISE(ABORT, 'Leave balance would be exceeded.');
        END
        """
    )


def _create_login_failures_table(conn):
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS login_failures (
            username TEXT PRIMARY KEY,
            failed_count INTEGER NOT NULL DEFAULT 0,
            locked_until REAL NOT NULL DEFAULT 0
        )
        """
    )


def _seed_employees(conn):
    count = conn.execute("SELECT COUNT(*) FROM employees").fetchone()[0]
    if count == 0:
        conn.executemany(
            "INSERT INTO employees (name, role, annual_leave_quota) VALUES (?, ?, ?)",
            SEED_EMPLOYEES,
        )


def _seed_users(conn):
    count = conn.execute("SELECT COUNT(*) FROM users").fetchone()[0]
    if count == 0:
        for username, password, employee_name in SEED_USERS:
            employee = conn.execute(
                "SELECT id FROM employees WHERE name = ?", (employee_name,)
            ).fetchone()
            conn.execute(
                "INSERT INTO users (employee_id, username, password_hash) VALUES (?, ?, ?)",
                (employee["id"], username, generate_password_hash(password)),
            )


def init_db():
    conn = get_connection()
    try:
        with conn:
            _create_employees_table(conn)
            _create_users_table(conn)
            if _leave_requests_need_rebuild(conn):
                _rebuild_leave_requests(conn)
            else:
                _create_leave_requests_table(conn, "leave_requests")
            _create_indexes(conn)
            _create_leave_triggers(conn)
            _create_login_failures_table(conn)
            _seed_employees(conn)
            if os.environ.get("LEAVE_DEMO_MODE") == "1":
                _seed_users(conn)
    finally:
        conn.close()
