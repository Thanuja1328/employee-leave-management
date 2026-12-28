# Application Analysis Report (as-is implementation)

> **Scope & evidence**: This report is based strictly on repository artifacts: `app.py`, `leave_service.py`, `database.py`, `templates/*.html`, `README`. It does **not** claim runtime verification or executed tests.  
> **Non-evidence documents**: `docs/requirements.md` and `docs/impl-plan.md` exist but are treated as proposals; the findings below reflect only the **current implemented behavior**.  
> **Traceability**: Each section includes references to the specific files that substantiate it.

---

## 1) As-is Architecture (evidence-based)

### 1.1 High-level design

| Layer | What it does (as implemented) | Evidence |
|---|---|---|
| Web layer (Flask) | Routes, session identity selection, renders templates, handles form submissions | `app.py` |
| Service layer | Business rules/validation (leave type/date/reason/balance), apply + status update operations | `leave_service.py` |
| Data layer (SQLite) | Schema creation/seed data, DB access helpers/queries | `database.py` |
| Presentation (Jinja templates) | Minimal forms and listings; manager actions as POST forms; no CSRF tokens visible | `templates/*.html` |

### 1.2 Flask routes & responsibilities

> Routes listed below are derived from route handlers present in `app.py`.

| Route | Methods | Purpose | Access control (as-is) | Evidence |
|---|---:|---|---|---|
| `/` | GET | Home/dashboard-style page showing current session user + navigation | No real auth; session-based identity | `app.py`, `templates/*.html` |
| `/switch-user` | POST | Sets `session["employee_id"]` based on selected employee | No auth; any visitor can switch | `app.py`, template form in `templates/*.html` |
| `/apply` | GET, POST | Show leave form + create new leave request (`Pending`) | Session-based employee identity | `app.py`, `leave_service.py`, `templates/apply.html` (if present) |
| `/my-leaves` | GET | Lists current employee’s leave requests | Session-based employee identity | `app.py`, `templates/*.html` |
| `/balance` | GET | Computes used/remaining leave based on approved requests | Session-based employee identity | `app.py`, `leave_service.py` |
| `/manager` | GET | Lists pending requests for manager review | Role check for `manager` | `app.py`, `templates/manager.html` (if present) |
| `/manager/approve/<id>` | POST | Approves a pending request | Role check for `manager` | `app.py`, `leave_service.py`, `templates/manager*.html` |
| `/manager/reject/<id>` | POST | Rejects a pending request | Role check for `manager` | `app.py`, `leave_service.py`, `templates/manager*.html` |

**Session identity model (as-is)**  
- The app simulates identity by storing a selected `employee_id` in the session; when missing, it defaults to employee id `1`.  
- Role is read from `employees.role`.  
**Evidence**: `app.py` (session usage + user switch handler + role check).

### 1.3 Service layer responsibilities

| Service function / responsibility | What it enforces | Evidence |
|---|---|---|
| Input validation for leave application | Leave type allowed list; date parsing; start date not in past; end date after start; reason required and max length | `leave_service.py` |
| Apply leave | Employee existence; day calculation from date range; remaining balance check; inserts `Pending` request | `leave_service.py`, `database.py` |
| Update status (approve/reject) | Status validity; request existence; only `Pending` can transition; on approval, re-check remaining balance | `leave_service.py`, route handlers in `app.py` |

### 1.4 SQLite schema (as implemented)

> Schema details reflect table creation/seed logic in `database.py`.

#### `employees`
| Column | Type/constraints | Notes |
|---|---|---|
| `id` | PK | Integer primary key |
| `name` | NOT NULL | Display name |
| `role` | CHECK-like constraint to `employee`/`manager` (as implemented) | Used for manager gate |
| `annual_leave_quota` | Default 20 | Used in balance computation |

**Seeded sample users** (per initialization code) include two employees and one manager.  
**Evidence**: `database.py`

#### `leave_requests`
| Column | Type/constraints | Notes |
|---|---|---|
| `id` | PK | Integer primary key |
| `employee_id` | FK -> `employees.id` | Owner of request |
| `leave_type` | TEXT | Must be one of a small set (validated in service) |
| `start_date`, `end_date` | TEXT | Stored as string; parsed in Python |
| `days` | INTEGER | Inclusive date range days |
| `reason` | TEXT | Validated max length |
| `status` | TEXT | `Pending`/`Approved`/`Rejected` |
| `created_at` | default local datetime | Basic request timestamp |

**Not present (as-is)**: reviewer metadata (who/when), manager comments, cancellation state, indexes beyond PK.  
**Evidence**: `database.py`, downstream usage in `app.py`/`leave_service.py`.

---

