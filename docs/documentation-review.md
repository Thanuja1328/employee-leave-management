# Documentation Review - Employee Leave Management System

Scope: compare the implemented code with the existing documentation in `docs/` and `README.md`.
Method: source files read directly (app.py, auth.py, database.py, leave_service.py, templates/base.html, templates/manager.html). No application code was changed.
Note: the skill's external `codemie` assistant was not used. The review was done from the workspace files.

## 1. Implementation Facts Used as the Reference

| Area | Current implementation |
|---|---|
| Config | `SECRET_KEY` from env, random fallback; `FLASK_DEBUG`, `SESSION_COOKIE_SECURE`, `LEAVE_DEMO_MODE`, `LEAVE_DB_PATH` |
| Session cookie | SameSite=Lax; Secure only when `SESSION_COOKIE_SECURE=1` |
| Users | Seeded only when `LEAVE_DEMO_MODE=1` (alice, bob, maria) |
| Login lockout | 5 failed attempts, 15 minute lock, stored in `login_failures` table |
| CSRF failure | Redirect to `index` if logged in, else `login`; single flash message |
| Demo switch | `POST /switch-user`, form field `user_id`; 404 when demo mode is off |
| Manager review | Form field `comment` (optional for approve, required for reject); reviewer role checked in service |
| Overlap | Service check plus `trg_leave_no_overlap` trigger |
| Quota | Service check plus `trg_leave_quota_on_approve` trigger |
| Debug | `app.run(debug=FLASK_DEBUG == "1")` |
| Auth helpers | `auth.find_user`, `auth.authenticate`, `auth.get_user_by_id`, `auth.list_users`, `auth.is_locked`, `auth.record_failed_login`, `auth.clear_failed_logins`, `auth.current_user` |
| Context processor | `current_user`, `demo_mode`, `demo_users` |
| Indexes | `idx_leave_employee_dates`, `idx_leave_status` |
| Tables | employees, users, leave_requests, login_failures (plus two triggers) |

## 2. Outdated Documentation

### 2.1 README.md (High)

| Location | Documented | Actual |
|---|---|---|
| Run section | DB created "with sample employees and users on first run" | Users are created only with `LEAVE_DEMO_MODE=1`. Without it, no login is possible. |
| Demo credentials | Shown without condition | Valid only when `LEAVE_DEMO_MODE=1` |
| Configuration | Not documented | `SECRET_KEY`, `FLASK_DEBUG`, `SESSION_COOKIE_SECURE`, `LEAVE_DB_PATH` are missing |
| Login | Not described | 5 failed attempts lock the username for 15 minutes |
| Tests | `python -m pytest` | Correct. The tests set `LEAVE_DEMO_MODE` through fixtures. |

### 2.2 docs/api-design.md (High)

| Section | Documented | Actual |
|---|---|---|
| 3.1, 3.2 POST `/login` | Failure renders login with error | Also "Too many failed attempts. Try again in 15 minutes." when locked |
| 3.3 POST `/switch-user` | Form field `employee_id` | Form field `user_id` |
| 3.9 POST `/manager/approve/<id>` | Form field `manager_comment` | Form field `comment` |
| 3.10 POST `/manager/reject/<id>` | Form field `manager_comment` (required) | Form field `comment`. Required rule enforced in service. |
| 3.10 failure message | `"Rejection comment is required."` | `"A comment is required when rejecting a request."` |
| 2.2 CSRF | All POSTs require token | Correct. Failure behavior (redirect target, single message) not documented. |
| 2.1 Authentication | Session key only | Cookie flags (SameSite=Lax, Secure via env) and lockout not documented |

### 2.3 docs/database-design.md (High)

| Section | Documented | Actual |
|---|---|---|
| 3.2 / 4 `users` FK | `ON DELETE CASCADE` | No cascade clause in [database.py](../database.py). No delete path exists, so the doc or the code must change. |
| 3.3 overlap | "query-based; optional index support" | Enforced by trigger `trg_leave_no_overlap` |
| 3.3 quota | Not documented | Enforced by trigger `trg_leave_quota_on_approve` |
| 4 indexes | `idx_leave_requests_employee_dates`, `idx_leave_requests_status` | `idx_leave_employee_dates`, `idx_leave_status` |
| 4 tables | employees, users, leave_requests | Also `login_failures` (username PK, failed_count, locked_until) |
| 1 scope | Schema changes only | Users are seeded only in demo mode (not documented) |

### 2.4 docs/lld.md (High)

| Section | Documented | Actual |
|---|---|---|
| 2.1.1 | `app.config["DEMO_MODE"] = False` | Module constant `DEMO_MODE` read from env |
| 2.1.3 | `get_current_user_context()` | `auth.current_user()` |
| 2.1.5 | Context exposes `current_employee`, `all_employees` | Exposes `current_user`, `demo_mode`, `demo_users` |
| 2.2.2 | `get_user_by_username`, `get_user_context`, `authenticate_user` | `auth.find_user`, `auth.get_user_by_id`, `auth.authenticate` |
| 2.2.3 | Overlap SQL with `NOT (end < ? OR start > ?)` | Equivalent `start <= ? AND end >= ?` in code, plus trigger |
| Whole document | - | The file ends in section 2.2.3. Sections for leave_service, database, auth, templates, and tests are missing. |

### 2.5 docs/hld.md (Medium)

| Section | Documented | Actual |
|---|---|---|
| 4.4 / 4.2 | Users seeded by init | Users seeded only in demo mode |
| 5.1 Login | Validate credentials | Also checks lockout and records failures |
| 7 Security | `SECRET_KEY` "production-grade management out of scope" | Env-based key with random fallback; cookie flags added |
| 4.4 Tables | employees, users, leave_requests | Missing `login_failures` and the two triggers |

