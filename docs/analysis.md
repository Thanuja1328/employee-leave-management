# Application Analysis Report (as-is implementation)

> Scope & evidence: This report is based strictly on repository artifacts (`app.py`, `database.py`, `leave_service.py`, `templates/`, `README`). It does **not** claim any runtime verification or executed tests.  
> Note: `docs/requirements.md` and `docs/impl-plan.md` are present but are treated as **proposals**; the analysis below reflects the **current implemented behavior**.

---

## 1) Application Overview

This is a beginner-friendly Leave Management web application built with:

- **Flask** (server-side routing + HTML templates)
- **SQLite** (simple persistent storage)
- Minimal UI via **Jinja2 templates** (no SPA frontend)

Core concept: there is **no real authentication**; instead, identity is simulated by switching between seeded users via a dropdown, storing the selected employee in the session.

Primary capabilities include:

- Switch between sample users (session-based identity)
- Employees apply for leave
- Employees view their leave history
- Employees view leave balance based on approved leave
- Manager reviews pending requests and approves/rejects

---

## 2) Existing Functionality (what the app currently does)

### 2.1 User / Identity (session-based switching)
- **Switch user**: `POST /switch-user`
  - Sets `session["employee_id"]` if the employee exists.
  - If no session user is set, the application defaults to employee id `1`.
  - The user’s **role** is read from `employees.role` (`employee` or `manager`).

### 2.2 Leave application (Employee)
- **Apply leave**: `GET|POST /apply`
  - Employee submits:
    - leave type
    - start date
    - end date
    - reason
  - Service-layer validation enforces rules (see validations section).
  - Creates a record in `leave_requests` with `status = "Pending"`.

### 2.3 Employee views
- **My leaves**: `GET /my-leaves`
  - Lists leave requests for the current employee.
- **Balance**: `GET /balance`
  - Computes annual leave balance based on approved leave days and employee quota.

### 2.4 Manager review
- **Pending list**: `GET /manager`
  - Restricted by a role check (manager-only gate).
  - Shows all pending requests with employee name.
- **Approve**: `POST /manager/approve/<id>`
- **Reject**: `POST /manager/reject/<id>`
  - Only pending requests can be updated.
  - When approving, remaining balance is checked again.

---

## 3) Current Workflow (end-to-end flows)

### 3.1 Identity / role flow
1. User selects an employee from a dropdown.
2. `POST /switch-user` stores `employee_id` in session.
3. The app uses `employees.role` to determine whether manager pages are accessible.

### 3.2 Employee applies for leave
1. Employee navigates to `/apply`.
2. Submits leave request details.
3. Server validates:
   - input completeness
   - date format and ordering
   - start date not in the past
   - reason constraints
   - sufficient remaining leave balance
4. On success: request is stored as `Pending`.

### 3.3 Manager reviews and decides
1. Manager navigates to `/manager` and sees all `Pending` requests.
2. Approves or rejects via POST actions.
3. System enforces:
   - request exists
   - request status is still pending
   - status is valid
   - on approval: sufficient balance (re-checked)

### 3.4 Employee checks balance & history
- `/my-leaves` shows leave history for current employee.
- `/balance` computes used days (approved only) and remaining balance.

---

## 4) Data Model (SQLite)

### 4.1 `employees` table
Columns (as implemented):

- `id` (PK)
- `name` (NOT NULL)
- `role` (CHECK in `employee|manager`)
- `annual_leave_quota` (default 20)

Seeded employees (as indicated in code/DB initialization):

- Alice Johnson (employee)
- Bob Smith (employee)
- Maria Lopez (manager)

### 4.2 `leave_requests` table
Columns (as implemented):

- `id` (PK)
- `employee_id` (FK -> `employees.id`)
- `leave_type` (TEXT)
- `start_date` (TEXT)
- `end_date` (TEXT)
- `days` (INTEGER)
- `reason` (TEXT)
- `status` (`Pending` / `Approved` / `Rejected`)
- `created_at` default local datetime

Notes based on implementation:

- Dates are stored as text; calculations are done in Python at request time.
- There is no audit metadata (e.g., reviewed_by, reviewed_at).
- No cancellation/withdrawal state is represented in the schema.
- No explicit indexing strategy is evident from the basic SQLite usage.

---

## 5) Validations & Business Rules (as-is)

Validation is primarily enforced in `leave_service.py`.

### 5.1 Input validation (`validate_leave_input`)
Rules enforced:

- Leave type must be in: `("Annual", "Sick", "Casual")`
- Start date:
  - required
  - must parse as `%Y-%m-%d`
- End date:
  - required
  - must parse as `%Y-%m-%d`
- Start date cannot be in the past
- End date cannot be before start date
- Reason:
  - required
  - trimmed
  - max length 500

### 5.2 Applying leave (`apply_leave`)
Additional checks:

- Employee must exist
- Requested days (inclusive date range) must not exceed remaining balance

### 5.3 Updating status (`update_leave_status`)
Additional checks:

- Status must be valid (Approved/Rejected as applicable)
- Request must exist
- Only `Pending` requests can be updated
- When approving, remaining balance is checked again (prevents approval if insufficient balance due to intervening approvals)

---

## 6) Security Posture (as-is)

### 6.1 Authentication & authorization
- **No real authentication** (no login/password).
- Identity is **session-based user switching**, which is not secure for production.
- Manager endpoints rely on role checks, but overall identity model is not trustworthy.

