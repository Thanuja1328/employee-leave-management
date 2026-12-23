# Test Report - Employee Leave Management System

Run date: 2026-12-23
Environment: Windows 11, Python 3.13.5, pytest 8.4.2, pytest-cov 7.1.0

## Commands

```powershell
python -m pytest -v --tb=short -rA
python -m pytest --cov=. --cov-report=term-missing --cov-report=json:coverage.json -q
```

## Summary

| Metric | Result |
|---|---|
| Total tests | 72 |
| Passed | 61 |
| Failed | 11 |
| Skipped | 0 |
| Errors | 0 |
| Duration | about 45 s |
| Application coverage (app.py, auth.py, database.py, leave_service.py) | 94.8% (312 / 329 statements) |
| TOTAL coverage (includes test files) | 98% (782 / 801 statements) |

No tests were skipped, marked xfail, or modified. The 11 failures are defect reproduction tests (see [defect-report.md](defect-report.md)). Failing tests are reported as failures and were not hidden.

The 72 tests are the 52 existing tests plus 20 new tests: 9 gap tests (all pass) and 11 defect reproduction tests (all fail).

## Unit Tests

| File | Tests | Passed | Failed |
|---|---|---|---|
| tests/test_leave_service.py | 11 | 11 | 0 |
| tests/test_overlap.py | 6 | 6 | 0 |
| tests/test_withdraw.py | 5 | 5 | 0 |
| tests/test_audit.py | 6 | 6 | 0 |
| tests/test_migration.py | 2 | 2 | 0 |
| tests/test_gap_coverage.py (unit tests: test_passwords_are_hashed, test_approval_rechecks_balance) | 2 | 2 | 0 |
| tests/test_defects.py (D-01, D-02, D-03, D-04, D-05, D-06, D-07, D-14) | 8 | 0 | 8 |

Subtotal: 40 tests, 32 passed, 8 failed.

## Integration Tests

| File | Tests | Passed | Failed |
|---|---|---|---|
| tests/test_auth.py | 12 | 12 | 0 |
| tests/test_csrf.py | 6 | 6 | 0 |
| tests/test_rbac.py | 4 | 4 | 0 |
| tests/test_gap_coverage.py (integration tests) | 7 | 7 | 0 |
| tests/test_defects.py (D-08, D-10, D-11) | 3 | 0 | 3 |

Subtotal: 32 tests, 29 passed, 3 failed.

Note: the unit/integration split is by test scope, not by pytest configuration.

## Failed Tests

All 11 failures are defect reproduction tests. Each one asserts the required behaviour, and each fails because the defect is still present in the code.

| Test | Defect | Failure |
|---|---|---|
| test_service_refuses_non_manager_review | D-07 | `assert not True`: an employee's request was approved through the service |
| test_csrf_failure_on_login_shows_single_message | D-10 | "Please log in" message also shown after the CSRF message |
| test_concurrent_overlapping_applications_one_succeeds | D-04 | Both overlapping applications succeeded |
| test_concurrent_approvals_cannot_exceed_balance | D-05 | Approved days total 22, quota is 20 |
| test_stale_approval_reports_failure | D-06 | Approval reported success on a withdrawn request and overwrote its status |
| test_entry_point_debug_is_off | D-01 | `app.run(debug=True)` in app.py |
| test_secret_key_is_not_hardcoded | D-02 | SECRET_KEY is the literal `change-me-for-production` |
| test_no_demo_users_outside_demo_mode | D-03 | 3 demo users seeded with demo mode off |
| test_repeated_failed_logins_are_throttled | D-08 | Correct password accepted after 5 failed attempts (200, expected redirect) |
| test_session_cookie_has_samesite_lax | D-11 | Session cookie has no SameSite=Lax |
| test_database_path_from_environment | D-14 | Database path is fixed in code and ignores the environment variable |

Test-to-defect detail, reproduction method, and proposed fixes are in [defect-report.md](defect-report.md).

## Coverage

```text
Name                          Stmts   Miss  Cover   Missing
-----------------------------------------------------------
app.py                          111      9    92%   80, 147-152, 158, 164, 168-169
auth.py                          43      1    98%   32
database.py                      69      0   100%
leave_service.py                106      7    93%   38, 56, 61, 82, 142, 152, 173
tests\conftest.py                36      0   100%
tests\test_audit.py              39      0   100%
tests\test_auth.py               41      0   100%
tests\test_csrf.py               40      0   100%
tests\test_defects.py           102      2    98%   115-116
tests\test_gap_coverage.py       64      0   100%
tests\test_leave_service.py      46      0   100%
tests\test_migration.py          19      0   100%
tests\test_overlap.py            31      0   100%
tests\test_rbac.py               22      0   100%
tests\test_withdraw.py           32      0   100%
-----------------------------------------------------------
TOTAL                           801     19    98%
```

Application code coverage (excluding tests): app.py 92%, auth.py 98%, database.py 100%, leave_service.py 93%. Combined: 94.8%.

### Uncovered Areas

- app.py line 80: unknown-user branch of `/switch-user` (demo mode).
- app.py lines 147-152: `review_request()` body. Only the CSRF-rejected path of approve and reject is exercised.
- app.py lines 158, 164: approve and reject route return statements.
- app.py lines 168-169: `__main__` entry point block.
- auth.py line 32: one authentication branch.
- leave_service.py lines 38, 56, 61, 82, 142, 152, 173: validation and status-transition branches.
- tests/test_defects.py lines 115-116: test code, not application code.

## Notes

- The earlier run (52 tests, 97.01%) counted a different statement base. The figures above come from this run only and are not comparable.
- Coverage thresholds are not defined in the project.
- No application code was changed in this run. Fixes for the failing defects require approval before being applied.