## 2) Existing Functionality (what the app currently does)

### 2.1 Identity / role simulation
- A dropdown (or similar UI) allows switching between seeded employees.
- The selected user is stored in session; the app reads role from DB to permit manager views.
- If no user selected, defaults to employee id `1`.

**Evidence**: `app.py`, template(s) containing the switch-user form in `templates/*.html`.

### 2.2 Employee capabilities
- Apply for leave with leave type, start/end dates, and reason.
- View “my leaves” history/list.
- View computed leave balance (used vs remaining) based on approved leave requests and the employee’s annual quota.

**Evidence**: `app.py` routes for `/apply`, `/my-leaves`, `/balance`; validation and balance logic in `leave_service.py`; UI in `templates/*.html`.

### 2.3 Manager capabilities
- View a list of pending leave requests (includes employee information).
- Approve or reject pending requests via POST actions.
- Approval is blocked if remaining balance is insufficient (re-checked at decision time).

**Evidence**: `app.py` manager routes; `leave_service.py` status update; `templates/manager*.html`.

---

## 3) Missing Features (not implemented in repository)

> Items below are “missing” because there is no corresponding route/service/schema/template behavior found in the repository.

| Missing feature | Notes | Evidence basis |
|---|---|---|
| Real authentication (login/logout/password) | Identity is simulated by session switching | `app.py` (switch-user), no auth routes |
| CSRF protection | POST forms lack CSRF tokens; no Flask-WTF usage shown | `templates/*.html`, `app.py` |
| Leave overlap/conflict detection | No validation that requested range doesn’t overlap existing pending/approved requests | `leave_service.py` (no overlap check) |
| Request withdrawal/cancellation | No cancel/withdraw route/state | `app.py`, `database.py` |
| Editing pending leave requests | No edit route/form | `app.py`, `templates/*.html` |
| Approval audit trail | No `reviewed_by`, `reviewed_at`, manager comment fields | `database.py` |
| Weekend/holiday exclusion from day calculation | Days computed as inclusive range; no working-day logic found | `leave_service.py` |
| Per-leave-type quotas/policies | Single annual quota used; leave types exist but not for quota | `employees.annual_leave_quota`, `leave_service.py` |
| Centralized error pages | No explicit 404/500 handlers noted | `app.py` |
| Production-grade configuration | `SECRET_KEY` hardcoded; debug enabled in run configuration | `app.py` |

---

## 4) Functional & Technical Gaps

### 4.1 Functional gaps

| Gap | Impact | Evidence |
|---|---|---|
| Identity model is not real authentication | Any visitor can impersonate any employee/manager via switch | `app.py` |
| No overlap prevention | Conflicting leave can be created/approved | `leave_service.py` |
| No cancellation/withdrawal workflow | Users can’t correct mistakes without admin/DB edits | `app.py`, `database.py` |
| No audit fields for decisions | Lack of accountability / compliance traceability | `database.py` |
| Balance rules are simplistic | Single annual quota; doesn’t reflect leave-type policies | `employees.annual_leave_quota`, `leave_service.py` |
| No working-days calculation | Weekends are counted as leave days | `leave_service.py` |

### 4.2 Technical gaps

| Gap | Risk/Cost | Evidence |
|---|---|---|
| Hardcoded `SECRET_KEY` | Weak session integrity; insecure by default | `app.py` |
| `debug=True` run path | Increased attack surface; can leak sensitive info | `app.py` |
| No migrations | Schema evolution requires manual edits | `database.py` |
| Minimal structured logging/exception handling | Harder to diagnose DB/logic errors | `app.py`, `database.py` |
| Limited DB indexing strategy | Potential performance issues as data grows | `database.py` |

---

## 5) Validation & Error-handling Issues (as-is)

### 5.1 Validation rules implemented

| Validation | Behavior | Evidence |
|---|---|---|
| Leave type whitelist | Only specific types allowed (Annual/Sick/Casual) | `leave_service.py` |
| Date parsing & ordering | Parses `%Y-%m-%d`; end >= start | `leave_service.py` |
| Start date not in past | Rejects start dates before “today” | `leave_service.py` |
| Reason required + max length | Trims and enforces max length (500) | `leave_service.py` |
| Balance check | Requested days must be <= remaining | `leave_service.py` |
| Status update constraints | Only pending can be approved/rejected; approval re-checks balance | `leave_service.py` |

### 5.2 Validation gaps

| Issue | Outcome | Evidence |
|---|---|---|
| No overlap/conflict validation | Duplicate/overlapping requests possible | `leave_service.py` |
| Day calculation counts all days | Weekends/holidays not excluded | `leave_service.py` |
| No server-side CSRF validation | POST endpoints vulnerable to CSRF | `app.py`, `templates/*.html` |
| No explicit validation for employee ownership on status changes beyond role | Manager can act on any pending request (expected), but employee cannot manage their own requests beyond creation | `app.py` |

