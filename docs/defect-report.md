# Defect Report - Employee Leave Management System

Source: code-review findings in [code-review.md](code-review.md), confirmed by the test run in [test-report.md](test-report.md).
Status: all defects below are OPEN. No application code has been changed. Fixes are proposed and require approval before they are applied.

Severity is the proposed rating for triage. Ratings were assigned in this report and are not from the code review.

## Failing Defects (automated reproduction tests)

| ID | Title | Severity | Location | Reproduction test | Observed result | Proposed fix |
|---|---|---|---|---|---|---|
| D-01 | Debug mode enabled in entry point | High | [app.py](app.py#L169) | test_entry_point_debug_is_off | `app.run(debug=True)` | Read debug from an environment variable, default off: `app.run(debug=os.environ.get("FLASK_DEBUG") == "1")` |
| D-02 | Hard-coded SECRET_KEY | High | [app.py](app.py#L13) | test_secret_key_is_not_hardcoded | Key is `change-me-for-production` | Load from `SECRET_KEY` environment variable and fail at startup if missing |
| D-03 | Demo users seeded outside demo mode | High | [database.py](database.py#L143) | test_no_demo_users_outside_demo_mode | 3 users (alice, bob, maria) with known passwords created on every `init_db()` | Seed demo users only when `LEAVE_DEMO_MODE=1`, or move seeding to an explicit script |
| D-04 | Overlap check and insert are not atomic | Medium | [leave_service.py](leave_service.py#L79) | test_concurrent_overlapping_applications_one_succeeds | Two overlapping applications both succeed | Run check and insert in one transaction (`BEGIN IMMEDIATE`), or add a database-level overlap guard |
| D-05 | Balance check and approval are not atomic | High | [leave_service.py](leave_service.py#L140) | test_concurrent_approvals_cannot_exceed_balance | Approved days total 22 against a quota of 20 | Re-check balance and update status in the same write transaction |
| D-06 | Approval UPDATE ignores status and rowcount | Medium | [leave_service.py](leave_service.py#L162) | test_stale_approval_reports_failure | A withdrawn request is approved and its status overwritten | Use `UPDATE ... WHERE id = ? AND status = 'Pending'`, check rowcount, return failure when 0 |
| D-07 | No role check in service layer | High | [leave_service.py](leave_service.py#L140) | test_service_refuses_non_manager_review | Employee account approves its own request through the service | Check the reviewer's role (Manager) inside `update_leave_status` and return failure otherwise |
| D-08 | No throttling on failed logins | Medium | [app.py](app.py#L41) | test_repeated_failed_logins_are_throttled | Correct password accepted after 5 wrong attempts | Track failures per username; lock for a period after N failures. N=5 is an assumed policy, to be confirmed |
| D-10 | Double message on CSRF failure at login | Low | [app.py](app.py#L29) | test_csrf_failure_on_login_shows_single_message | Two messages shown ("session expired" and "Please log in") | Redirect CSRF failures on login to the login page, with a single flash message |
| D-11 | Session cookie SameSite not set | Medium | [app.py](app.py#L13) | test_session_cookie_has_samesite_lax | Session cookie has no SameSite attribute | Set `SESSION_COOKIE_SAMESITE = "Lax"` and `SESSION_COOKIE_SECURE = True` in production |
| D-14 | Database path fixed in code | Low | [database.py](database.py#L6) | test_database_path_from_environment | `DB_PATH` ignores the environment | Read `LEAVE_DB_PATH` from the environment, falling back to the current default. The variable name is an assumed contract |

## Not Automated

| ID | Title | Reason |
|---|---|---|
| D-09 | Pending requests and quota | Requirements do not state whether pending days reserve quota. Decision needed before a test can be written |
| D-12 | Weekend and holiday exclusion | Out of scope per requirements, which count calendar days. Decision needed |
| D-13 | Table name built with f-string | Internal helper with a fixed caller. No observable behaviour to test. Low priority |
| D-15 | New database connection per call | Design choice with no functional impact in this scope |
| D-16 | Missing docstrings | Style item |

## Correction to Earlier Status

The earlier summary stated that the code-review findings were addressed. The current code does not contain the fixes for D-01 to D-08, D-10, D-11, D-13, and D-14. Each one is confirmed by a failing test above or by code reading (D-13).

## Next Steps

1. Review this report and the proposed fixes.
2. Approve or amend each fix. No code will change until approval is given.
3. After fixes are approved and applied, rerun the suite. The defect tests must pass without any change to the tests.
