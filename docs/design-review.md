---

## docs/design-review.md

```md
# Design Review — Employee Leave Management Enhancements (1–5)

## 1. Summary

This review validates:
- Requirements coverage (Enhancements 1–5)
- Architecture consistency
- Security (auth/RBAC/CSRF)
- DB integrity & migration approach
- API consistency and maintainability

---

## 2. Requirements Coverage

- Auth + RBAC: users table, login/logout, guards; switch-user demo-only (default OFF) — Covered
- CSRF: CSRFProtect + tokens in all POST forms — Covered
- Overlap: service-level overlap check vs Pending/Approved — Covered
- Audit trail: reviewed_by_user_id, reviewed_at, manager_comment; reject comment required — Covered
- Withdraw: Pending-only, ownership enforced, status Withdrawn — Covered

---

## 3. Security Review

- Password hashing via Werkzeug
- Server-side RBAC and ownership checks
- CSRF enforced on all POST routes

Risks (not blocking):
- Hardcoded SECRET_KEY in baseline (prod config out-of-scope)
- Missing CSRF token in any template POST form will cause runtime failures (mitigate via checklist/tests)

---

## 4. Database Review

- users.employee_id UNIQUE ensures 1:1 mapping with employees
- leave_requests audit fields reference users (strong accountability)
- Approved rebuild migration strategy is feasible; must be transactional to avoid data loss

---

## 5. API/Route Review

- Mutations are POST + CSRF.
- Redirect-after-POST pattern consistent with current UX.
- Reject requires comment (both UI required attribute + server validation).

---

## 6. Maintainability

- Clear separation of route/service/db layers.
- Explicit approve/reject/withdraw service functions reduce complexity.

Recommendation (optional):
- Add max length validation for manager_comment (e.g., 500–1000 chars)

---

## 7. Final Status
No blocking issues. Design is implementable within Flask/Jinja/SQLite constraints.
