from flask import Flask, flash, redirect, render_template, request, session, url_for

import database
import leave_service as service

app = Flask(__name__)
app.config["SECRET_KEY"] = "change-me-for-production"
DEFAULT_EMPLOYEE_ID = 1


def get_current_user():
    return service.get_employee(session.get("employee_id", DEFAULT_EMPLOYEE_ID))


def is_manager(user):
    return user is not None and user["role"] == "manager"


@app.context_processor
def inject_common_data():
    return {
        "current_user": get_current_user(),
        "all_employees": service.get_all_employees(),
    }


@app.route("/")
def index():
    return render_template("index.html")


@app.post("/switch-user")
def switch_user():
    employee_id = request.form.get("employee_id", type=int)
    if service.get_employee(employee_id) is None:
        flash("Unknown employee selected.", "danger")
    else:
        session["employee_id"] = employee_id
    return redirect(url_for("index"))


@app.route("/apply", methods=["GET", "POST"])
def apply_leave():
    user = get_current_user()

    if request.method == "POST":
        ok, errors = service.apply_leave(
            user["id"],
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
def my_leaves():
    user = get_current_user()
    leave_requests = service.get_leave_requests(user["id"])
    return render_template("my_leaves.html", leave_requests=leave_requests)


@app.route("/balance")
def balance():
    user = get_current_user()
    leave_balance = service.get_leave_balance(user["id"])
    return render_template("balance.html", balance=leave_balance)


@app.route("/manager")
def manager():
    if not is_manager(get_current_user()):
        flash("Manager access only. Switch to a manager user.", "danger")
        return redirect(url_for("index"))
    leave_requests = service.get_pending_requests()
    return render_template("manager.html", leave_requests=leave_requests)


def review_request(request_id, new_status):
    if not is_manager(get_current_user()):
        flash("Manager access only. Switch to a manager user.", "danger")
        return redirect(url_for("index"))
    ok, message = service.update_leave_status(request_id, new_status)
    flash(message, "success" if ok else "danger")
    return redirect(url_for("manager"))


@app.post("/manager/approve/<int:request_id>")
def approve_request(request_id):
    return review_request(request_id, service.STATUS_APPROVED)


@app.post("/manager/reject/<int:request_id>")
def reject_request(request_id):
    return review_request(request_id, service.STATUS_REJECTED)


if __name__ == "__main__":
    database.init_db()
    app.run(debug=True)
