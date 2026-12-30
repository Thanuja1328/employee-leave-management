# Employee Leave Management System — Dependency-Ordered Implementation Plan (Enhancements 1–5)

**Repo:** `leave-management-analysis`  
**Tech stack:** Flask 3.x, Jinja2 templates, SQLite (no migrations framework)  
**Source of truth:** `docs/analysis.md`, `docs/requirements.md` v0.2 (approved enhancements 1–5), `docs/user-stories.md`

---

## 1. Project overview
This plan upgrades the demo Leave Management web app to implement the approved enhancements (1–5) while keeping the codebase lightweight and consistent with the current stack:

1) **Authentication + RBAC** (replace demo “switch user” behavior with real login; protect routes; manager-only access)  
2) **CSRF protection** (all state-changing POST actions protected)  
3) **Overlapping leave request prevention** (block overlaps for Pending/Approved)  
4) **Manager review audit trail** (reviewer identity, timestamp, comment; display in UI)  
5) **Withdrawal/cancellation workflow** (employee can withdraw eligible requests)

The main goals are security, workflow integrity, and clear traceability of manager decisions.

---

## 2. Implementation scope

### 2.1 In scope (approved enhancements 1–5)
- **EPIC-1:** Authentication & RBAC (US-1.1 … US-1.5)
- **EPIC-2:** CSRF protection (US-2.1 … US-2.2)
- **EPIC-3:** Overlap validation (US-3.1)
- **EPIC-4:** Audit trail capture + display (US-4.1 … US-4.3)
- **EPIC-5:** Withdrawal/cancellation (US-5.1)

### 2.2 Out of scope (explicitly not approved)
- Production hardening / environment config overhaul
- Leave-type quotas/policies and accrual logic
- Weekend/holiday exclusion / working-day calendars
- Reporting/export
- Global error pages beyond CSRF-friendly handling

---

## 3. Technical approach

### 3.1 Authentication & RBAC
**Model**
- Add a `users` table with:
  - `id` INTEGER PRIMARY KEY
  - `username` TEXT UNIQUE NOT NULL
  - `password_hash` TEXT NOT NULL
  - `employee_id` INTEGER NOT NULL REFERENCES employees(id)

**Authentication**
- Implement username/password login using Werkzeug:
  - `werkzeug.security.generate_password_hash`
  - `werkzeug.security.check_password_hash`
- Store `session["user_id"]` on successful login.
- Remove reliance on demo `session["employee_id"]` identity selection.

**Authorization**
- Derive user role via joined `employees.role` (e.g., `Employee`, `Manager`).
- Add decorators:
  - `login_required` for protected routes
  - `manager_required` (composes `login_required`) for manager-only endpoints

**Protected routes**
- Require login for primary app pages:
  - `/` (home/dashboard)
  - `/apply`
  - `/my-leaves`
  - `/balance`
  - `/manager` (plus manager-only)

### 3.2 CSRF protection
- Add `Flask-WTF` and enable CSRF:
  - `from flask_wtf.csrf import CSRFProtect`
  - `CSRFProtect(app)`
- Include `{{ csrf_token() }}` in every POST form.
- Add CSRF error handler:
  - Flash a friendly message and redirect (or return 400 with friendly page, as consistent with existing patterns).

### 3.3 Overlapping leave detection
- Prevent submitting a request that overlaps existing requests with status **Pending** or **Approved**.
- Overlap rule (inclusive ranges):
  - Overlap exists if: `new_start <= existing_end AND new_end >= existing_start`
- Implement a service query helper:
  - `find_overlapping_requests(employee_id, start_date, end_date, statuses=("Pending","Approved"))`
- Enforce at apply-time validation; show clear error message in UI.

### 3.4 Audit trail (manager review)
Add fields to `leave_requests`:
- `reviewed_by_user_id` INTEGER REFERENCES users(id)
- `reviewed_at` TEXT (ISO timestamp)
- `manager_comment` TEXT

Service behavior:
- Update decision endpoints to write audit fields when approving/rejecting.
- Enforce immutability: do not allow updating a request that is not `Pending`.

