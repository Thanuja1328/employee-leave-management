# Target System Architecture — Employee Leave Management (Enhancements 1–5)

## 1. Purpose / Scope

This document defines the **target architecture** for implementing the **approved enhancements 1–5**:

1) Authentication + RBAC (replace “switch user”)  
2) CSRF protection on all state-changing actions  
3) Prevent overlapping leave requests  
4) Add manager review audit trail (reviewer/time/comment)  
5) Allow employee withdrawal of eligible requests

**Out of scope** (explicitly not approved): production hardening/config management, leave policy by type, weekend/holiday exclusion, reporting/export, global error pages.

---

## 2. Existing Architecture Assessment (As-Is)

### 2.1 High-level structure
- **Frontend:** Server-rendered **Jinja2 templates**, forms POST directly to Flask endpoints.
- **Backend:** Single Flask app in `app.py` with route handlers.
- **Service layer:** `leave_service.py` contains validation + business rules and uses DB helpers.
- **Database layer:** `database.py` provides simple SQLite helpers (`fetch_one`, `fetch_all`, `execute`) and `init_db()` creates tables and seeds `employees`.

### 2.2 Identity / Access (current issues)
- “Authentication” is **session-based employee switching** via `/switch-user` storing `session["employee_id"]`.
- Default fallback identity is employee id `1`.
- Manager authorization is only checked by verifying `employees.role == 'manager'`, but identity is not secure.

### 2.3 Current workflows (routes)
- `GET /` Home
- `GET|POST /apply` Apply leave (creates Pending request)
- `GET /my-leaves` Employee history
- `GET /balance` Balance summary
- `GET /manager` Pending approvals queue (manager-gated)
- `POST /manager/approve/<id>` approve
- `POST /manager/reject/<id>` reject
- `POST /switch-user` change identity (insecure; must be removed/restricted)

### 2.4 Current database schema
- `employees(id, name, role, annual_leave_quota)`
- `leave_requests(id, employee_id, leave_type, start_date, end_date, days, reason, status, created_at)`
- Status values enforced: Pending/Approved/Rejected

### 2.5 Key gaps vs approved scope
- No login/logout; no user credentials.
- No CSRF protection.
- No overlap validation.
- No audit trail fields for decisions.
- No withdrawal/cancellation status or endpoint.

---

## 3. Proposed Target Architecture (To-Be)

### 3.1 Architectural style
Maintain the current lightweight architecture (Flask + Jinja + SQLite) with clearer separation:
- **Route layer** (Flask controllers): auth guards, request handling, rendering, flash messages.
- **Service layer**: business logic + validation + permissions checks for operations.
- **Data access layer**: keep `database.py` helpers, extend with migration-safe schema initialization.

No additional frameworks beyond what’s approved:
- `Flask-WTF` for CSRF
- `Werkzeug` password hashing (already available with Flask dependency)

### 3.2 Key architectural changes
1) Replace identity model:
   - Introduce `users` table and use `session["user_id"]` as authenticated principal.
   - Derive role from linked `employees.role`.

2) Add centralized auth helpers/decorators:
   - `current_user()` (loads user + employee context)
   - `login_required` decorator
   - `manager_required` decorator

3) Enable CSRF protection:
   - Configure `CSRFProtect(app)`
   - Insert `{{ csrf_token() }}` into all POST forms

4) Extend leave request lifecycle & metadata:
   - Add `Withdrawn` status
   - Add audit fields: `reviewed_by_user_id`, `reviewed_at`, `manager_comment`

5) Add overlap detection:
   - Service function queries leave_requests for overlaps for same employee
   - Policy: block overlaps with **Pending** and **Approved**

---

## 4. Technology Stack (Target)

### Backend
- Python 3.x
- Flask 3.x
- Jinja2 templates
- Werkzeug security utilities (password hashing)

### Frontend
- HTML + Jinja2 templates
- Minimal CSS (`static/css/style.css`)

### Database
- SQLite (`leave.db`)
- No migration framework; **idempotent migrations** in `database.init_db()`

### Security
- Session cookies (Flask session)
- CSRF protection via Flask-WTF CSRFProtect

---

## 5. Target Components & Responsibilities

## 5.1 Frontend components (templates)
**Existing templates (to update):**
- `templates/base.html`
  - Remove “switch user” UI in non-demo mode
  - Show Login when logged out; show Logout when logged in
  - Show Manager link only when logged in and role=manager
  - Display flash messages

