# Employee Leave Management System — Implementation Plan (Enhancements 1–5)

**Repo:** `leave-management-analysis`  
**Tech stack:** Flask 3.x, Jinja2 templates, SQLite (no migrations framework today)  
**Scope source:** `docs/requirements.md` v0.2 (approved enhancements 1–5) + `docs/user-stories.md`

---

## 1. Project overview
This project upgrades a demo Leave Management web app to add:
1) real authentication + role-based access control (RBAC),
2) CSRF protection for all state-changing actions,
3) overlapping leave request prevention,
4) manager review audit trail (reviewer/time/comment),
5) employee withdrawal/cancellation workflow.

The current app uses a session-based “switch user” dropdown and has minimal security controls. Enhancements focus on security and workflow integrity while keeping the app lightweight.

---

## 2. Implementation scope

### In scope (approved)
- **EPIC-1:** Authentication & RBAC (US-1.1 … US-1.5)
- **EPIC-2:** CSRF protection (US-2.1 … US-2.2)
- **EPIC-3:** Overlap validation (US-3.1)
- **EPIC-4:** Audit trail capture + display (US-4.1 … US-4.3)
- **EPIC-5:** Withdrawal/cancellation (US-5.1)

### Out of scope (explicitly not approved)
- Production hardening/config management
- Leave-type quotas/policies
- Working-days/weekend/holiday exclusion
- Reporting/export
- Global error pages

---

## 3. Technical approach

### 3.1 Authentication & RBAC approach
**Approved approach (per plan):**
- Add a `users` table with `username`, `password_hash`, and `employee_id` (FK to `employees`).
- Implement username/password login using Werkzeug password hashing (`werkzeug.security.generate_password_hash`, `check_password_hash`).
- Store `session["user_id"]` after login.
- Derive role via joined `employees.role`.

### 3.2 CSRF approach
Use `Flask-WTF` / `WTForms` CSRF protection.
- Add `Flask-WTF` dependency and enable `CSRFProtect(app)`.
- Include `{{ csrf_token() }}` in every POST form.
- Handle CSRF errors with a user-friendly flash message.

### 3.3 Overlap detection policy
Recommended default policy: block overlaps against **Pending** and **Approved** requests (Rejected/Withdrawn do not block).

Overlap condition (inclusive ranges):
- overlap exists if: `new_start <= existing_end AND new_end >= existing_start`.

### 3.4 Withdrawal lifecycle
Recommended default:
- Allow withdrawal for **Pending** only.
- Use status: `Withdrawn`.

### 3.5 Audit trail fields
Add columns to `leave_requests`:
- `reviewed_by_user_id` (INTEGER FK to `users.id`)
- `reviewed_at` (TEXT ISO timestamp)
- `manager_comment` (TEXT)

### 3.6 Database migration strategy
No migration tool exists today. Provide a simple idempotent migration in `database.init_db()`:
- Create new tables if missing.
- `ALTER TABLE` for new columns if missing.

---

## 4. Jira mapping model
No Jira project keys were provided; this plan maps tasks to **Jira stories = User Stories** listed in `docs/user-stories.md`.

- **Jira Story = US-1.1** etc.
- Each task lists: **Backend / Frontend / Database / Integration / Testing**.

---

## 5. Detailed task breakdown (by Jira story)

### EPIC-1 — Authentication & RBAC (High)

#### Jira: US-1.1 — Login to the system (High)
**Backend development tasks**
- Implement `/login` GET/POST route: validate required fields, authenticate user, set session.
- Implement `current_user()` helper to load authenticated user + employee record.
- Add unauthenticated redirect to `/login` for protected pages (see US-1.3 tasks too).

**Frontend development tasks**
- Create `templates/login.html` with username/password fields, error rendering.
- Update `templates/base.html` nav to show Login link when logged out.

**Database tasks**
- Add `users` table:
  - `id` PK
  - `username` UNIQUE NOT NULL
  - `password_hash` NOT NULL
  - `employee_id` NOT NULL FK employees(id)
- Seed initial users for Alice/Bob/Maria.

**Integration tasks**
- Wire session user id → `employees` join used for role checks and display.
- Replace context processor/common template data to use authenticated user.

**Testing tasks**
- Integration tests:
  - valid login authenticates and redirects
  - invalid login shows error
  - missing fields show validation errors

**Dependencies**
- Auth decisions (implemented as username/password + seeded users).

**Priority:** High  
**Estimated effort:** M (2–3 days)

---

#### Jira: US-1.2 — Logout of the system (High)
**Backend development tasks**
- Implement `/logout` POST that clears session.

**Frontend development tasks**
- Add Logout button in nav (POST form + CSRF).

**Database tasks**
- None

**Integration tasks**
- Ensure logout clears `user_id` and any legacy session keys.

**Testing tasks**
- After logout, accessing protected routes redirects to login.

**Dependencies**
- Depends on: US-1.1, US-2.1/US-2.2.

**Priority:** High  
**Estimated effort:** S (0.5–1 day)