### 2.6 docs/architecture.md (Medium)

| Section | Documented | Actual |
|---|---|---|
| 5.4 `database.py` | "seeds initial users mapped to employees" | Seeds users only in demo mode |
| 3.2 item 5 | Overlap detection in service layer only | Also enforced by trigger |
| 1 Scope | Production config management out of scope | Env-based config now exists. Scope statement should be updated. |
| 2.x As-is | Describes the pre-fix state | Historical snapshot. Keep, but label as as-is. |

### 2.7 docs/defect-report.md (High)

| Item | Documented | Actual |
|---|---|---|
| Status | All defects OPEN | Fixes applied in code. Test run needed to confirm. |
| Locations | Line numbers such as `app.py#L169`, `database.py#L143` | Stale after edits |
| D-02 fix | "fail at startup if missing" | Random fallback is implemented, not a startup failure (documented deviation) |
| D-08 / D-14 | Values proposed as assumptions | Implemented as N=5, 15 minutes, `LEAVE_DB_PATH` |
| Next steps | "No code will change until approval" | Outdated |

### 2.8 docs/test-report.md (High)

| Item | Documented | Actual |
|---|---|---|
| Results | 61 pass, 11 fail | Stale. Fixes were applied; the defect tests should now pass. Not verified in this review. |
| Coverage | 94.8% app, 98% total | Stale |
| "No application code was changed" | Stated | Stale |
| Test lists | 11 failing defect tests | Now expected to pass |

### 2.9 docs/test-cases.md (Medium)

| Item | Documented | Actual |
|---|---|---|
| TC-SEC-03, TC-SEC-04 | "new, expected to fail" | Fixes applied; status should be updated after a test run |

### 2.10 docs/test-strategy.md (Low)

| Section | Documented | Actual |
|---|---|---|
| Section on seed data (line 27) | Demo users seeded by `init_db()` | Seeded only when `LEAVE_DEMO_MODE=1`. Tests set it in the `db` fixture. |

### 2.11 Historical documents (no change proposed)

These describe the baseline at the time they were written. They are kept as records: `analysis.md`, `requirements.md`, `user-stories.md`, `impl-plan.md`, `design-review.md`, `code-review.md`. `code-review.md` D-02 recommends failing at startup, which differs from the implemented fallback. The defect report already records this.

## 3. Missing Technical Documentation

| Gap | Why it matters | Proposed document |
|---|---|---|
| Configuration reference (env vars) | Five env vars control security and runtime; none is documented | README section plus a table |
| Account provisioning | Without `LEAVE_DEMO_MODE=1` no user exists and nobody can log in. No admin path exists. | README note; defect/risk entry (open question OQ-02 in requirements) |
| Login lockout behavior | Users and operators need the policy and reset behavior | api-design section 2.1; README |
| Session cookie and CSRF failure behavior | Needed for deployment | api-design section 2.1, 2.2 |
| Schema triggers and `login_failures` | Invariants now live in the database | database-design sections 3, 4 |
| Test running notes | Fixtures set `LEAVE_DEMO_MODE`; a test-only env setup is needed | README Tests section |
| Change history | No changelog exists | docs/documentation-changelog.md (to be created after approval) |
| Deployment notes | SECRET_KEY, SESSION_COOKIE_SECURE, FLASK_DEBUG for production | README section |

## 4. Proposed Updates (awaiting approval)

No existing document has been changed. Each proposal below will overwrite or extend an existing file, so approval is needed first.

| # | File | Change | Risk |
|---|---|---|---|
| U-1 | README.md | Correct first-run and demo credential text; add configuration table, lockout note, test notes, and deployment note | Low |
| U-2 | docs/api-design.md | Fix form field names (`user_id`, `comment`), flash message text, lockout and cookie details | Low |
| U-3 | docs/database-design.md | Remove or correct `ON DELETE CASCADE`; fix index names; add `login_failures`, triggers, quota rule; note demo-only seeding | Low |
| U-4 | docs/lld.md | Correct function and config names; add missing sections for the current modules; complete the truncated document | Medium (largest edit) |
| U-5 | docs/hld.md | Update seeding, login flow, security section, table list | Low |
| U-6 | docs/architecture.md | Update seeding, overlap enforcement, scope statement; label section 2 as as-is | Low |
| U-7 | docs/defect-report.md | Change status to fixed-pending-verification; update line numbers and fix descriptions (D-02 fallback, D-08 values, D-14 name) | Low |
| U-8 | docs/test-report.md | Replace results with a new run (needs a test run first); remove "no application code changed" | Medium: needs a fresh run |
| U-9 | docs/test-cases.md | Update TC-SEC-03 / TC-SEC-04 status text after the run | Low |
| U-10 | docs/test-strategy.md | Update seed-data statement | Low |
| U-11 | docs/documentation-sync-report.md | New file: final sync summary (created after approval) | None |
| U-12 | docs/documentation-changelog.md | New file: list of doc changes (created after approval) | None |

## 5. Open Questions

1. Test status: the terminal shows the last pytest run exited with code 0, but the pass counts were not captured in this context. U-8 needs a fresh run. Should I run the suite before updating the test report?
2. Database-design FK: should I remove `ON DELETE CASCADE` from the doc (matches code) or add it to the code? This review proposes changing the doc only.
3. Account provisioning: the README will state that only demo accounts exist. Is that acceptable for now, or should a provisioning gap be recorded as an open item?
