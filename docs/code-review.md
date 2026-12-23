# Code Review Report: Employee Leave Management System

## Scope and method

- **Files reviewed:** [app.py](../app.py), [auth.py](../auth.py), [database.py](../database.py), [leave_service.py](../leave_service.py), [requirements.txt](../requirements.txt), [pytest.ini](../pytest.ini), and the `tests/` suite (52 tests, all passing).
- **Not reviewed:** `docs/requirements.md`. Requirement traceability is therefore not included.
- **Not run:** linters and coverage tools. Coverage was not measured because `pytest-cov` is not installed.
- **Source code:** not modified.

## Verdict

**Changes required.** Two critical issues (debug mode and hard-coded secret key) must be fixed before any deployment beyond a local demo.

## Summary

| ID | Severity | Title | Location |
|----|----------|-------|----------|
| D-01 | Critical | Debug mode enabled in entry point | [app.py](../app.py#L169) |
| D-02 | Critical | Hard-coded `SECRET_KEY` | [app.py](../app.py#L13) |
| D-03 | Major | Demo accounts seeded unconditionally | [database.py](../database.py#L15) |
| D-04 | Major | Race condition in leave application | [leave_service.py](../leave_service.py#L93) |
| D-05 | Major | Race condition in approval (balance check and update not atomic) | [leave_service.py](../leave_service.py#L156) |
| D-06 | Major | Lost update reported as success | [leave_service.py](../leave_service.py#L161) |
| D-07 | Major | Service layer does not enforce authorization | [leave_service.py](../leave_service.py#L140) |
| D-08 | Major | No login rate limiting | [app.py](../app.py#L41) |
| D-09 | Minor | Pending requests not counted against quota | [leave_service.py](../leave_service.py#L64) |
| D-10 | Minor | Duplicate flash message on CSRF failure | [app.py](../app.py#L29) |
| D-11 | Minor | Session cookie flags not configured | [app.py](../app.py#L13) |
| D-12 | Minor | Weekends and holidays counted as leave days | [leave_service.py](../leave_service.py#L22) |
| D-13 | Minor | Table name passed as an f-string parameter | [database.py](../database.py#L83) |
| D-14 | Minor | Fixed database path | [database.py](../database.py#L7) |
| D-15 | Minor | Per-query connections | [database.py](../database.py#L23) |
| D-16 | Minor | Missing docstrings and unused variables | multiple |

---

## Defects

### D-01: Debug mode enabled in entry point (Critical)

- **Location:** [app.py](../app.py#L169), `app.run(debug=True)`
- **Why it is a problem:** Flask's debugger exposes an interactive console that executes arbitrary Python code. Anyone who can reach the server, and knows or guesses the PIN, can run commands on the host. Debug mode also shows stack traces to users.
- **Recommended fix:** Read the setting from an environment variable, defaulting to off:
  ```python
  app.run(debug=os.environ.get("FLASK_DEBUG") == "1")
  ```
  For deployment, run the app under a WSGI server such as gunicorn or waitress.
- **Missing tests:**
  - Test that the debug flag defaults to off when the environment variable is absent.
  - Test that a 500 error response contains no stack trace.

### D-02: Hard-coded `SECRET_KEY` (Critical)

- **Location:** [app.py](../app.py#L13), `app.config["SECRET_KEY"] = "change-me-for-production"`
- **Why it is a problem:** Flask signs session cookies with this key. Anyone who knows it can forge a cookie containing any `user_id`, including a manager's, and gain full access. The value is in source control, so it is public.
- **Recommended fix:** Load the key from the environment and fail on startup when it is missing outside development:
  ```python
  secret = os.environ.get("SECRET_KEY")
  if not secret:
      if os.environ.get("FLASK_ENV") != "development":
          raise RuntimeError("SECRET_KEY must be set")
      secret = "dev-only-key"
  app.config["SECRET_KEY"] = secret
  ```
- **Missing tests:**
  - Test that app creation fails when `SECRET_KEY` is unset outside development.
  - Test that a session cookie signed with a different key is rejected.

### D-03: Demo accounts seeded unconditionally (Major)

- **Location:** [database.py](../database.py#L15) (`SEED_USERS`), seeded by `_seed_users` at [database.py](../database.py#L143), called from `init_db` at [database.py](../database.py#L156)
- **Why it is a problem:** Every database receives `maria/maria123` (a manager) and two employee accounts with known passwords, regardless of `LEAVE_DEMO_MODE`. Any deployed instance therefore has a known manager login.
- **Recommended fix:** Seed users only when demo mode is on, or require an administrator to create accounts with random passwords. The seeding path should also refuse to run when `DEMO_MODE` is off.
- **Missing tests:**
  - Test that `init_db()` creates no users when `LEAVE_DEMO_MODE` is unset.
  - Test that logging in with `maria/maria123` fails outside demo mode.

### D-04: Race condition in leave application (Major)

- **Location:** [leave_service.py](../leave_service.py#L93) (overlap check) and [leave_service.py](../leave_service.py#L103) (insert)
- **Why it is a problem:** The overlap and balance checks run as separate queries before the insert. Two concurrent submissions for the same dates can both pass the checks and both be inserted. The database has no unique or exclusion constraint to stop this.
- **Recommended fix:** Perform the checks and the insert inside one transaction started with `BEGIN IMMEDIATE`, so SQLite serializes writers. The connection helper must not autocommit between the statements.
- **Missing tests:**
  - Concurrent `apply_leave` calls for the same employee and overlapping dates. Exactly one should succeed.
  - Test that the insert is rolled back if the overlap check fails inside the transaction.

### D-05: Race condition in approval (Major)

- **Location:** [leave_service.py](../leave_service.py#L156) (balance check) and [leave_service.py](../leave_service.py#L161) (update)
- **Why it is a problem:** The balance is read, then the status is updated in a separate statement. Two managers approving two requests at the same time can each see enough balance, and the employee ends up over quota.
- **Recommended fix:** Do the balance read and the status update in one `BEGIN IMMEDIATE` transaction. Alternatively, recompute the balance in the `UPDATE` statement's `WHERE` clause.
- **Missing tests:**
  - Two concurrent approvals that together exceed the remaining balance. Only the first should succeed.

### D-06: Lost update reported as success (Major)

- **Location:** [leave_service.py](../leave_service.py#L161) (`execute`), [leave_service.py](../leave_service.py#L167) (return value)
- **Why it is a problem:** The `UPDATE ... WHERE status = 'Pending'` statement can change zero rows if another request decided the leave first. `execute` returns `rowcount`, but `update_leave_status` ignores it and always returns "Leave request approved." or "rejected." The manager is told the action succeeded when it did not.
- **Recommended fix:** Check the returned row count and return an error when it is 0:
  ```python
  changed = execute(...)
  if changed == 0:
      return False, "This request was already decided."
  ```
- **Missing tests:**
  - Call `update_leave_status` on a request whose status changes between the read and the update. The result should be a failure.
  - Test that the flash message on the manager page reflects the failure.

### D-07: Service layer does not enforce authorization (Major)

- **Location:** [leave_service.py](../leave_service.py#L140) (`update_leave_status`), [leave_service.py](../leave_service.py#L170) (`withdraw_leave`)
- **Why it is a problem:** Authorization exists only in the route decorators. The service functions accept any `reviewer_user_id` and do not check the reviewer's role. A future route, script, or test could approve leave as an employee without any check failing.
- **Recommended fix:** Pass the acting user's role into the service and check it there, for example `if reviewer_role != "manager": return False, "Not authorized."`. Keep the route decorators as the first layer.
- **Missing tests:**
  - Call `update_leave_status` directly with an employee's user ID. It should be refused.
  - Call `withdraw_leave` with an ID that belongs to a different employee at the service level, without going through the route.

### D-08: No login rate limiting (Major)

- **Location:** [app.py](../app.py#L41), `login()`
- **Why it is a problem:** There is no limit on failed login attempts. An attacker can try passwords against any account without restriction. This matters more once demo accounts are removed and real accounts exist.
- **Recommended fix:** Track failed attempts per username and per client address, and apply a temporary lockout or increasing delay. Flask-Limiter is one option; a simple in-memory counter is enough for a small deployment.
- **Missing tests:**
  - After N failed logins, the next attempt is refused even with the correct password.
  - The lockout expires after the configured interval.

### D-09: Pending requests not counted against quota (Minor)

- **Location:** [leave_service.py](../leave_service.py#L64) (`get_leave_balance`), [leave_service.py](../leave_service.py#L100) (check in `apply_leave`)
- **Why it is a problem:** Only approved days are subtracted from the quota. An employee can submit several pending requests whose total exceeds their balance. The excess is caught only at approval time, after the manager has already reviewed the requests.
- **Recommended fix:** Confirm the rule with the requirements. If pending days should reserve quota, subtract both pending and approved days when checking a new application, and keep approved-only logic for the approval check.
- **Missing tests:**
  - Two pending requests that together exceed the quota. The second should be refused at submission time, if that is the rule.

### D-10: Duplicate flash message on CSRF failure (Minor)

- **Location:** [app.py](../app.py#L29) (`handle_csrf_error`), redirects to `index`
- **Why it is a problem:** For a logged-out user, the handler flashes the CSRF message, redirects to `index`, which redirects to `login` and flashes "Please log in". The user sees two messages.
- **Recommended fix:** Redirect directly to `login` when no user is signed in, and to `index` otherwise.
- **Missing tests:**
  - A CSRF failure on the login form shows only the CSRF message.

### D-11: Session cookie flags not configured (Minor)

- **Location:** [app.py](../app.py#L13)
- **Why it is a problem:** `SESSION_COOKIE_SAMESITE` is not set, and `SESSION_COOKIE_SECURE` is not enabled. Without SameSite, cookies are sent on cross-site requests in some browsers, which weakens the CSRF defence. Without Secure, the cookie can be sent over plain HTTP.
- **Recommended fix:**
  ```python
  app.config.update(
      SESSION_COOKIE_HTTPONLY=True,
      SESSION_COOKIE_SAMESITE="Lax",
      SESSION_COOKIE_SECURE=os.environ.get("HTTPS_ONLY") == "1",
  )
  ```
- **Missing tests:**
  - Test that the session cookie carries `HttpOnly` and `SameSite=Lax`.

### D-12: Weekends and holidays counted as leave days (Minor)

- **Location:** [leave_service.py](../leave_service.py#L22) (`calculate_days`)
- **Why it is a problem:** Every calendar day in the range is counted. A request from Friday to Monday consumes three days even though only two are working days. This is correct only if the requirements define leave in calendar days.
- **Recommended fix:** Confirm with the requirements. If working days are intended, count Monday to Friday and exclude a configurable holiday list.
- **Missing tests:**
  - A request spanning a weekend should count only working days, if that rule is adopted.

### D-13: Table name passed as an f-string parameter (Minor)

- **Location:** [database.py](../database.py#L83) (`_create_leave_requests_table`)
- **Why it is a problem:** The function interpolates `table_name` into SQL. Both callers pass constants, so this is not currently exploitable, but the function invites misuse. SQLite cannot parameterize identifiers.
- **Recommended fix:** Remove the parameter and write the two table definitions explicitly, or validate `table_name` against an allowlist.
- **Missing tests:**
  - Test that passing a name outside the allowlist raises an error, if the allowlist approach is chosen.

### D-14: Fixed database path (Minor)

- **Location:** [database.py](../database.py#L7) (`DB_PATH`)
- **Why it is a problem:** The database always lives next to the code. Tests must monkeypatch a module global, and deployments cannot choose a location.
- **Recommended fix:** Read the path from an environment variable, with the current location as the default.
- **Missing tests:**
  - Test that setting the environment variable redirects all helpers to the new file.

### D-15: New connection per query (Minor)

- **Location:** [database.py](../database.py#L23) (`get_connection`), used by every helper
- **Why it is a problem:** Each query opens and closes a connection. Acceptable at this scale, but it adds overhead and prevents a single transaction from spanning several queries, which is also why D-04 and D-05 are hard to fix.
- **Recommended fix:** Keep one connection per request using Flask's `g` object, closed in `teardown_appcontext`. This also enables the transactions proposed in D-04 and D-05.
- **Missing tests:**
  - Test that a request uses one connection and that it is closed after the request.

### D-16: Missing docstrings and unused variables (Minor)

- **Location:** multiple. For example, `user = current_user()` in the `balance` route is used once.
- **Why it is a problem:** Public functions in the service and auth modules have no docstrings, which makes their error behaviour harder to understand. The unused assignments add noise.
- **Recommended fix:** Add one-line docstrings to public functions that describe their return shape. Inline single-use variables.
- **Missing tests:** None.

---

## Missing test cases (consolidated)

| Area | Missing test |
|------|--------------|
| Configuration | Debug mode is off by default |
| Configuration | App refuses to start without `SECRET_KEY` outside development |
| Configuration | Forged session cookie is rejected |
| Seeding | No users are created when demo mode is off |
| Seeding | `maria/maria123` cannot log in outside demo mode |
| Concurrency | Concurrent applications for overlapping dates: one succeeds |
| Concurrency | Concurrent approvals exceeding the balance: one succeeds |
| Concurrency | Approval of an already-decided request reports failure |
| Authorization | `update_leave_status` refuses a non-manager at the service level |
| Authorization | `withdraw_leave` refuses another employee's request at the service level |
| Rate limiting | Lockout after repeated failed logins, and expiry of the lockout |
| Quota | Pending requests exceeding the quota (depends on the rule chosen for D-09) |
| Session | Cookie carries `HttpOnly` and `SameSite=Lax` |
| CSRF | Login-form CSRF failure shows a single message |
| Calculation | Weekend handling (depends on the rule chosen for D-12) |
| Database | Connection-per-request and cleanup, if D-15 is adopted |

## Recommended order of work

1. D-01 and D-02: debug mode and secret key. Both are one-line changes with high impact.
2. D-03: gate demo seeding.
3. D-04, D-05, D-06: transactional writes and checking the row count. Add the concurrency tests together with the fix.
4. D-07 and D-08: service-level authorization and login rate limiting.
5. D-09 and D-12: resolve the business rules against `docs/requirements.md`, then implement.
6. Remaining minor items.