---

#### Jira: US-1.3 — Enforce authentication on protected routes (High)
**Backend development tasks**
- Create `login_required` decorator/guard.
- Apply to routes: `/`, `/apply`, `/my-leaves`, `/balance`, `/manager`.

**Frontend development tasks**
- Update templates to handle logged-out state safely.

**Database tasks**
- None

**Integration tasks**
- Ensure context processor doesn’t break when logged out.

**Testing tasks**
- Redirect tests for protected pages when unauthenticated.

**Dependencies**
- Depends on: US-1.1.

**Priority:** High  
**Estimated effort:** S–M (1–2 days)

---

#### Jira: US-1.4 — Enforce manager-only authorization for manager features (High)
**Backend development tasks**
- Create `manager_required` decorator (composes `login_required`).
- Enforce on:
  - GET `/manager`
  - POST `/manager/approve/<id>`
  - POST `/manager/reject/<id>`

**Frontend development tasks**
- Ensure Manager nav link only visible for manager role and safe when logged out.

**Database tasks**
- None

**Integration tasks**
- Defense in depth: ensure service layer updates are protected by role checks via route guard.

**Testing tasks**
- Employee cannot access manager queue.
- Employee cannot approve/reject.

**Dependencies**
- Depends on: US-1.1, US-1.3.

**Priority:** High  
**Estimated effort:** S (1 day)

---

#### Jira: US-1.5 — Remove or restrict “switch user” (High)
**Backend development tasks**
- Remove `/switch-user` endpoint OR restrict behind demo flag.
- Remove use of `session["employee_id"]` for identity.

**Frontend development tasks**
- Remove switch-user dropdown from `base.html` OR show only in demo mode with explicit labeling.

**Database tasks**
- None

**Integration tasks**
- Ensure all identity/role checks are based on authenticated session.

**Testing tasks**
- POST to `/switch-user` rejected/404 in non-demo mode.

**Dependencies**
- Depends on: US-1.1.

**Priority:** High  
**Estimated effort:** S (0.5–1 day)

---

### EPIC-2 — CSRF Protection (High)

#### Jira: US-2.1 — CSRF tokens included in all POST forms (High)
**Backend development tasks**
- Add CSRF library and app wiring (e.g., `CSRFProtect(app)`).
- Configure CSRF error handler to flash friendly message.

**Frontend development tasks**
- Add CSRF token field to forms:
  - Apply leave (`/apply`)
  - Approve/reject (`/manager`)
  - Login (`/login`) (if POST)
  - Logout (`/logout`)
  - Withdraw (`/my-leaves/withdraw/<id>`) (new)

**Database tasks**
- None

**Integration tasks**
- Ensure templates use correct token helper.

**Testing tasks**
- Template smoke tests: forms render token.

**Dependencies**
- None

**Priority:** High  
**Estimated effort:** M (1–2 days)

---

#### Jira: US-2.2 — CSRF validation enforced on POST endpoints (High)
**Backend development tasks**
- Ensure all POST routes are CSRF protected.
- Add friendly error on CSRF failure and ensure no state change.

**Frontend development tasks**
- Display flashed CSRF error messages.

**Database tasks**
- None

**Integration tasks**
- Validate existing POSTs:
  - `/apply`
  - `/manager/approve/<id>`
  - `/manager/reject/<id>`
  - `/logout`
  - `/my-leaves/withdraw/<id>` (new)

**Testing tasks**
- Negative tests for missing/invalid CSRF on each POST endpoint.

**Dependencies**
- Depends on: US-2.1.

**Priority:** High  
**Estimated effort:** M (1–2 days)

---

### EPIC-3 — Overlapping Leave Prevention (High)

#### Jira: US-3.1 — Block overlapping leave submissions (High)
**Backend development tasks**
- Add service function `find_overlapping_requests(employee_id, start_date, end_date, statuses)`.
- Integrate into apply-leave validation to block overlaps with clear error message.

**Frontend development tasks**
- Show overlap validation message on Apply Leave page.

**Database tasks**
- None required (query-based).
- Optional index: `leave_requests(employee_id, start_date, end_date)`.

**Integration tasks**
- Ensure date parsing uses consistent ISO format (`YYYY-MM-DD`).

**Testing tasks**
- Unit tests for overlap scenarios including boundary overlap.

**Dependencies**
- Depends on: US-1.1/US-1.3 for full end-to-end tests; service tests independent.

**Priority:** High  
**Estimated effort:** M (1–2 days)

---

### EPIC-4 — Review Audit Trail (Medium)

#### Jira: US-4.1 — Capture reviewer identity, time, and comment on approve/reject (Medium)
**Backend development tasks**
- Update service `update_leave_status(request_id, status, reviewed_by_user_id, comment)`.
- Enforce audit immutability for decided requests.
- Store `reviewed_at` at decision time.

**Frontend development tasks**
- Update manager decision UI to include comment input per request row for approve/reject.

