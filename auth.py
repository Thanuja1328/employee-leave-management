import time
from functools import wraps

from flask import flash, g, redirect, session, url_for
from werkzeug.security import check_password_hash

from database import execute, fetch_all, fetch_one

MAX_FAILED_LOGINS = 5
LOCKOUT_SECONDS = 15 * 60

USER_QUERY = """
    SELECT u.id AS user_id, u.username, u.password_hash, u.is_active,
           e.id AS employee_id, e.name, e.role, e.annual_leave_quota
    FROM users u
    JOIN employees e ON e.id = u.employee_id
"""


def find_user(where_clause, params):
    return fetch_one(USER_QUERY + " WHERE " + where_clause, params)


def authenticate(username, password):
    user = find_user("u.username = ?", (username,))
    if user is None or not user["is_active"]:
        return None
    if not check_password_hash(user["password_hash"], password):
        return None
    return user


def get_user_by_id(user_id):
    user = find_user("u.id = ?", (user_id,))
    if user is None or not user["is_active"]:
        return None
    return user


def list_users():
    return fetch_all(USER_QUERY + " ORDER BY e.name")


def is_locked(username):
    row = fetch_one("SELECT locked_until FROM login_failures WHERE username = ?", (username,))
    return row is not None and row["locked_until"] > time.time()


def record_failed_login(username):
    locked_until = time.time() + LOCKOUT_SECONDS
    execute(
        "INSERT INTO login_failures (username, failed_count, locked_until) VALUES (?, 1, 0) "
        "ON CONFLICT(username) DO UPDATE SET "
        "failed_count = failed_count + 1, "
        "locked_until = CASE WHEN failed_count + 1 >= ? THEN ? ELSE locked_until END",
        (username, MAX_FAILED_LOGINS, locked_until),
    )


def clear_failed_logins(username):
    execute("DELETE FROM login_failures WHERE username = ?", (username,))


def current_user():
    if "current_user" not in g:
        user_id = session.get("user_id")
        g.current_user = get_user_by_id(user_id) if user_id is not None else None
    return g.current_user


def login_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if current_user() is None:
            flash("Please log in to continue.", "warning")
            return redirect(url_for("login"))
        return view(*args, **kwargs)

    return wrapped


def manager_required(view):
    @wraps(view)
    @login_required
    def wrapped(*args, **kwargs):
        if current_user()["role"] != "manager":
            flash("Manager access only.", "danger")
            return redirect(url_for("index"))
        return view(*args, **kwargs)

    return wrapped