Display:
- Employee leave history shows audit details for reviewed requests.
- Manager view optionally shows recent decisions or decision metadata where appropriate.

### 3.5 Withdrawal/cancellation lifecycle
- Allow employee to withdraw **own** leave request when status is **Pending** only.
- Implement a new status: `Withdrawn`.
- Manager pending queue should exclude `Withdrawn` (and typically excludes all non-Pending).

### 3.6 Database migration strategy (no migrations framework)
Implement idempotent schema updates in `database.init_db()` (or equivalent):
- Create `users` table if missing.
- Add new `leave_requests` columns if missing via `ALTER TABLE` guarded by column existence checks.
- Seed initial users mapped to seeded employees (document credentials).

Notes:
- Use SQLite `PRAGMA table_info(table_name)` to detect existing columns.
- Keep changes backward-compatible; safe to run multiple times.

---

## 4. Jira mapping model
No Jira project key is provided. Mapping is **User Story ↔ Task group** as defined in `docs/user-stories.md`.

- **Jira Story IDs:** US-1.1 … US-5.1
- Each story below includes: **Backend / Frontend / Database / Integration / Testing** tasks.

---

## 5. Task breakdown (dependency-ordered by story and cross-cutting tasks)

### CT-0 (Cross-cutting) — Baseline refactor boundaries and helpers
**Goal:** establish common helpers used across stories.

**Backend**
- Add `current_user()` helper:
  - Returns authenticated user + joined employee record (or `None` if logged out).
- Add consistent date parsing utility (ISO `YYYY-MM-DD`) shared between apply/overlap logic.

**Frontend**
- Ensure base template can render safely when no user is logged in.

**Testing**
- Add a small set of smoke tests to validate app loads with minimal configuration.

**Mapped stories:** supports US-1.1, US-1.3, US-3.1  
**Priority:** High  
**Estimated effort:** S (0.5–1 day)

---

### CT-1 (Cross-cutting) — Test harness and fixtures
**Goal:** enable reliable regression testing for security/workflow changes.

**Testing**
- Add `pytest` and Flask test client fixtures:
  - Create app factory or test configuration hooks (as aligned with current code)
  - Use temporary SQLite DB per test run (e.g., `tmp_path`)
  - `init_db()` invoked per test DB
- Add helper for login flow in tests.

**Backend**
- Ensure app can be configured for tests:
  - deterministic secret key
  - CSRF can be tested (do not disable globally; instead validate tokens in integration tests)

**Mapped stories:** all (enables US-2.2/US-1.3/US-1.4/US-5.1 tests)  
**Priority:** High  
**Estimated effort:** M (1–2 days)

---

### CT-2 (Cross-cutting) — DB migration/seed updates (idempotent)
**Goal:** implement schema changes without a migrations tool.

**Database**
- Create `users` table if missing.
- Add columns to `leave_requests` if missing:
  - `reviewed_by_user_id`
  - `reviewed_at`
  - `manager_comment`
- (Optional) Add index for overlap queries:
  - `CREATE INDEX IF NOT EXISTS idx_leave_requests_emp_dates ON leave_requests(employee_id, start_date, end_date)`

**Integration**
- Seed initial users for existing employees:
  - Map each seeded employee to a username/password.
  - Document seeded credentials in README or developer docs (as appropriate for this repo).

**Testing**
- DB init tests:
  - running `init_db()` twice is safe (no exceptions)
  - columns exist after initialization

**Mapped stories:** US-1.1, US-4.1, US-3.1  
**Priority:** High  
**Estimated effort:** M (1–2 days)

---

## EPIC-2 — CSRF Protection (do early to avoid rework)

### Jira: US-2.1 — CSRF tokens included in all POST forms
**Backend**
- Add `Flask-WTF` dependency and enable `CSRFProtect(app)`.
- Add `CSRFError` handler:
  - flash friendly message (e.g., “Security token expired. Please try again.”)
  - redirect to referer or a safe fallback route

