import os
import secrets

from flask import Flask, abort, flash, redirect, render_template, request, session, url_for
from flask_wtf import CSRFProtect
from flask_wtf.csrf import CSRFError

import auth
import database
import leave_service as service
from auth import current_user, login_required, manager_required

app = Flask(__name__)
# Without SECRET_KEY set, a random key is used, so sessions end on restart.
app.config["SECRET_KEY"] = os.environ.get("SECRET_KEY") or secrets.token_hex(32)
app.config["SESSION_COOKIE_SAMESITE"] = "Lax"
app.config["SESSION_COOKIE_SECURE"] = os.environ.get("SESSION_COOKIE_SECURE") == "1"
csrf = CSRFProtect(app)
# Demo identity switching is off unless LEAVE_DEMO_MODE=1 is set.
DEMO_MODE = os.environ.get("LEAVE_DEMO_MODE") == "1"


@app.context_processor
def inject_common_data():
    return {
        "current_user": current_user(),
        "demo_mode": DEMO_MODE,
        "demo_users": auth.list_users() if DEMO_MODE else [],
    }


@app.errorhandler(CSRFError)
def handle_csrf_error(error):
    flash("Your form session has expired or is invalid. Please try again.", "danger")
    return redirect(url_for("index" if current_user() else "login"))


@app.route("/")
@login_required
def index():
    return render_template("index.html")


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "GET":
        return render_template("login.html", errors=[], username="")

    username = request.form.get("username", "").strip()
    password = request.form.get("password", "")
    errors = []
    if not username:
        errors.append("Username is required.")
    if not password:
        errors.append("Password is required.")
    user = None
    if not errors and auth.is_locked(username):
        errors.append("Too many failed attempts. Try again in 15 minutes.")
    elif not errors:
        user = auth.authenticate(username, password)
        if user is None:
            auth.record_failed_login(username)
            errors.append("Invalid username or password.")
        else:
            auth.clear_failed_logins(username)
    if errors:
        return render_template("login.html", errors=errors, username=username)

    session.clear()
    session["user_id"] = user["user_id"]
    flash(f"Welcome, {user['name']}.", "success")
    return redirect(url_for("index"))


@app.post("/logout")
@login_required
def logout():
    session.clear()
    flash("You have been logged out.", "success")
    return redirect(url_for("login"))


@app.post("/switch-user")
def switch_user():
    if not DEMO_MODE:
        abort(404)
    user = auth.get_user_by_id(request.form.get("user_id", type=int))
    if user is None:
        flash("Unknown user selected.", "danger")
    else:
        session.clear()
        session["user_id"] = user["user_id"]
    return redirect(url_for("index"))


@app.route("/apply", methods=["GET", "POST"])
@login_required
def apply_leave():
    user = current_user()

    if request.method == "POST":
        ok, errors = service.apply_leave(
            user["employee_id"],
            request.form.get("leave_type", ""),
            request.form.get("start_date", ""),
            request.form.get("end_date", ""),
            request.form.get("reason", ""),
        )
        if ok:
            flash("Leave request submitted.", "success")
            return redirect(url_for("my_leaves"))
        return render_template(
            "apply_leave.html",
            leave_types=service.LEAVE_TYPES,
            errors=errors,
            form=request.form,
        )

    return render_template(
        "apply_leave.html", leave_types=service.LEAVE_TYPES, errors=[], form={}
    )


@app.route("/my-leaves")
@login_required
def my_leaves():
    user = current_user()
    leave_requests = service.get_leave_requests(user["employee_id"])
    return render_template("my_leaves.html", leave_requests=leave_requests)


@app.post("/my-leaves/withdraw/<int:request_id>")
@login_required
def withdraw_request(request_id):
    ok, message = service.withdraw_leave(request_id, current_user()["employee_id"])
    flash(message, "success" if ok else "danger")
    return redirect(url_for("my_leaves"))


@app.route("/balance")
@login_required
def balance():
    user = current_user()
    leave_balance = service.get_leave_balance(user["employee_id"])
    return render_template("balance.html", balance=leave_balance)


@app.route("/manager")
@manager_required
def manager():
    leave_requests = service.get_pending_requests()
    return render_template("manager.html", leave_requests=leave_requests)


def review_request(request_id, new_status):
    comment = request.form.get("comment", "")
    ok, message = service.update_leave_status(
        request_id, new_status, current_user()["user_id"], comment
    )
    flash(message, "success" if ok else "danger")
    return redirect(url_for("manager"))


@app.post("/manager/approve/<int:request_id>")
@manager_required
def approve_request(request_id):
    return review_request(request_id, service.STATUS_APPROVED)


@app.post("/manager/reject/<int:request_id>")
@manager_required
def reject_request(request_id):
    return review_request(request_id, service.STATUS_REJECTED)


if __name__ == "__main__":
    database.init_db()
    app.run(debug=os.environ.get("FLASK_DEBUG") == "1")
