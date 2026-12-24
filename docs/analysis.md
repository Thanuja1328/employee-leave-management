# Leave Management App — As‑Is Analysis (from current repository code)

This document describes the application **as it exists in the repository today**, based strictly on the current code in:

- `app.py`
- `leave_service.py`
- `database.py`
- `templates/*`

No features are assumed beyond what is implemented in those files.

---

## 1) Application Overview (as‑is)

This is a simple Leave Management web application built with **Flask** and **SQLite**. It uses a **session-based “switch user”** mechanism (via a dropdown) to simulate identity for demo purposes rather than implementing real authentication.

Supported roles and flows:

- **Employee**
  - Apply for leave
  - View personal leave request history
  - View leave balance (based on annual quota minus approved leave usage)
- **Manager**
  - View pending leave requests
  - Approve or reject pending leave requests

Data is persisted to a local SQLite database, with minimal schema and simple business logic validations implemented in a service layer.

---

## 2) Existing Functionalities (as‑is)

### 2.1 User / Identity (session-based switching)

- **Switch user**: `POST /switch-user`
  - Updates `session["employee_id"]` if the selected employee exists in the database.
  - If no employee is set in session, it defaults to employee id `1` (based on app behavior).
- “Role” is read from `employees.role` (`employee` or `manager`) and used to gate manager views.

**Important note:** This is not real authentication. There is no password/login; the dropdown is the identity mechanism.

---

### 2.2 Leave application

- **Apply for leave**: `GET|POST /apply`
  - Employee submits:
    - `leave_type`
    - `start_date`
    - `end_date`
    - `reason`
  - Validation and business rules are enforced in `leave_service.py`.
  - On success, a row is inserted into `leave_requests` with:
    - `status = "Pending"`
    - calculated `days` for the inclusive range (as implemented)
    - created timestamp via database default

---

### 2.3 Employee views

- **My leaves (history)**: `GET /my-leaves`
  - Displays leave requests for the current session employee.

- **Balance**: `GET /balance`
  - Computes leave balance based on:
    - employee’s `annual_leave_quota`
    - total approved leave days deducted from quota (as implemented in service)
  - Returned as a simple computed view; not a stored balance ledger.

---

### 2.4 Manager review

- **Pending requests list**: `GET /manager`
  - Manager-only route gate based on employee role.
  - Displays pending requests (with employee names joined in view).

- **Approve request**: `POST /manager/approve/<id>`
- **Reject request**: `POST /manager/reject/<id>`
  - Only requests with `status="Pending"` can be updated.
  - Approvals re-check remaining balance before approving.

---

## 3) Data Model (SQLite) (as‑is)

### 3.1 `employees`

Columns (as implemented/used):

- `id` (PK)
- `name` (NOT NULL)
- `role` (expected values: `employee` or `manager`)
- `annual_leave_quota` (default used by app; example value 20)

Seeded sample employees (as per current repository behavior):

- Alice Johnson (employee)
- Bob Smith (employee)
- Maria Lopez (manager)

---

### 3.2 `leave_requests`

Columns (as implemented/used):

- `id` (PK)
- `employee_id` (FK to employees.id)
- `leave_type` (TEXT)
- `start_date` (TEXT, stored as `YYYY-MM-DD`)
- `end_date` (TEXT, stored as `YYYY-MM-DD`)
- `days` (INTEGER, computed at request time, stored)
- `reason` (TEXT)
- `status` (`Pending` / `Approved` / `Rejected`)
- `created_at` (defaults to local datetime in SQLite)

**Notes (as‑is):**
- Dates are stored as text and parsed in Python for validation/calculation.
- There are no audit columns (reviewer identity, review timestamp, comments).
- There is no status lifecycle beyond Pending/Approved/Rejected.
- No cancellation/withdrawal state exists.

---

## 4) Validation Rules (as‑is)

### 4.1 Validations in `leave_service.validate_leave_input()`