**Database tasks**
- Add columns to `leave_requests`:
  - `reviewed_by_user_id` (FK `users.id`)
  - `reviewed_at`
  - `manager_comment`

**Integration tasks**
- Route handlers pass current manager identity to service.

**Testing tasks**
- Verify audit fields saved on approve/reject.
- Verify only Pending requests can be updated.

**Dependencies**
- Depends on: US-1.4 and DB migration tasks.

**Priority:** Medium  
**Estimated effort:** M (2–3 days)

---

#### Jira: US-4.2 — Show audit details in employee leave history (Medium)
**Backend development tasks**
- Extend employee leave history query to include audit fields and reviewer display name.

**Frontend development tasks**
- Update `templates/my_leaves.html` to show review info when status is Approved/Rejected.

**Database tasks**
- None beyond US-4.1.

**Integration tasks**
- Ensure safe rendering for null audit fields.

**Testing tasks**
- Integration test confirms audit fields appear for reviewed requests.

**Dependencies**
- Depends on: US-4.1.

**Priority:** Medium  
**Estimated effort:** S–M (1–2 days)

---

#### Jira: US-4.3 — Show audit details in manager views (where applicable) (Medium)
**Backend development tasks**
- Optionally add a “recently reviewed” section or expand manager view query.

**Frontend development tasks**
- Update `templates/manager.html` accordingly.

**Database tasks**
- None

**Integration tasks**
- Ensure approve/reject forms include comment and CSRF.

**Testing tasks**
- Manager view renders audit details where applicable.

**Dependencies**
- Depends on: US-4.1.

**Priority:** Medium  
**Estimated effort:** S–M (1–2 days)

---

### EPIC-5 — Withdrawal / Cancellation Workflow (Medium)

#### Jira: US-5.1 — Withdraw/cancel an eligible leave request (Medium)
**Backend development tasks**
- Add service method `withdraw_leave(request_id, employee_id)` enforcing:
  - ownership
  - eligibility (Pending only)
  - transition status to Withdrawn
- Add POST route `/my-leaves/withdraw/<id>`.

**Frontend development tasks**
- Add Withdraw button/action to `templates/my_leaves.html` (POST form + CSRF), shown only when eligible.

**Database tasks**
- Add new status value: `Withdrawn`.

**Integration tasks**
- Ensure manager pending query excludes Withdrawn.

**Testing tasks**
- Employee can withdraw own Pending request.
- Employee cannot withdraw Approved.
- Employee cannot withdraw others’ requests.

**Dependencies**
- Depends on: US-2.2, US-1.3.

**Priority:** Medium  
**Estimated effort:** M (1–2 days)

---

## 6. Cross-cutting technical tasks

### CT-1: Refactor session identity and context processor
- Replace `session["employee_id"]` usage with `session["user_id"]`.
- Ensure templates handle logged-out state.

**Mapped Jira stories:** US-1.1, US-1.3, US-1.5  
**Estimated effort:** M

### CT-2: Update seed data + init_db migration logic
- Add/seed `users`.
- Add idempotent `ALTER TABLE` changes.

**Mapped Jira stories:** US-1.1, US-4.1  
**Estimated effort:** M

### CT-3: Add test harness
Add:
- `pytest`
- Flask test client fixtures
- temporary sqlite DB per test run

**Mapped Jira stories:** all  
**Estimated effort:** M

---

## 7. Task dependencies

### Implementation dependency order
1. CT-3 test harness
2. US-2.1 CSRF wiring + template tokens
3. US-2.2 CSRF enforcement tests
4. CT-2 + US-1.1 users table + login
5. US-1.3 login required
6. US-1.4 manager required
7. US-1.2 logout
8. US-1.5 remove switch user
9. US-3.1 overlap validation
10. US-4.1 audit schema + capture
11. US-4.2 audit display (employee)
12. US-4.3 audit display (manager)
13. US-5.1 withdrawal
14. Regression and security pass

---

## 8. Testing approach
- **Unit tests (service layer):** overlap detection, withdrawal rules, audit persistence.
- **Integration tests (Flask client):** login/logout, auth redirect behavior, manager authorization, CSRF failures for each POST.
- **Template smoke tests:** pages render for logged-out/logged-in users.

---

## 9. Risks and mitigation
| Risk | Impact | Mitigation |
|---|---|---|
| No migration framework | schema drift / broken DB | idempotent init/migration; document DB reset fallback |
| CSRF touches many templates | regressions | do early + add tests for all POST endpoints |
| Authorization gaps on POST endpoints | security issue | apply decorators + test negative cases |
| Workflow edge cases (overlap/withdraw) | inconsistent state | enforce in service layer + unit tests |

---

## 10. Deployment considerations
- Keep SQLite `leave.db` compatible; init step must add missing tables/columns safely.
- Document seeded credentials for local demo.

---

## 11. Git integration
- Branch: `docs_analysis_report`
- Commit: add `docs/impl-plan.md`
- Push branch and open PR targeting `main`.