**Frontend**
- Add `{{ csrf_token() }}` to every POST form:
  - Apply leave (`/apply`)
  - Approve/reject in manager UI
  - Login (`/login`) if POST
  - Logout (`/logout`)
  - Withdraw (`/my-leaves/withdraw/<id>`) (planned in US-5.1)

**Integration**
- Verify templates render tokens and forms remain functional.

**Testing**
- Template smoke tests that pages with forms include CSRF token.
- Ensure no CSRF errors occur when properly posting through the test client with token capture.

**Priority:** High  
**Estimated effort:** M (1–2 days)

---

### Jira: US-2.2 — CSRF validation enforced on POST endpoints
**Backend**
- Ensure all state-changing endpoints are POST-only and CSRF-protected:
  - `/apply`
  - `/manager/approve/<id>`
  - `/manager/reject/<id>`
  - `/logout`
  - `/my-leaves/withdraw/<id>`

**Testing**
- Negative tests: missing/invalid CSRF token for each endpoint:
  - request is rejected (400) or handled by CSRF error handler
  - verify no state change occurred

**Priority:** High  
**Estimated effort:** M (1–2 days)  
**Depends on:** US-2.1, CT-1

---

## EPIC-1 — Authentication & RBAC

### Jira: US-1.1 — Login to the system
**Database**
- Ensure `users` table exists (CT-2).
- Seed initial users for demo employees with hashed passwords.

**Backend**
- Add `/login` GET/POST:
  - Validate username/password required
  - Look up user by username
  - Verify password hash
  - Set `session["user_id"] = user.id`
  - Redirect to landing page
- Add `current_user()`:
  - Join `users` → `employees` to obtain role and employee info.
- Ensure legacy identity keys are ignored/removed.

**Frontend**
- Create/update `templates/login.html`:
  - username + password fields
  - form error handling and flash messages
- Update base navigation to show Login when logged out.

**Integration**
- Ensure all pages that require identity use `current_user()` and not legacy session keys.

**Testing**
- Integration tests:
  - valid login redirects and persists session
  - invalid credentials shows error
  - missing fields show validation errors

**Priority:** High  
**Estimated effort:** M (2–3 days)  
**Depends on:** CT-2, CT-1, US-2.1 (login form is POST)

---

### Jira: US-1.3 — Enforce authentication on protected routes
**Backend**
- Create `login_required` decorator:
  - if no authenticated user, redirect to `/login` with next parameter
- Apply to:
  - `/`, `/apply`, `/my-leaves`, `/balance`, `/manager`

**Frontend**
- Ensure templates do not assume user exists (null-safe).

**Integration**
- Context processor (if present) should not fail when logged out.

**Testing**
- Redirect tests:
  - unauthenticated user gets redirected to `/login` for each protected route
  - after login, access succeeds

**Priority:** High  
**Estimated effort:** S–M (1–2 days)  
**Depends on:** US-1.1

---

### Jira: US-1.4 — Enforce manager-only authorization for manager features
**Backend**
- Create `manager_required` decorator (uses `login_required`):
  - checks `current_user.employee.role == "Manager"` (or equivalent)
  - otherwise return 403 or redirect with flash “Not authorized”
- Apply to:
  - GET `/manager`
  - POST `/manager/approve/<id>`
  - POST `/manager/reject/<id>`

**Frontend**
- Show Manager nav link only when logged in and role is Manager.

**Integration**
- Add defense-in-depth: ensure service methods that change status are only called from manager-protected endpoints.

**Testing**
- Employee cannot access manager queue (403/redirect).
- Employee cannot approve/reject (403/redirect).

**Priority:** High  
**Estimated effort:** S (1 day)  
**Depends on:** US-1.3

---

### Jira: US-1.2 — Logout of the system
**Backend**
- Implement `/logout` POST:
  - `session.clear()` (or remove `user_id` specifically and any legacy keys)
  - redirect to `/login`

**Frontend**
- Add Logout button in nav as a POST form + CSRF token.

**Testing**
- After logout:
  - protected routes redirect to login
  - session no longer contains user id