- Leave type must be one of:
  - `Annual`, `Sick`, `Casual`
- `start_date`:
  - required
  - must parse as `%Y-%m-%d`
- `end_date`:
  - required
  - must parse as `%Y-%m-%d`
- Start date cannot be in the past
- End date cannot be before start date
- `reason`:
  - required
  - trimmed
  - max length 500

---

### 4.2 Additional checks in `apply_leave()`

- Employee must exist
- Requested days (inclusive date range) must not exceed remaining balance (annual quota minus approved usage)

---

### 4.3 Additional checks in `update_leave_status()`

- Only valid statuses are accepted
- Leave request must exist
- Only pending requests can be updated
- When approving, remaining balance is re-checked

---

## 5) Missing Features (based on current code)

The following capabilities are **not present** in the repository as implemented:

### 5.1 Authentication & authorization
- No login/logout (no usernames/passwords).
- No secure authorization beyond session switching and a role check.
- No admin/user management controls.

### 5.2 CSRF protection
- No CSRF tokens on POST forms:
  - `/switch-user`
  - `/apply`
  - `/manager/approve/<id>`
  - `/manager/reject/<id>`

### 5.3 Leave policy depth
- Single annual quota applied uniformly.
- No per-type quotas (Sick/Casual do not have separate balance).
- No carry-forward, accrual, pro-rating, caps, etc.

### 5.4 Request lifecycle features
- No cancellation/withdrawal by employee.
- No edit/resubmit of pending requests.
- No manager comments or decision reason.
- No “reviewed_at / reviewed_by” audit trail.

### 5.5 Conflict checks / calendar logic
- No overlap detection for leave requests (pending/approved).
- No weekend/holiday exclusion from day calculations.
- No working-days policy toggle.

### 5.6 Operational capabilities
- No reporting, filtering, export (CSV/PDF).
- No notifications (email/in-app) on submit/approval/rejection.
- No attachments or supporting documents upload.

---

## 6) Functional & Technical Gaps (as‑is)

### 6.1 Functional gaps
- Identity model is **non-secure** (any user can switch to any other user).
- Role enforcement is minimal and based on the selected session employee.
- Leave balance logic is simplistic and likely not aligned to real HR policy (single annual quota, inclusive day counting).
- No mechanism to prevent duplicates or overlapping requests.
- No auditability for managerial decisions.

### 6.2 Technical gaps
- `SECRET_KEY` is hardcoded (`"change-me-for-production"`), which is not production-safe.
- App is run with `debug=True` in `__main__` (not production-safe).
- SQLite access is straightforward but lacks:
  - structured error handling (user-friendly errors)
  - migrations strategy (schema changes are manual)
- Limited centralized error pages (no custom 404/500 handling visible from current code).
- Validation feedback in templates appears minimal; user experience may be basic (based on current templates’ simplicity).

---

## 7) Validation & Error-Handling Issues Observed

Based on current implementation patterns:

- **No CSRF validation** for any POST route.
- **Inclusive date range day calculation** does not exclude weekends/holidays.
- **No overlap validation**: employees can submit leave that overlaps existing pending or approved leave.
- **Potential template fragility**:
  - Balance view assumes `get_leave_balance()` returns expected structure; if employee data is missing, templates may not handle gracefully (the app typically enforces existence via switch-user, but it’s not defensive everywhere).
- **Database exceptions**:
  - Database helper calls do not clearly wrap/translate sqlite exceptions into user-friendly messages or error pages.
- **Input normalization**:
  - Leave type is validated by strict membership; UX could degrade if the form submits different casing/values.

---

## 8) Security & Usability Improvements (high-level, as implied by current code)

### 8.1 Security improvements needed
- Replace switch-user with real authentication.
- Add CSRF protection across all forms and state-changing routes.
- Harden configuration:
  - environment-driven secret key
  - disable debug in production
