# Test Strategy - Employee Leave Management System

**Scope:** Enhancements 1-5 (`docs/requirements.md` v0.2) and the code-review findings D-01 to D-16 (`docs/code-review.md`).
**Tool:** pytest 8.x with pytest-cov. Configuration in `pytest.ini` (`pythonpath = .`, `testpaths = tests`).

## 1. Objectives

- Verify every approved user story (US-1.1 to US-5.1) and its Gherkin acceptance criteria.
- Verify the business rules BR-001 to BR-008 and the non-functional requirements that are testable (NFR-001 to NFR-007).
- Reproduce each code-review defect that is still present as an automated test, so its status is visible in every run.
- Report results without skipping, hiding, or weakening failing tests.

## 2. Test Levels

| Level | Definition in this project | Location |
|---|---|---|
| Unit | Service and data functions called directly (`leave_service`, `auth`, `database`), with a temporary SQLite database | `tests/test_leave_service.py`, `test_overlap.py`, `test_withdraw.py`, `test_audit.py`, `test_migration.py` |
| Integration | Flask test client over routes, sessions, templates, and CSRF | `tests/test_auth.py`, `test_rbac.py`, `test_csrf.py`, `test_gap_coverage.py` |
| Defect reproduction | Tests that assert the required behaviour for a known defect. They fail until the defect is fixed | `tests/test_defects.py` |

No browser (UI) or load tests are in scope. Concurrency defects are reproduced deterministically by injecting the interleaving, not by running threads.

## 3. Test Environment and Data

- Each test uses a temporary SQLite file (`db` fixture in `tests/conftest.py`). The real `leave.db` is never touched.
- Seed data: employees Alice Johnson and Bob Smith (employee), Maria Lopez (manager), each with a 20-day quota.
- Demo users (`alice`, `bob`, `maria`) are seeded by `init_db()`. The fixtures use them.
- Dates are generated relative to `date.today()` so that "start date not in the past" tests stay valid.
- CSRF is disabled in the `client` fixture and enabled in the `csrf_client` fixture.

## 4. Entry and Exit Criteria

**Entry:** application code and tests are present; dependencies from `requirements.txt` and `pytest-cov` are installed.

**Exit:**
- All approved requirement tests pass (the existing suite and the gap tests).
- Each defect in `docs/code-review.md` is either passing, or failing with a recorded defect in `docs/defect-report.md`.
- Coverage is reported for every application module.

## 5. Risk-Based Priorities

| Priority | Area | Reason |
|---|---|---|
| P1 | Authentication, RBAC, CSRF | Security controls. Defects D-01, D-02, D-03, D-07, D-08 |
| P1 | Overlap prevention and balance rules | Data integrity. Defects D-04, D-05, D-06 |
| P2 | Audit trail and withdrawal | Business workflow (EPIC-4, EPIC-5) |
| P3 | Configuration, session cookie, minor items | D-10, D-11, D-14 |

## 6. Requirements Not Automated

These items are not tested because the requirements leave the rule undecided. They are recorded in `docs/test-cases.md` as blocked.

- **D-09** Pending requests against quota: the requirements do not define whether pending days reserve quota.
- **D-12** Weekend and holiday exclusion: out of scope per the requirements, which count calendar days.
- **D-13** Table-name allowlist, **D-15** connection-per-request, **D-16** docstrings: design and style items with no observable behaviour to test.

## 7. Tools and Commands

```powershell
python -m pytest -v --tb=short -rA
python -m pytest --cov=. --cov-report=term-missing --cov-report=json:coverage.json -q
```

## 8. Defect Handling

- Each failing test maps to one defect ID (D-xx) or one requirement ID (FR/BR/NFR).
- Defects are recorded in `docs/defect-report.md` with severity, location, reproduction test, and a proposed fix.
- Application code is not changed without user approval. Fixes are proposed, not applied.