**Priority:** High  
**Estimated effort:** S (0.5–1 day)  
**Depends on:** US-1.1, US-2.2

---

### Jira: US-1.5 — Remove or restrict “switch user”
**Backend**
- Remove `/switch-user` route (preferred) or restrict behind an explicit demo flag (default off).
- Remove any remaining use of `session["employee_id"]` for identity/authorization.

**Frontend**
- Remove switch-user dropdown/control from `base.html` (or show only when demo flag is explicitly enabled, labeled clearly as demo-only).

**Testing**
- Verify `/switch-user` returns 404 (or 403) in normal mode.
- Verify identity/authorization is exclusively based on `session["user_id"]`.

**Priority:** High  
**Estimated effort:** S (0.5–1 day)  
**Depends on:** US-1.1

---

## EPIC-3 — Overlapping Leave Prevention

### Jira: US-3.1 — Block overlapping leave submissions
**Backend**
- Add service function:
  - `find_overlapping_requests(employee_id, start_date, end_date, statuses=("Pending","Approved"))`
  - SQL overlap condition:
    - `start_date <= :new_end AND end_date >= :new_start`
  - filter by employee_id and statuses
- Integrate into apply-leave handler:
  - On submit, query overlaps; if any, reject with clear message and keep user inputs.

**Database**
- Optional index (if not already added in CT-2) for performance:
  - `(employee_id, start_date, end_date)`

**Frontend**
- Update Apply Leave page to display overlap validation message.

**Testing**
- Unit tests for overlap helper:
  - no overlap
  - exact boundary overlap (end == start)
  - containment overlap (new inside existing and vice versa)
- Integration test:
  - user cannot submit overlapping request when one is Pending/Approved
  - overlap with Rejected/Withdrawn does not block

**Priority:** High  
**Estimated effort:** M (1–2 days)  
**Depends on:** US-1.3 (for end-to-end), CT-1

---

## EPIC-4 — Review Audit Trail

### Jira: US-4.1 — Capture reviewer identity, time, and comment on approve/reject
**Database**
- Ensure new columns exist on `leave_requests` (CT-2):
  - `reviewed_by_user_id`, `reviewed_at`, `manager_comment`

**Backend**
- Update service for manager decisions:
  - `update_leave_status(request_id, status, reviewed_by_user_id, comment)`
  - Only allow transition when current status is `Pending`
  - On approve/reject:
    - set status
    - set `reviewed_by_user_id`
    - set `reviewed_at` to ISO timestamp
    - set `manager_comment` to provided comment (nullable allowed)
- Update approve/reject routes to pass manager user id and comment.

**Frontend**
- Update manager decision UI:
  - add comment input (per request row or modal-like pattern)
  - include CSRF token

**Testing**
- Verify audit fields saved on approve/reject.
- Verify decided requests cannot be re-decided (immutability):
  - second approve/reject attempt fails and does not modify audit fields.

**Priority:** Medium  
**Estimated effort:** M (2–3 days)  
**Depends on:** US-1.4, CT-2, US-2.2

---

### Jira: US-4.2 — Show audit details in employee leave history
**Backend**
- Extend “my leaves” query to include:
  - `reviewed_at`, `manager_comment`
  - reviewer display name (join users→employees, e.g., reviewer employee name or username)
- Ensure null-safe behavior for Pending/Withdrawn requests.

**Frontend**
- Update `templates/my_leaves.html`:
  - Show reviewer, review timestamp, and manager comment when status is Approved/Rejected.
  - Keep table readable; ensure escaping to prevent HTML injection.

**Testing**
- Integration test:
  - employee can see audit fields for a reviewed request
  - no audit info shown for Pending/Withdrawn

**Priority:** Medium  
**Estimated effort:** S–M (1–2 days)  
**Depends on:** US-4.1

---

### Jira: US-4.3 — Show audit details in manager views (where applicable)
**Backend**
- Option A (minimal): manager queue shows Pending only; show comment input for action, no audit needed there.
- Option B (expanded): add “recently reviewed” list or allow filtering; include audit fields.