- Enforce authorization server-side with a robust decorator/middleware approach (not just UI gating).

### 8.2 Usability improvements needed
- Improve form UX:
  - show field-specific validation errors
  - preserve entered values on error consistently
- Improve manager workflow:
  - confirmation prompts for approve/reject
  - optional decision comments
- Improve list views:
  - filtering, sorting, clearer status display and request details

---

## 9) Recommended Enhancements (prioritized, with business value)

At least six enhancements are listed below. Priorities reflect production-readiness, risk, and user value.

### Enhancement 1: Implement real authentication (login/logout) and secure session management
**Priority:** High  
**What:** Replace “switch user” with a proper login system (even basic username/password with hashing), add logout, and secure session handling.  
**Business value:** Prevents impersonation and unauthorized access to employee data; baseline requirement for trust and compliance.

---

### Enhancement 2: Add role-based access control enforcement (server-side)
**Priority:** High  
**What:** Introduce decorators like `@login_required` and `@manager_required` and enforce them on manager endpoints and any sensitive views.  
**Business value:** Reduces risk of privilege escalation and protects managerial functions from misuse.

---

### Enhancement 3: Add CSRF protection to all POST endpoints
**Priority:** High  
**What:** Use Flask-WTF or a simple CSRF token pattern across:
- `/apply`
- `/switch-user` (or replaced login)
- manager approve/reject routes  
**Business value:** Prevents cross-site request forgery that could submit leave or change approvals without user intent.

---

### Enhancement 4: Add overlap/conflict validation for leave requests
**Priority:** High  
**What:** Block submission of leave that overlaps an employee’s existing `Pending` or `Approved` requests (date range overlap).  
**Business value:** Prevents scheduling conflicts and reduces managerial overhead resolving duplicates.

---

### Enhancement 5: Add approval audit trail (reviewed_by, reviewed_at, decision comments)
**Priority:** Medium  
**What:** Extend `leave_requests` with reviewer metadata and optional manager notes; display them in employee history and manager pages.  
**Business value:** Improves accountability, supports dispute resolution, and strengthens governance.

---

### Enhancement 6: Support employee withdrawal/cancellation of requests
**Priority:** Medium  
**What:** Allow employees to withdraw pending requests; optionally introduce rules for canceling approved leave (with manager approval if needed).  
**Business value:** Reflects real-world workflow changes, reduces manual manager/HR intervention.

---

### Enhancement 7: Improve leave policy model (quotas by leave type)
**Priority:** Medium  
**What:** Track and enforce separate quotas for Annual/Sick/Casual (or configurable policy table), and compute balances per type.  
**Business value:** Aligns the system to common HR policies and avoids incorrect deductions.

---

### Enhancement 8: Add error handling + user-friendly error pages and logging
**Priority:** Low  
**What:** Implement global exception handling, custom 404/500 templates, and structured logging around database operations.  
**Business value:** Improves reliability perception, reduces support effort, and speeds debugging when issues occur.

---

### Enhancement 9: Add manager reporting (filters and CSV export)
**Priority:** Low  
**What:** Provide filters by date/status/type/employee and add CSV export of leave requests.  
**Business value:** Enables operational reporting and audit support without manual copying.

---

### Enhancement 10: Production hardening (config via environment, debug off)
**Priority:** High  
**What:** Move `SECRET_KEY` and environment settings to environment variables; disable debug by default; add instance config pattern.  
**Business value:** Reduces risk of session compromise and sensitive data exposure; required for production deployment hygiene.

---

## 10) Summary

As implemented, the app is a functional demo of leave submission and manager review with basic validations and SQLite persistence. The primary constraints are the lack of real authentication, lack of CSRF protection, limited leave policy depth, and missing workflow and audit features. The recommended enhancements focus first on security and correctness (auth, CSRF, RBAC, overlap checks), then on governance and usability (audit trail, cancellation, better policies, reporting).