- `templates/apply_leave.html`
  - Add CSRF token field
  - Display validation errors including overlap errors

- `templates/manager.html`
  - Convert Approve/Reject actions into POST forms with CSRF tokens
  - Add comment input to approve/reject actions (reject requires comment)

- `templates/my_leaves.html`
  - Show audit details for Approved/Rejected items (reviewed_by, reviewed_at, comment)
  - Add Withdraw action for eligible Pending requests (POST + CSRF)

**New template:**
- `templates/login.html`
  - Username + password fields, error rendering
  - POST protected by CSRF

## 5.2 Backend components (Flask app)
**`app.py` (controller layer):**
- Add routes:
  - `GET|POST /login`
  - `POST /logout`
  - `POST /my-leaves/withdraw/<id>`

- Update existing routes:
  - Apply `login_required` to protected pages:
    - `/`, `/apply`, `/my-leaves`, `/balance`, `/manager`
  - Apply `manager_required` to:
    - `GET /manager`
    - `POST /manager/approve/<id>`
    - `POST /manager/reject/<id>`

- Remove or restrict `/switch-user`:
  - Kept only behind demo flag (default OFF)

**Auth helpers**
- `current_user()` returns login `user` + linked `employee` record.
- Guards redirect to `/login` when unauthenticated; manager guard blocks non-managers.

## 5.3 Service layer (business logic)
**`leave_service.py` enhancements:**
- Auth helpers:
  - get user by username
  - validate password and return user context

- Leave lifecycle enhancements:
  - Add status `Withdrawn`
  - Overlap detection for Pending/Approved
  - Update approve/reject to capture reviewer/time/comment; reject comment required

- Withdrawal:
  - Withdraw Pending-only; set status Withdrawn

## 5.4 Database components
**`database.py` responsibilities:**
- Continue DB helpers.
- Update `init_db()` to:
  - create `users`
  - rebuild `leave_requests` when needed (approved)
  - seed initial users mapped to employees

---

## 6. Data Flow (Key Use Cases)

### 6.1 Login
1. `GET /login` returns login form with CSRF token
2. `POST /login` validates credentials
3. On success: set `session["user_id"]`
4. Redirect to `/`

### 6.2 Access protected route
1. User requests `/my-leaves`
2. If not logged in → redirect `/login`
3. Else resolve user context and render

### 6.3 Apply leave + overlap check
1. `GET /apply` form (CSRF)
2. `POST /apply` with leave details + CSRF
3. Validate input + overlap + balance
4. Insert leave request as Pending

### 6.4 Manager approve/reject with audit
1. `GET /manager` shows pending list
2. `POST /manager/approve/<id>` optional comment
3. `POST /manager/reject/<id>` required comment
4. Service updates status and writes audit fields

### 6.5 Employee withdraw pending
1. `GET /my-leaves` shows Withdraw button on Pending
2. `POST /my-leaves/withdraw/<id>` sets status Withdrawn
3. Withdrawn excluded from manager pending

---

## 7. Mermaid Architecture Diagram (Target)

```mermaid
flowchart TB
  subgraph Browser["Browser (Employee/Manager)"]
    UI["Jinja2 Templates\n(base, login, apply, my_leaves, manager, balance)"]
  end

  subgraph FlaskApp["Flask Application"]
    Routes["Routes/Controllers\n(app.py)\n/login /logout\n/apply /my-leaves /balance\n/manager approve/reject\n/my-leaves/withdraw"]
    Guards["Auth Guards\nlogin_required\nmanager_required\ncurrent_user()"]
    CSRF["CSRFProtect\n(Flask-WTF)"]
    Service["Service Layer\n(leave_service.py + auth helpers)\n- validations\n- overlap check\n- audit capture\n- withdraw rules"]
    DAL["DB Helper Layer\n(database.py)\nget_connection/fetch/execute\ninit_db + idempotent migrations"]
  end

  subgraph DB["SQLite (leave.db)"]
    TEmployees["employees"]
    TUsers["users"]
    TLeaveReq["leave_requests\n+ reviewed_by_user_id\n+ reviewed_at\n+ manager_comment\n+ status=Withdrawn"]
  end

  UI -->|GET/POST (HTML forms)| Routes
  Routes --> Guards
  Routes --> CSRF
  Routes --> Service
  Guards --> Service
  CSRF --> Routes

  Service --> DAL
  DAL --> TEmployees
  DAL --> TUsers
  DAL --> TLeaveReq