### 5.3 Error handling gaps

| Issue | What may happen | Evidence |
|---|---|---|
| No centralized error handlers | Raw errors or generic server errors may occur | `app.py` |
| Limited DB exception handling | DB failures likely bubble up or show minimal feedback | `database.py`, `app.py` |
| Validation feedback granularity unclear | Templates appear minimal; likely shows simple messages rather than field-level errors | `templates/*.html` |

---

## 6) Security & Usability Improvements (as-is findings)

### 6.1 Security posture (current)

| Area | As-is behavior | Evidence |
|---|---|---|
| Authentication | Not implemented; session-based “switch user” | `app.py` |
| Authorization | Manager pages gated by role from DB, but identity itself is not trustworthy | `app.py` |
| CSRF | No CSRF tokens in forms; no CSRF middleware | `templates/*.html`, `app.py` |
| Secrets/config | `SECRET_KEY` hardcoded | `app.py` |
| Debug mode | `debug=True` used in run path | `app.py` |

### 6.2 Usability observations (based on templates)

- Templates are minimal and form-driven; they appear “markdown-like” in simplicity and lack CSRF hidden inputs.
- Manager approve/reject actions are immediate POSTs (no confirmation/comment capture).
- Validation messages likely exist but may be generic (depends on template rendering).

**Evidence**: `templates/*.html`, route behavior in `app.py`.

---

## 7) Recommended Enhancements (prioritized)

> Enhancements below align strictly with gaps observed in the current repository. They include the previously identified enhancements (refreshed wording) and maintain evidence-based rationale.

| # | Enhancement | Priority | Business value | Traceability (why this is needed) |
|---:|---|---|---|---|
| 1 | Implement real authentication (login/logout) and session management (no “switch user” impersonation) | High | Prevents unauthorized access; foundational for protecting employee data and manager actions | Current identity is session-based switching: `app.py`, `templates/*.html` |
| 2 | Add CSRF protection for all POST forms (apply, switch-user, approve/reject) | High | Prevents cross-site request forgery leading to unauthorized submissions/approvals | POST forms have no CSRF tokens: `templates/*.html`; no CSRF handling in `app.py` |
| 3 | Add overlap/conflict validation for leave requests (Pending + Approved ranges) | High | Prevents scheduling conflicts and inconsistent leave records; reduces manager rework | No overlap logic in `leave_service.py` |
| 4 | Production hardening: read `SECRET_KEY` from environment; default debug off | High | Reduces risk of session compromise and production info leaks | Hardcoded secret + `debug=True`: `app.py` |
| 5 | Add approval audit trail: `reviewed_by`, `reviewed_at`, optional manager comment | Medium | Improves accountability/compliance and dispute resolution | Schema lacks review metadata: `database.py`; manager actions in `app.py` |
| 6 | Support employee withdrawal/cancellation (at least for `Pending`) | Medium | Matches real workflows; reduces manager/admin cleanup | No cancel route/state: `app.py`, `database.py` |
| 7 | Improve balance policy by leave type (separate quotas or rules) | Medium | Aligns with common HR policies; clearer expectations and fewer rejected requests | Single `annual_leave_quota`; leave types exist but not quota-scoped: `database.py`, `leave_service.py` |
| 8 | Exclude weekends (and optionally holidays) from day calculation | Medium | More accurate leave deduction; fewer corrections and disputes | Days computed by simple inclusive date range: `leave_service.py` |
| 9 | Centralize error handling (404/500) + user-friendly messages + basic logging | Low | Better reliability perception, faster troubleshooting | No explicit error handlers/logging patterns evident: `app.py` |
| 10 | Add safer DB operations and basic indexing strategy (e.g., on `employee_id`, `status`) | Low | Improves scalability and responsiveness as usage grows | No explicit indexing strategy apparent; query patterns involve status/employee filters: `database.py`, `app.py` |

---

## 8) Traceability Map (features → code)

| Feature/concern | Primary files |
|---|---|
| Routes, session identity switching, manager role gate, debug/secret config | `app.py` |
| Leave request validation, balance computation, status update constraints | `leave_service.py` |
| Schema creation, seed employees, persistence for leave requests | `database.py` |
| UI forms and listings; no CSRF tokens; minimal templates | `templates/*.html` |

---

## 9) Phase 1 status

**Phase 1 status**: This analysis document has been **generated** from current repository code and is **awaiting human approval** before proceeding to **Phase 2** changes/implementation.