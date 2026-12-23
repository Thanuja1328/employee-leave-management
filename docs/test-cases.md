# Test Cases - Employee Leave Management System

Format: ID | Requirement | Test | Level | Status in the latest run. Existing tests are listed by file. New tests are listed individually with the test function name.

## 1. Authentication and Session (US-1.1, US-1.2, US-1.3, US-1.5)

| ID | Requirement | Test | Level | Source |
|---|---|---|---|---|
| TC-AUTH-01 | US-1.1 valid login redirects home | test_login_success_redirects_to_home | Integration | test_auth.py |
| TC-AUTH-02 | US-1.1 invalid password rejected | test_invalid_password_is_rejected | Integration | test_auth.py |
| TC-AUTH-03 | US-1.1 missing fields show validation | test_missing_fields_show_validation_messages | Integration | test_auth.py |
| TC-AUTH-04 | US-1.1 unknown username rejected with the same message as a wrong password | test_unknown_username_is_rejected | Integration | test_gap_coverage.py (new) |
| TC-AUTH-05 | US-1.3 protected routes redirect when logged out (5 routes) | test_protected_routes_redirect_when_logged_out | Integration | test_auth.py |
| TC-AUTH-06 | US-1.2 logout ends session | test_logout_ends_session | Integration | test_auth.py |
| TC-AUTH-07 | Inactive user cannot log in | test_inactive_user_cannot_log_in | Integration | test_auth.py |
| TC-AUTH-08 | US-1.5 switch-user disabled by default | test_switch_user_is_disabled_by_default | Integration | test_auth.py |
| TC-AUTH-09 | US-1.5 switch-user works only in demo mode | test_switch_user_works_in_demo_mode | Integration | test_auth.py |

## 2. Role-Based Access (US-1.4)

| ID | Requirement | Test | Level | Source |
|---|---|---|---|---|
| TC-RBAC-01 | Employee cannot open manager queue | test_employee_cannot_open_manager_queue | Integration | test_rbac.py |
| TC-RBAC-02 | Employee cannot approve | test_employee_cannot_approve_request | Integration | test_rbac.py |
| TC-RBAC-03 | Employee cannot reject | test_employee_cannot_reject_request | Integration | test_rbac.py |
| TC-RBAC-04 | Manager can open queue | test_manager_can_open_queue | Integration | test_rbac.py |
| TC-RBAC-05 | Service refuses approval by a non-manager (D-07) | test_service_refuses_non_manager_review | Unit | test_defects.py (new, expected to fail) |

## 3. CSRF (US-2.1, US-2.2)

| ID | Requirement | Test | Level | Source |
|---|---|---|---|---|
| TC-CSRF-01 | Login form contains token | test_login_form_contains_csrf_token | Integration | test_csrf.py |
| TC-CSRF-02 | Login without token rejected | test_login_without_token_is_rejected | Integration | test_csrf.py |
| TC-CSRF-03 | Apply without token creates nothing | test_apply_without_token_creates_nothing | Integration | test_csrf.py |
| TC-CSRF-04 | Apply with valid token succeeds | test_apply_with_valid_token_creates_request | Integration | test_csrf.py |
| TC-CSRF-05 | Approve with invalid token keeps Pending | test_manager_approve_with_invalid_token_keeps_pending | Integration | test_csrf.py |
| TC-CSRF-06 | Manager forms contain tokens | test_manager_page_forms_contain_csrf_tokens | Integration | test_csrf.py |
| TC-CSRF-07 | Logout without token keeps user logged in | test_logout_without_token_keeps_session | Integration | test_gap_coverage.py (new) |
| TC-CSRF-08 | Withdraw without token keeps request Pending | test_withdraw_without_token_keeps_pending | Integration | test_gap_coverage.py (new) |
| TC-CSRF-09 | Approve without token keeps request Pending | test_approve_without_token_keeps_pending | Integration | test_gap_coverage.py (new) |
| TC-CSRF-10 | Reject without token keeps request Pending | test_reject_without_token_keeps_pending | Integration | test_gap_coverage.py (new) |
| TC-CSRF-11 | CSRF failure on login shows one message (D-10) | test_csrf_failure_on_login_shows_single_message | Integration | test_defects.py (new, expected to fail) |

## 4. Overlap Prevention (US-3.1, FR-009, FR-010)

| ID | Requirement | Test | Level | Source |
|---|---|---|---|---|
| TC-OVL-01 | Overlap with Approved is blocked | test_overlap_with_approved_request_is_blocked | Unit | test_overlap.py |
| TC-OVL-02 | Overlap with Pending is blocked | test_overlap_with_pending_request_is_blocked | Unit | test_overlap.py |
| TC-OVL-03 | Same-day boundary is blocked | test_same_day_boundary_is_blocked | Unit | test_overlap.py |
| TC-OVL-04 | Rejected request does not block | test_rejected_request_does_not_block | Unit | test_overlap.py |
| TC-OVL-05 | Withdrawn request does not block | test_withdrawn_request_does_not_block | Unit | test_overlap.py |
| TC-OVL-06 | Adjacent dates allowed | test_adjacent_dates_are_allowed | Unit | test_overlap.py |
| TC-OVL-07 | Overlap message shown on the Apply page | test_apply_route_shows_overlap_message | Integration | test_gap_coverage.py (new) |
| TC-OVL-08 | Concurrent applications for overlapping dates: one succeeds (D-04) | test_concurrent_overlapping_applications_one_succeeds | Unit | test_defects.py (new, expected to fail) |

## 5. Leave Validation and Balance (BR-007)

