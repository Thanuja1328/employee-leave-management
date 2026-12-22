import sqlite3
from pathlib import Path

DB_PATH = Path(__file__).resolve().parent / "leave.db"

SEED_EMPLOYEES = [
    ("Alice Johnson", "employee", 20),
    ("Bob Smith", "employee", 20),
    ("Maria Lopez", "manager", 20),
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


def init_db():
    conn = get_connection()
    try:
        with conn:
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
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS leave_requests (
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
                )
                """
            )
            count = conn.execute("SELECT COUNT(*) FROM employees").fetchone()[0]
            if count == 0:
                conn.executemany(
                    "INSERT INTO employees (name, role, annual_leave_quota) VALUES (?, ?, ?)",
                    SEED_EMPLOYEES,
                )
    finally:
        conn.close()
