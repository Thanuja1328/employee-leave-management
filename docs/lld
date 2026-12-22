# Low-Level Design (LLD) — Employee Leave Management Enhancements (1–5)

## 1. Overview

This LLD specifies concrete module/function changes to implement:

1) AuthN + RBAC using `users` table and `session["user_id"]`  
2) CSRF protection for all POST routes  
3) Overlap prevention for leave requests (Pending/Approved)  
4) Manager decision audit trail (reviewer, reviewed_at, comment; rejection comment required)  
5) Employee withdrawal of Pending requests (status → Withdrawn)

Constraints:
- Flask + Jinja + SQLite only
- No migration framework; schema managed in `database.init_db()` with approved rebuild strategy
- No JSON API added; server-rendered pages

---

## 2. Module-Level Design

## 2.1 `app.py` (routes/controllers)

### 2.1.1 New configuration flags
- `app.config["DEMO_MODE"] = False` (default OFF)

### 2.1.2 CSRF initialization
- `CSRFProtect(app)`

### 2.1.3 Current user context
Replace employee-id session usage with `session["user_id"]`.
Implement `get_current_user_context()` returning `{user, employee}` via service join.

### 2.1.4 Decorators
- `login_required`
- `manager_required`

### 2.1.5 Context processor
Expose:
- `current_user` (login principal)
- `current_employee` (name/role/quota)
- `demo_mode`
- `all_employees` only in demo mode

### 2.1.6 Routes
- `GET|POST /login`
- `POST /logout`
- Protect: `/`, `/apply`, `/my-leaves`, `/balance`
- Manager protect: `/manager`, approve/reject
- New: `POST /my-leaves/withdraw/<id>`
- Demo-only: `POST /switch-user` (404 when demo off)

---

## 2.2 `leave_service.py` (business logic)

### 2.2.1 Status constants
Pending/Approved/Rejected/Withdrawn

### 2.2.2 Auth functions
- `get_user_by_username`
- `get_user_context(user_id)`
- `authenticate_user(username,password)` using `check_password_hash`

### 2.2.3 Overlap detection
SQL:
```sql
SELECT 1
FROM leave_requests
WHERE employee_id = ?
  AND status IN ('Pending','Approved')
  AND NOT (end_date < ? OR start_date > ?)
LIMIT 1;