| ID | Requirement | Test | Level | Source |
|---|---|---|---|---|
| TC-VAL-01 | Days inclusive | test_calculate_days_is_inclusive | Unit | test_leave_service.py |
| TC-VAL-02 | Past start date rejected | test_validation_rejects_past_start_date | Unit | test_leave_service.py |
| TC-VAL-03 | End before start rejected | test_validation_rejects_end_before_start | Unit | test_leave_service.py |
| TC-VAL-04 | Unknown leave type rejected | test_validation_rejects_unknown_leave_type | Unit | test_leave_service.py |
| TC-VAL-05 | Bad date format rejected | test_validation_rejects_bad_date_format | Unit | test_leave_service.py |
| TC-VAL-06 | Reason required | test_validation_requires_reason | Unit | test_leave_service.py |
| TC-VAL-07 | Reason length limit | test_validation_rejects_long_reason | Unit | test_leave_service.py |
| TC-VAL-08 | Valid application creates Pending | test_apply_leave_creates_pending_request | Unit | test_leave_service.py |
| TC-VAL-09 | Insufficient balance rejected on apply | test_apply_leave_rejects_when_balance_insufficient | Unit | test_leave_service.py |
| TC-VAL-10 | Unknown employee rejected | test_apply_leave_unknown_employee | Unit | test_leave_service.py |
| TC-VAL-11 | Balance counts only Approved days | test_balance_counts_only_approved_days | Unit | test_leave_service.py |
| TC-VAL-12 | Approval re-checks balance (BR-007) | test_approval_rechecks_balance | Unit | test_gap_coverage.py (new) |
| TC-VAL-13 | Approval exceeding remaining balance is blocked (D-05) | test_concurrent_approvals_cannot_exceed_balance | Unit | test_defects.py (new, expected to fail) |
| TC-VAL-14 | Decided request reports failure when status changed under it (D-06) | test_stale_approval_reports_failure | Unit | test_defects.py (new, expected to fail) |

## 6. Audit Trail (US-4.1, US-4.2, US-4.3)

| ID | Requirement | Test | Level | Source |
|---|---|---|---|---|
| TC-AUD-01 | Approve stores reviewer, time, comment | test_approve_stores_audit_fields | Unit | test_audit.py |
| TC-AUD-02 | Reject requires comment | test_reject_requires_comment | Unit | test_audit.py |
| TC-AUD-03 | Approve comment optional | test_approve_comment_is_optional | Unit | test_audit.py |
| TC-AUD-04 | Comment length limit | test_comment_length_limit | Unit | test_audit.py |
| TC-AUD-05 | Only Pending can be decided | test_only_pending_requests_can_be_decided | Unit | test_audit.py |
| TC-AUD-06 | Employee sees reviewer details | test_employee_sees_reviewer_details | Integration | test_audit.py |

## 7. Withdrawal (US-5.1, FR-016 to FR-019)

| ID | Requirement | Test | Level | Source |
|---|---|---|---|---|
| TC-WD-01 | Owner withdraws Pending | test_owner_can_withdraw_pending_request | Unit | test_withdraw.py |
| TC-WD-02 | Approved cannot be withdrawn | test_approved_request_cannot_be_withdrawn | Unit | test_withdraw.py |
| TC-WD-03 | Other employee cannot withdraw (service) | test_employee_cannot_withdraw_others_request | Unit | test_withdraw.py |
| TC-WD-04 | Other employee cannot withdraw (route) | test_withdraw_route_rejects_other_employee | Integration | test_withdraw.py |
| TC-WD-05 | Withdraw button only for Pending | test_withdraw_button_shown_only_for_pending | Integration | test_withdraw.py |
| TC-WD-06 | Withdrawn request leaves manager queue (FR-019) | test_withdrawn_request_leaves_manager_queue | Integration | test_gap_coverage.py (new) |

## 8. Configuration and Security (NFR-001, NFR-002, D-01, D-02, D-03, D-08, D-11, D-14)

| ID | Requirement | Test | Level | Source |
|---|---|---|---|---|
| TC-SEC-01 | Passwords stored as hashes | test_passwords_are_hashed | Unit | test_gap_coverage.py (new) |
| TC-SEC-02 | Debug mode off in entry point (D-01) | test_entry_point_debug_is_off | Unit | test_defects.py (new, expected to fail) |
| TC-SEC-03 | Hard-coded SECRET_KEY removed (D-02) | test_secret_key_is_not_hardcoded | Unit | test_defects.py (new, expected to fail) |
| TC-SEC-04 | No demo users seeded outside demo mode (D-03) | test_no_demo_users_outside_demo_mode | Unit | test_defects.py (new, expected to fail) |
| TC-SEC-05 | Repeated failed logins are throttled (D-08) | test_repeated_failed_logins_are_throttled | Integration | test_defects.py (new, expected to fail) |
| TC-SEC-06 | Session cookie is HttpOnly and SameSite=Lax (D-11) | test_session_cookie_has_samesite_lax | Integration | test_defects.py (new, expected to fail) |
| TC-SEC-07 | Database path set by environment variable (D-14) | test_database_path_from_environment | Unit | test_defects.py (new, expected to fail) |

## 9. Migration and Persistence

| ID | Requirement | Test | Level | Source |
|---|---|---|---|---|
| TC-DB-01 | Old database upgraded in place | test_init_db_upgrades_existing_database | Unit | test_migration.py |
| TC-DB-02 | init_db is idempotent | test_init_db_is_idempotent | Unit | test_migration.py |

## 10. Blocked (requirement decision needed)

| ID | Item | Reason |
|---|---|---|
| TC-BLK-01 | D-09 pending requests against quota | Requirements do not state whether pending days reserve quota |
| TC-BLK-02 | D-12 weekend and holiday exclusion | Requirements count calendar days; no rule given |
