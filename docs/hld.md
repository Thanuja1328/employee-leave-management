---

## docs/hld.md

```md
# High-Level Design (HLD) — Employee Leave Management Enhancements (1–5)

## 1. Project Overview

This project enhances the existing Flask + SQLite Leave Management application to implement the approved items (1–5):

1) **Authentication + RBAC** (replace insecure “switch user”)  
2) **CSRF protection** on all state-changing actions  
3) **Prevent overlapping leave requests**  
4) **Manager approval audit trail** (reviewer, time, comment)  
5) **Employee withdrawal** of eligible requests

### In-scope user roles
- **Employee**: login, apply for leave, view history, view balance, withdraw pending requests.
- **Manager**: login, view pending requests, approve/reject with audit comment (rejection comment required).

### Out of scope
- Multi-tenant/org features, SSO/OAuth, holiday calendars/weekend exclusion, accrual rules by leave type, reporting/export.

---

## 2. Architecture Overview (Target)

The target solution keeps the existing lightweight architecture while adding authenticated user identity, CSRF protection, and expanded leave lifecycle/audit support.

### Layers
- **Presentation (Jinja templates)**: HTML forms and pages, including CSRF tokens for POST actions.
- **Flask Route Layer (`app.py`)**: request handling, session management, authorization gates, and page rendering.
- **Service Layer (`leave_service.py` + minimal auth helpers)**: business rules (validations, overlap check, balance checks, withdrawal rules, manager decision rules).
- **Data Access (`database.py`)**: SQLite connection and query helpers; idempotent initialization/migration logic.
- **Database (SQLite)**: store employees, users (credentials), leave requests with audit fields.

---

## 3. Technology Stack

### Backend
- **Python**
- **Flask**
- **Werkzeug security** (password hashing utilities)

### Security
- **Flask-WTF / CSRFProtect** for CSRF protection
- Flask session cookie for authenticated session state

### Frontend
- Server-rendered **Jinja2** templates
- Existing CSS in `static/css/style.css`
- No SPA framework

### Database
- **SQLite** (`leave.db`)
- Schema managed via `database.init_db()` (no external migration framework)

---

## 4. Major System Components

## 4.1 Frontend Components (Templates)

### Updated templates
- **`base.html`**
  - Show login/logout navigation based on authentication state
  - Show Manager link only for manager role
  - Hide/remove switch-user UI unless **DEMO MODE** is enabled (default OFF)

- **`apply_leave.html`**
  - Add CSRF token
  - Display overlap validation errors and existing validation messages

- **`my_leaves.html`**
  - Display decision audit details where applicable (reviewed by/at/comment)
  - Provide **Withdraw** button for eligible requests (Pending only) as POST form with CSRF token

- **`manager.html`**
  - Approve/Reject as POST forms with CSRF token
  - Add comment field
  - Enforce **comment required on rejection** (client-side “required” + server-side validation)

### New templates
- **`login.html`**
  - Username + password + CSRF token
  - Error display via flash or inline errors

---

## 4.2 Backend Components (Flask)

### Routes / Controllers (`app.py`)
- **Authentication**
  - `GET|POST /login`
  - `POST /logout`

- **Employee**
  - `GET /` (home/dashboard)
  - `GET|POST /apply`
  - `GET /my-leaves`
  - `POST /my-leaves/withdraw/<id>`
  - `GET /balance`

- **Manager**
  - `GET /manager`
  - `POST /manager/approve/<id>`
  - `POST /manager/reject/<id>`

- **Demo-only**
  - `POST /switch-user` retained only if demo mode enabled (default OFF)

### Authorization / Session
- Store `session["user_id"]` on login.
- Resolve current identity via join from `users -> employees`.
- Gate access with:
  - `login_required`: any authenticated user
  - `manager_required`: requires employee role `manager`

### CSRF
- Enable CSRF protection globally for all POST routes.
- Ensure every POST form includes `csrf_token`.

---

## 4.3 Service Layer Components

### Authentication logic (minimal)
- Fetch user by username from `users`.
- Validate password hash.
- Return user + linked employee record for context.

### Leave request business services
- **Apply Leave**
  - Validate input fields (existing rules)
  - New: prevent overlaps with existing **Pending** or **Approved** requests for same employee
  - Insert new request as **Pending**
  - Existing: calculate leave days and enforce annual balance constraints (re-checked at approval time)

- **Manager Decision (Approve/Reject)**
  - Only applicable to **Pending** requests
  - Approve: optional comment; re-check balance; write audit fields
  - Reject: **comment required**; write audit fields

- **Withdraw Leave**
  - Employee may withdraw only own **Pending** requests
  - Set status to `Withdrawn`
  - Withdrawn requests do not appear in pending manager list

---

## 4.4 Database Components

### Tables (target)
- **employees** (existing)
- **users** (new)
  - credentials + link to employee identity
- **leave_requests** (extended)
  - add audit fields and support `Withdrawn` status

### Schema management approach
- `database.init_db()` remains the single entry-point for schema creation and upgrades.
- Per approval: `init_db()` may **rebuild** `leave_requests` to extend CHECK constraint and add audit fields when needed.

---

## 5. System Communication & Data Flow (HLD)

### 5.1 Login (Employee/Manager)
1. User requests `/login`
2. Submits credentials via POST
3. Server validates and sets `session["user_id"]`
4. User is redirected to home

### 5.2 Apply Leave (Employee)
1. User opens `/apply`
2. Submits leave request via POST with CSRF token
3. Service validates:
   - dates and reason
   - overlap against Pending/Approved
   - balance rule (existing)
4. Request stored as Pending

### 5.3 Manager Review (Manager)
1. Manager opens `/manager` to view Pending requests
2. For a request:
   - Approve: POST with optional comment + CSRF
   - Reject: POST with **required** comment + CSRF
3. Service updates status and stores audit details (reviewer, timestamp, comment)

### 5.4 Withdraw (Employee)
1. Employee opens `/my-leaves`
2. Withdraws a Pending request via POST + CSRF
3. Service verifies ownership and status, then updates to Withdrawn

---

## 6. Authentication & Authorization (HLD)

### Authentication mechanism
- Username/password stored in `users` with hashed passwords.
- Server-side session stores authenticated `user_id`.

### RBAC rules
- **Employee**:
  - Allowed: apply, view own leaves, view balance, withdraw own pending
- **Manager**:
  - Allowed: employee actions + manager review/approve/reject
  - Manager-only endpoints hard-gated server-side

---

## 7. Security Considerations (HLD)

- **CSRF protection** enabled globally; all state-changing operations require CSRF token.
- **Password hashing** (Werkzeug) — never store plaintext passwords.
- **Authorization checks** server-side:
  - Ownership validation for withdrawal
  - Role validation for manager endpoints
- **Input validation** on all form fields including manager comments.
- **Session security**: use Flask `SECRET_KEY` (production-grade secret management is out-of-scope but recommended).

---

## 8. External Integrations
- None.

---

## 9. Human Review Notes / Confirmed Decisions

Confirmed:
- `/switch-user` exists only in **demo mode**; default OFF.
- Manager rejection requires a comment (client + server validation).
- Allowed to rebuild `leave_requests` table in `init_db()` to extend status CHECK and add columns.