### 6.2 CSRF protection
- POST endpoints do **not** appear to have CSRF protection.
  - `/switch-user`
  - `/apply`
  - `/manager/approve/<id>`
  - `/manager/reject/<id>`

### 6.3 Session / secret management
- `SECRET_KEY` is hardcoded as `"change-me-for-production"` (insecure for production).
- Debug configuration may be enabled when running via `__main__` (as typical in simple Flask demos).

### 6.4 Data validation / injection risk
- The app uses SQLite helpers; parameterization details depend on `database.py`.
- Even with parameterized SQL, lack of auth and CSRF are higher risk than injection in this context.

---

## 7) Error Handling & Observability (as-is)

- No centralized error pages are evident (e.g., custom 404/500).
- Database operations appear straightforward; repository likely lacks structured exception handling around DB errors.
- Form validation errors are handled by service-level validation, but user-facing error messaging depends on template rendering patterns (likely minimal).

---

## 8) Usability & UI Notes (as-is)

Based on templates and behavior:

- Basic HTML forms and lists; suitable for a demo.
- User identity is visible via a dropdown switch mechanism.
- Validation feedback may be present but likely minimal and not field-specific.
- Manager actions are direct POST operations; no mention of confirmation prompts or comment fields.

---

## 9) Identified Gaps (Functional & Technical)

### 9.1 Functional gaps
- **No real authentication**; session-based switching is not a secure identity model.
- **No CSRF** protection on POST forms.
- **No overlap/conflict validation**: employees can request leave overlapping existing pending/approved requests.
- Leave balance logic uses a **single annual quota** and does not distinguish between leave types for quota/usage.
- No cancellation/withdrawal of leave requests by employees.
- No editing of pending requests.
- No manager audit trail (who approved/rejected, when, and optional rationale).
- Day calculation includes all days in range (inclusive); **no weekend/holiday exclusions**.

### 9.2 Technical gaps
- `SECRET_KEY` hardcoded; not using environment-based config.
- Debug mode may be enabled in `__main__` run path.
- No migration strategy for schema evolution (manual changes only).
- Limited structured logging / error handling around database failures.

---

## 10) Recommended Enhancements (prioritized)

> Recommendations below are based on what is currently missing from the as-is codebase and do not assume already-implemented features.

### Enhancement 1: Implement real authentication (login/logout) + role-based access control
- **Priority:** High  
- **What:** Replace session “switch user” with authentication; enforce role checks server-side for manager routes.  
- **Business value:** Prevents unauthorized access and protects employee data; necessary baseline for production use.

### Enhancement 2: Add CSRF protection to all POST endpoints
- **Priority:** High  
- **What:** Add CSRF tokens to forms (e.g., Flask-WTF or custom token pattern) for `/apply`, `/switch-user`, and manager approve/reject actions.  
- **Business value:** Mitigates request forgery that could submit or approve/reject leave without user intent.

### Enhancement 3: Add overlap/conflict validation for leave requests
- **Priority:** High  
- **What:** Prevent submission of leave that overlaps an employee’s existing `Pending` or `Approved` leave ranges.  
- **Business value:** Reduces scheduling/payroll conflicts and improves data integrity; reduces manager back-and-forth.

### Enhancement 4: Add approval audit trail (reviewed_by, reviewed_at, optional manager comment)
- **Priority:** Medium  
- **What:** Extend schema and update manager actions to store who decided, when, and an optional reason/comment. Display in employee history.  
- **Business value:** Improves accountability and supports dispute resolution and audit/compliance needs.

### Enhancement 5: Support leave withdrawal/cancellation by employees (at least for Pending)
- **Priority:** Medium  
- **What:** Allow employees to withdraw their own pending requests; optionally define rules for cancellation of approved leave.  
- **Business value:** Matches real workflows and reduces manager/admin workload from manual cleanup.

### Enhancement 6: Improve leave balance rules by leave type (quota & usage)
- **Priority:** Medium  
- **What:** Track quotas separately per leave type (Annual/Sick/Casual) or add policy rules to compute balance by type.  
- **Business value:** Aligns with common HR policies; improves accuracy of approvals and employee expectations.

### Enhancement 7: Exclude weekends (and optionally holidays) from day calculation
- **Priority:** Medium  
- **What:** Calculate working days rather than inclusive calendar days; optionally maintain a holiday list/table.  
- **Business value:** Prevents incorrect leave deductions and reduces correction requests.

### Enhancement 8: Add centralized error pages and safer DB exception handling
- **Priority:** Low  
- **What:** Add Flask error handlers (404/500), improve DB error handling with user-friendly messages and logging.  
- **Business value:** Improves reliability perception and reduces support/debug time.

### Enhancement 9: Production hardening (configuration via environment, disable debug)
- **Priority:** High  
- **What:** Load `SECRET_KEY` and environment config from env vars; ensure debug is off by default outside dev.  
- **Business value:** Reduces risk of secret leakage and production incidents; basic security hygiene.

---

## 11) Summary

As implemented, the application provides a functional demo of leave request submission and manager approval using Flask + SQLite, with basic validation and balance checks. The most significant gaps are **lack of real authentication**, **lack of CSRF protection**, and **absence of overlap checks/audit trail**, which are key for correctness and security. The proposed docs (`docs/requirements.md`, `docs/impl-plan.md`) may outline future improvements, but the current implementation remains a simple, educational baseline.