Implement the option consistent with `docs/requirements.md` v0.2 and `docs/analysis.md` guidance; keep complexity low.

**Frontend**
- Update `templates/manager.html` accordingly:
  - Include audit details for reviewed items if displayed.
  - Ensure CSRF in all action forms.

**Testing**
- Manager page renders correctly and includes any audit data shown.
- Approve/reject still works with comments.

**Priority:** Medium  
**Estimated effort:** S–M (1–2 days)  
**Depends on:** US-4.1

---

## EPIC-5 — Withdrawal / Cancellation Workflow

### Jira: US-5.1 — Withdraw/cancel an eligible leave request
**Backend**
- Add service method `withdraw_leave(request_id, employee_id)`:
  - verify request exists
  - verify ownership (request.employee_id == employee_id)
  - verify eligibility (status == `Pending`)
  - update status to `Withdrawn`
  - do not set manager audit fields
- Add POST route `/my-leaves/withdraw/<id>` protected by `login_required`:
  - call service with current user’s employee_id
  - flash outcome message

**Frontend**
- Update `templates/my_leaves.html`:
  - Show Withdraw button only when request is Pending and belongs to the logged-in employee.
  - Use POST form + CSRF token + confirmation prompt (optional, lightweight).

**Integration**
- Ensure manager queue excludes Withdrawn requests (by filtering `status == Pending`).

**Testing**
- Integration tests:
  - employee can withdraw own Pending request
  - employee cannot withdraw Approved/Rejected
  - employee cannot withdraw another employee’s request
- CSRF negative test for withdraw endpoint.

**Priority:** Medium  
**Estimated effort:** M (1–2 days)  
**Depends on:** US-1.3, US-2.2

---

## 6. Task dependencies (summary)

### Hard dependencies
- **CT-1 (test harness)** should be done early to validate changes safely.
- **US-2.1 → US-2.2** (CSRF wiring before enforcement tests).
- **CT-2 (DB migration)** before:
  - US-1.1 (users table for login)
  - US-4.1 (audit columns)
- **US-1.1** before US-1.3/US-1.2/US-1.5.
- **US-1.3** before authorization-sensitive endpoints tests.
- **US-1.4** before US-4.1 (manager decision audit is manager-only).
- **US-4.1** before US-4.2/US-4.3.
- **US-2.2** before any POST endpoint is considered complete (approve/reject/logout/withdraw/apply).

### Suggested dependency order
1) CT-0 helpers baseline  
2) CT-1 test harness  
3) CT-2 DB migration/seed updates  
4) US-2.1 CSRF tokens in templates + CSRFProtect  
5) US-2.2 CSRF enforcement + negative tests  
6) US-1.1 login  
7) US-1.3 login_required for protected routes  
8) US-1.4 manager_required for manager features  
9) US-1.2 logout  
10) US-1.5 remove/restrict switch user  
11) US-3.1 overlap validation in apply flow  
12) US-4.1 audit capture on approve/reject  
13) US-4.2 audit display in employee view  
14) US-4.3 audit display in manager view (as chosen)  
15) US-5.1 withdraw workflow  
16) Regression/security pass

---

## 7. Priority and estimated effort (roll-up)

### High priority
- CT-1 Test harness (M)
- CT-2 DB migration/seed (M)
- US-2.1 CSRF tokens (M)
- US-2.2 CSRF enforcement (M)
- US-1.1 Login (M)
- US-1.3 Auth required (S–M)
- US-1.4 Manager-only (S)
- US-1.2 Logout (S)
- US-1.5 Remove switch user (S)
- US-3.1 Overlap prevention (M)

### Medium priority
- US-4.1 Audit capture (M)
- US-4.2 Audit display employee (S–M)
- US-4.3 Audit display manager (S–M)
- US-5.1 Withdraw workflow (M)

**Total estimated effort:** ~2–3 weeks for one engineer (depending on existing code cleanliness and test coverage).

---

## 8. Development sequence (dependency-ordered)
1) Implement CT-0 helper boundaries (`current_user`, date parsing)  
2) Implement CT-1 pytest harness + fixtures + minimal smoke tests  
3) Implement CT-2 idempotent schema migration + seed users (document credentials)  
4) Add CSRFProtect wiring (US-2.1) and update all templates’ POST forms  
5) Add CSRF enforcement tests + CSRF error handler (US-2.2)  
6) Implement login route + login template + session identity (US-1.1)  
7) Enforce login on protected routes (US-1.3)  
8) Enforce manager-only access on manager endpoints (US-1.4)  
9) Implement logout POST + nav update (US-1.2)  
10) Remove/restrict switch-user and legacy session identity (US-1.5)  
11) Add overlap validation service + apply integration + tests (US-3.1)  
12) Add manager comment input + audit capture + immutability rules (US-4.1)  
13) Display audit info on employee leave history (US-4.2)  
14) Optional manager-side audit display (US-4.3)  
15) Add withdrawal flow + eligibility checks + tests (US-5.1)  
16) Run full test suite + regression review + update docs

---

## 9. Testing approach

### 9.1 Unit tests (service layer)
- Overlap detection:
  - boundary conditions, inclusivity, status filtering
- Withdrawal rules:
  - ownership, pending-only, non-existent request handling
- Audit persistence:
  - on approve/reject, audit fields set correctly
  - immutability after decision

### 9.2 Integration tests (Flask client)
- Authentication:
  - login success/failure
  - protected route redirects when logged out
- Authorization:
  - employee cannot access manager endpoints
- CSRF:
  - each POST endpoint rejects missing/invalid token
  - successful POST includes valid token and changes state
- Workflow:
  - overlap prevents submit
  - withdraw works only when eligible

### 9.3 Template smoke tests
- Pages render for:
  - logged out (login page, safe nav)
  - logged in employee
  - logged in manager
- All forms include CSRF tokens.

---

## 10. Risks and mitigation

| Risk | Impact | Mitigation |
|---|---|---|
| No migrations framework | Schema drift or broken DB | Idempotent init/migration logic (CT-2); add DB init tests |
| CSRF touches many templates | Regressions in form submissions | Implement early (US-2.1) + integration tests (US-2.2) |
| AuthZ gaps on POST routes | Security vulnerabilities | Use decorators on every sensitive endpoint; add negative tests |
| Legacy “switch user” remnants | Incorrect identity, bypass RBAC | Remove endpoint; remove session employee_id usage; test for 404/403 |
| Workflow edge cases (overlap/withdraw) | Inconsistent request states | Enforce rules in service layer + unit tests |
| Audit fields partially filled | Loss of traceability | Ensure approve/reject always set reviewer + timestamp; make update atomic |

---

## 11. Deployment considerations
- SQLite DB (`leave.db`) must remain compatible:
  - initialization should add missing tables/columns without wiping data
- Document seeded credentials for local demo/testing.
- Ensure `SECRET_KEY` configured for sessions and CSRF.
- If running behind a reverse proxy, verify correct URL scheme for redirects (keep scope minimal; do not over-harden beyond requirements).

---

## 12. Git integration
- Branch naming suggestion: `enhancements-1-5-impl` (or similar)
- Commit strategy (recommended):
  1) `test: add pytest harness and fixtures (CT-1)`
  2) `db: idempotent init migration for users + audit fields (CT-2)`
  3) `security: add CSRF protection and template tokens (US-2.1)`
  4) `test: CSRF enforcement coverage (US-2.2)`
  5) `auth: add login/logout and session user identity (US-1.1, US-1.2)`
  6) `authz: enforce login_required and manager_required (US-1.3, US-1.4)`
  7) `cleanup: remove switch-user demo identity (US-1.5)`
  8) `leave: prevent overlapping requests (US-3.1)`
  9) `audit: capture and display manager review details (US-4.1–US-4.3)`
  10) `workflow: add withdrawal of pending leave (US-5.1)`
- Open PR targeting `main`:
  - include test results
  - include notes on seeded credentials and DB init behavior