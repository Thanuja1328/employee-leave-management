# Employee Leave Management System — Requirements (Proposed)
**Version:** 0.2 (Scope confirmed: Enhancements 1–5)  
**Status:** Draft approved for implementation  

---

## 1. Project Overview
The Employee Leave Management System is a Flask + SQLite web application that allows employees to submit leave requests and managers to review and approve/reject them.

The current app is a demo-style system using a session-based “switch user” dropdown rather than authentication, and it lacks several security and workflow controls. This document defines business and functional requirements for the **approved enhancements 1–5**.

---

## 2. Business Objectives
- Secure access to the system by implementing authentication and role-based authorization.
- Prevent cross-site request forgery (CSRF) attacks on state-changing operations.
- Improve data integrity by preventing overlapping leave requests.
- Improve accountability and traceability by capturing manager review audit data (who/when/comments).
- Improve usability and reduce manager workload by enabling employee withdrawal of eligible requests.

---

## 3. Stakeholders, Users, and Roles
### Stakeholders
- Employees (submit and track leave)
- Managers (review, approve, reject)
- HR/Operations (policy oversight; not a system role unless added later)
- IT/App Owner (security and operations)

### User Roles
- **Employee**: submit leave requests, view own requests and balance, withdraw eligible requests.
- **Manager**: view pending requests, approve/reject with comment, see audit details.

---

## 4. Current Application Behaviour (As-Is)
Based on current repository implementation and documentation:

### Identity / Access
- “User switching” is done via a dropdown in the UI; selected `employee_id` is stored in session.
- No login/logout; no password verification.

### Leave Request Creation
- Employees can submit a leave request with:
  - leave type: Annual / Sick / Casual
  - start date, end date (inclusive)
  - reason
- Validation includes:
  - valid leave type
  - valid date format (YYYY-MM-DD)
  - start date not in the past; end date >= start date
  - reason required and max length
  - annual quota balance enforced for annual leave (and rechecked on approval)

### Review
- Manager can approve/reject pending requests.
- Approval re-checks leave balance.

### Data Model (current)
- `employees(id, name, role, annual_leave_quota)`
- `leave_requests(id, employee_id, leave_type, start_date, end_date, days, reason, status, created_at)`

---

## 5. Approved Enhancement Scope (Confirmed)
### In Scope (Approved)
1. **Authentication & role-based access control (RBAC)** (replace “switch user”)
2. **CSRF protection** for all POST actions
3. **Overlapping leave validation**
4. **Approval audit trail** (reviewed_by, reviewed_at, manager comment)
5. **Employee withdrawal/cancellation** (rules TBD)

### Out of Scope (Not approved)
- Production hardening/config management (analysis enhancement 10)
- Leave-type quotas, working-days calculation, reporting/export, global error pages (analysis enhancements 6–9)

---

## 6. Business Rules (Including TBD Items)
BR-001: A user must be authenticated to access employee or manager functions. *(Auth mechanism TBD)*  
BR-002: Only users with role `manager` may access manager review features and perform approve/reject.  
BR-003: A leave request date range must not overlap with the same employee’s existing requests according to the overlap policy. *(Policy TBD)*  
BR-004: An employee may withdraw their own leave request only when it is eligible per lifecycle rules. *(Eligibility TBD: Pending-only vs also Approved)*  
BR-005: Every approve/reject action shall record reviewer identity and timestamp.  
BR-006: Manager comment requirement is TBD (optional vs required on rejection).  
BR-007: Leave balance validations remain enforced on submission and approval.  
BR-008: CSRF tokens are required on all state-changing HTTP requests.

---

## 7. Functional Requirements
### 7.1 Authentication & Authorization (Enhancement 1)
FR-001: The system shall provide a login function that authenticates a user using an agreed authentication method. **(TBD: username/password vs alternative)**  
FR-002: The system shall provide a logout function that ends the authenticated session.  
FR-003: The system shall prevent unauthenticated users from accessing employee and manager pages, including at minimum: `/apply`, `/my-leaves`, `/balance`, `/manager`.  
FR-004: The system shall enforce server-side authorization such that only managers can access `/manager` and perform approve/reject actions.  
FR-005: The system shall remove or disable the “switch user” capability, or restrict it to non-production/demo usage only. **(TBD)**

### 7.2 CSRF Protection (Enhancement 2)
FR-006: The system shall include a CSRF token in all HTML forms that submit POST requests.  
FR-007: The system shall validate CSRF tokens on all POST endpoints and reject requests with missing or invalid tokens.  
FR-008: When a CSRF validation failure occurs, the system shall display a user-friendly error message and not perform the requested state change.

### 7.3 Overlap / Conflict Validation (Enhancement 3)
FR-009: The system shall validate that a new leave request does not overlap with any existing leave request for the same employee according to the overlap policy. **(TBD: which statuses to consider)**  
FR-010: If an overlap is detected, the system shall prevent submission and display a validation message indicating the conflicting dates/request.

### 7.4 Manager Review Audit Trail (Enhancement 4)
FR-011: The system shall store the reviewer identity (`reviewed_by`) when a manager approves or rejects a leave request.  
FR-012: The system shall store the review timestamp (`reviewed_at`) when a manager approves or rejects a leave request.  
FR-013: The system shall allow the manager to provide a comment when approving or rejecting. **(Comment mandatory rule TBD)**  
FR-014: The system shall display audit information (reviewed_by, reviewed_at, comment if present) to employees in the leave history view for reviewed requests.  
FR-015: The system shall display audit information to managers when viewing a reviewed request (where applicable).

### 7.5 Withdrawal / Cancellation (Enhancement 5)
FR-016: The system shall allow an employee to withdraw/cancel their own leave request when it is eligible per lifecycle rules. **(Eligibility TBD)**  
FR-017: The system shall prevent employees from withdrawing/cancelling requests that are not eligible and display a clear message explaining why.  
FR-018: The system shall update the request status to an agreed lifecycle state when withdrawn/cancelled. **(TBD: status naming e.g., Withdrawn/Cancelled)**  
FR-019: Withdrawn/cancelled requests shall no longer appear in the manager pending approval queue.

---

## 8. Non-Functional Requirements
NFR-001 (Security): Authentication shall be implemented server-side and shall not rely on client-controlled identity selection.  
NFR-002 (Security): Passwords, if used, shall be stored using secure one-way hashing (algorithm/library TBD).  
NFR-003 (Security): All state-changing requests shall be protected against CSRF.  
NFR-004 (Data Integrity): Overlap and lifecycle rules shall be enforced in the service/backend layer (not only via UI).  
NFR-005 (Usability): Validation messages shall be understandable to non-technical users and displayed near relevant actions/forms.  
NFR-006 (Maintainability): Business validation logic shall be centralized in service-layer functions and covered by unit tests. *(Coverage target TBD)*  
NFR-007 (Auditability): Audit trail fields shall be immutable once set for a given decision, except via controlled admin correction process if added later (out of scope for UI).

---

## 9. EPICs (Proposed)
### EPIC-1: Authentication & RBAC
- **Business Objective:** Secure user access and restrict manager functions to managers.
- **Business Value:** Prevent unauthorized access and actions.
- **Scope:** Login/logout, protected routes, manager-only controls, deprecate switch-user.
- **Priority:** High
- **Dependencies:** Auth method and provisioning approach (TBD).

### EPIC-2: CSRF Protection
- **Business Objective:** Protect all POST actions from CSRF.
- **Business Value:** Reduce security risk of unintended state changes.
- **Scope:** CSRF tokens in forms; server validation; user-friendly error handling.
- **Priority:** High
- **Dependencies:** CSRF implementation approach/library (TBD).

### EPIC-3: Overlapping Leave Prevention
- **Business Objective:** Prevent conflicting leave entries.
- **Business Value:** Improves schedule accuracy; reduces disputes.
- **Scope:** Overlap checks on leave submission (and optionally on approval if required).
- **Priority:** High
- **Dependencies:** Overlap policy details (TBD).

### EPIC-4: Review Audit Trail
- **Business Objective:** Capture who approved/rejected and when, plus comments.
- **Business Value:** Accountability and traceability for disputes.
- **Scope:** DB changes; manager UI for comments; display to employees/managers.
- **Priority:** Medium
- **Dependencies:** Comment rules (TBD).

### EPIC-5: Withdrawal / Cancellation Workflow
- **Business Objective:** Allow employees to withdraw eligible requests.
- **Business Value:** Reduced manager workload; improved user experience.
- **Scope:** Withdraw action; lifecycle statuses; UI updates; manager queue updates.
- **Priority:** Medium
- **Dependencies:** Eligibility and status naming decisions (TBD).

---

## 10. User Stories (Proposed)
### US-001: User login
- **As a** user  
- **I want** to log in to the system  
- **So that** I can securely access leave functionality.
- **Role:** Employee/Manager
- **Priority:** High
- **Epic:** EPIC-1
- **Functional Requirements:** FR-001, FR-003
- **Dependencies:** Authentication method + user provisioning (TBD)

### US-002: User logout
- **As a** user  
- **I want** to log out  
- **So that** my session cannot be reused by others.
- **Role:** Employee/Manager
- **Priority:** High
- **Epic:** EPIC-1
- **Functional Requirements:** FR-002

### US-003: Manager-only access enforcement
- **As a** system owner  
- **I want** manager actions restricted to managers  
- **So that** only authorized users can approve/reject leave.
- **Role:** System owner / Security
- **Priority:** High
- **Epic:** EPIC-1
- **Functional Requirements:** FR-004, FR-005

### US-004: CSRF protection on POST actions
- **As a** system owner  
- **I want** CSRF protection on all POST requests  
- **So that** attackers cannot forge state-changing actions.
- **Priority:** High
- **Epic:** EPIC-2
- **Functional Requirements:** FR-006, FR-007, FR-008

### US-005: Prevent overlapping leave requests
- **As an** employee  
- **I want** the system to block overlapping leave requests  
- **So that** my leave entries do not conflict.
- **Priority:** High
- **Epic:** EPIC-3
- **Functional Requirements:** FR-009, FR-010
- **Dependencies:** Overlap policy (TBD)

### US-006: Record audit details on review
- **As a** manager  
- **I want** my approval/rejection to record who/when and my comment  
- **So that** there is an audit trail.
- **Priority:** Medium
- **Epic:** EPIC-4
- **Functional Requirements:** FR-011, FR-012, FR-013
- **Dependencies:** Comment mandatory rules (TBD)

### US-007: Display audit details to employee and manager
- **As an** employee  
- **I want** to see review details (who/when/comment)  
- **So that** I understand the decision outcome.
- **Priority:** Medium
- **Epic:** EPIC-4
- **Functional Requirements:** FR-014, FR-015

### US-008: Withdraw/cancel eligible leave request
- **As an** employee  
- **I want** to withdraw/cancel an eligible leave request  
- **So that** I can correct mistakes without manager intervention.
- **Priority:** Medium
- **Epic:** EPIC-5
- **Functional Requirements:** FR-016, FR-017, FR-018, FR-019
- **Dependencies:** Eligibility and lifecycle status naming (TBD)

---

## 11. Gherkin Acceptance Criteria

### Feature: Authentication
Scenario: Unauthenticated user is redirected to login
Given the user is not authenticated
When the user navigates to "/my-leaves"
Then the system should redirect the user to the login page

Scenario: User logs in successfully
Given a user account exists
And the user is on the login page
When the user submits valid credentials
Then the system should authenticate the user
And the system should redirect the user to the home page

Scenario: User provides invalid credentials
Given the user is on the login page
When the user submits invalid credentials
Then the system should not authenticate the user
And the system should display an authentication error message

Scenario: User logs out
Given the user is authenticated
When the user logs out
Then the system should terminate the session
And the user should be redirected to the login page

### Feature: Role-based access control (manager-only)
Scenario: Employee attempts to access manager queue
Given the user is authenticated as an employee
When the user navigates to "/manager"
Then the system should deny access
And the system should display a manager-only access message

Scenario: Manager accesses manager queue
Given the user is authenticated as a manager
When the user navigates to "/manager"
Then the system should display pending leave requests

### Feature: CSRF Protection
Scenario: Apply leave with valid CSRF token
Given the user is authenticated
And the user loads the apply leave page with a CSRF token
When the user submits the leave request with the valid CSRF token
Then the system should accept the request if all validations pass

Scenario: Apply leave with missing CSRF token
Given the user is authenticated
When the user submits a POST request to "/apply" without a CSRF token
Then the system should reject the request
And the system should not create a leave request
And the system should display a CSRF error message

Scenario: Manager approves with invalid CSRF token
Given the user is authenticated as a manager
And a pending request exists
When the manager submits an approval with an invalid CSRF token
Then the system should reject the request
And the request status should remain "Pending"

### Feature: Overlapping leave validation
Scenario: Overlap detected against existing request
Given the employee has an existing leave request from "2026-01-10" to "2026-01-12" with status "Approved"
When the employee submits a new request from "2026-01-11" to "2026-01-13"
Then the system should reject the request
And the system should display an overlap validation message

Scenario: No overlap allows submission
Given the employee has an existing leave request from "2026-01-10" to "2026-01-12" with status "Approved"
When the employee submits a new request from "2026-01-13" to "2026-01-14"
Then the system should accept the request if other validations pass

Scenario: Boundary overlap - same-day overlap
Given the employee has an existing leave request from "2026-01-10" to "2026-01-12"
When the employee submits a new request from "2026-01-12" to "2026-01-15"
Then the system should reject the request
And the system should display an overlap validation message

### Feature: Review audit trail
Scenario: Manager approves and audit fields are stored
Given the user is authenticated as a manager
And a pending leave request exists
When the manager approves the request with a comment
Then the system should set the request status to "Approved"
And the system should store reviewed_by as the manager identity
And the system should store reviewed_at as the current timestamp
And the system should store the manager comment

Scenario: Employee views review details
Given a leave request exists with status "Rejected"
And the request has reviewed_by and reviewed_at values
When the employee views "My Leaves"
Then the system should display the reviewer identity and review timestamp for that request
And the system should display the comment if it exists

### Feature: Withdraw/cancel request
Scenario: Employee withdraws an eligible request
Given the user is authenticated as an employee
And the employee has a leave request with status "Pending"
When the employee withdraws the request
Then the system should update the request status to the configured withdrawn/cancelled status
And the request should not appear in the manager pending queue

Scenario: Employee cannot withdraw an ineligible request
Given the user is authenticated as an employee
And the employee has a leave request with status "Approved"
When the employee attempts to withdraw the request
Then the system should reject the action
And the system should display an ineligibility message

---

## 12. Development Task Breakdown (Proposed)

### US-001: User login
TASK-001: Define authentication approach (implementation decision)
- **Description:** Confirm authentication method and account source (seeded vs UI-managed).
- **Expected Outcome:** Documented decision enabling implementation.
- **Dependencies:** Stakeholder input (TBD)

TASK-002: Create login page + route
- **Description:** Implement login GET/POST endpoints and UI template.
- **Expected Outcome:** Users can submit credentials and obtain authenticated session.
- **Dependencies:** TASK-001

TASK-003: Implement authentication session handling
- **Description:** Store authenticated user identity in session; add helper to retrieve current user.
- **Expected Outcome:** Server-side authenticated identity available across routes.
- **Dependencies:** TASK-002

TASK-004: Add unit tests for login success/failure
- **Description:** Test valid login, invalid login, and unauthenticated access behavior.
- **Expected Outcome:** Automated verification of core auth behavior.
- **Dependencies:** TASK-002, TASK-003

### US-002: User logout
TASK-005: Implement logout endpoint
- **Description:** Add logout action that clears session and redirects.
- **Expected Outcome:** Session terminated.
- **Dependencies:** TASK-003

TASK-006: Add logout UI in navigation
- **Description:** Add logout button/link consistent with CSRF protections.
- **Expected Outcome:** Users can log out from the UI.
- **Dependencies:** TASK-005, EPIC-2

### US-003: Manager-only access enforcement
TASK-007: Protect routes with login-required decorator/guard
- **Description:** Enforce authentication for employee and manager routes.
- **Expected Outcome:** Unauthenticated users cannot access protected pages.
- **Dependencies:** TASK-003

TASK-008: Enforce manager authorization on manager endpoints
- **Description:** Ensure approve/reject and manager queue are blocked for non-managers server-side.
- **Expected Outcome:** Proper RBAC enforcement.
- **Dependencies:** TASK-007

TASK-009: Deprecate/disable switch-user feature
- **Description:** Remove or restrict switch-user route and UI.
- **Expected Outcome:** Identity cannot be changed without authentication.
- **Dependencies:** TASK-001 (decision on demo behavior)

### US-004: CSRF protection on POST actions
TASK-010: Select CSRF approach and implement token generation/validation
- **Description:** Implement CSRF library/mechanism for Flask forms and endpoints.
- **Expected Outcome:** CSRF tokens are required and validated.
- **Dependencies:** None (requires technical decision)

TASK-011: Add CSRF token fields to all POST forms
- **Description:** Apply CSRF token to apply leave, approve/reject, login/logout, withdraw.
- **Expected Outcome:** All forms send CSRF tokens.
- **Dependencies:** TASK-010

TASK-012: Add CSRF negative tests
- **Description:** Validate requests fail when CSRF token missing/invalid.
- **Expected Outcome:** Proven CSRF protection behavior.
- **Dependencies:** TASK-010, TASK-011

### US-005: Prevent overlapping leave requests
TASK-013: Implement overlap detection in service layer
- **Description:** Add query/logic to detect overlapping requests for the same employee.
- **Expected Outcome:** Overlaps are detected consistently.
- **Dependencies:** Overlap policy decision (TBD)

TASK-014: Integrate overlap validation into apply leave flow
- **Description:** Block creation when overlap occurs and show validation error.
- **Expected Outcome:** Conflicting requests cannot be submitted.
- **Dependencies:** TASK-013

TASK-015: Unit tests for overlap scenarios
- **Description:** Cover overlap positive/negative/boundary cases.
- **Expected Outcome:** Verified overlap behavior.
- **Dependencies:** TASK-013, TASK-014

### US-006: Record audit details on review
TASK-016: Update database schema for audit fields
- **Description:** Add reviewed_by, reviewed_at, manager_comment fields to leave_requests.
- **Expected Outcome:** Audit fields persist in DB.
- **Dependencies:** DB migration/initialization approach (TBD)

TASK-017: Update manager approve/reject to capture comment
- **Description:** Add comment input and pass through to service layer.
- **Expected Outcome:** Manager can submit comment on decision.
- **Dependencies:** TASK-016

TASK-018: Update service to write audit fields on decision
- **Description:** When approving/rejecting, write reviewer identity and timestamp and comment.
- **Expected Outcome:** Audit stored with decision.
- **Dependencies:** TASK-016, TASK-017

TASK-019: Tests for audit persistence
- **Description:** Verify reviewed_by/reviewed_at/comment stored on approve/reject.
- **Expected Outcome:** Audit trail verified.
- **Dependencies:** TASK-018

### US-007: Display audit details
TASK-020: Update “My Leaves” page to show audit details
- **Description:** Show reviewer, timestamp, and comment where available.
- **Expected Outcome:** Employees can see decision metadata.
- **Dependencies:** TASK-016

TASK-021: Update manager views to show audit details for reviewed items
- **Description:** Show review details where applicable.
- **Expected Outcome:** Managers can see decision history context.
- **Dependencies:** TASK-016

### US-008: Withdraw/cancel eligible leave request
TASK-022: Define withdraw/cancel lifecycle rules
- **Description:** Confirm eligible statuses and final status naming.
- **Expected Outcome:** Documented lifecycle decision.
- **Dependencies:** Stakeholder input (TBD)

TASK-023: Implement withdraw/cancel endpoint and service logic
- **Description:** Allow employee to withdraw eligible requests; enforce ownership and eligibility.
- **Expected Outcome:** Eligible requests can be withdrawn; others blocked.
- **Dependencies:** TASK-022, CSRF implementation (EPIC-2)

TASK-024: Add withdraw/cancel action in “My Leaves” UI
- **Description:** Show withdraw button only when eligible; confirm action.
- **Expected Outcome:** Usable withdrawal workflow.
- **Dependencies:** TASK-023

TASK-025: Ensure manager queue excludes withdrawn/cancelled
- **Description:** Update pending query/filter.
- **Expected Outcome:** Manager pending list remains accurate.
- **Dependencies:** TASK-023

TASK-026: Tests for withdrawal permissions & transitions
- **Description:** Validate only owner can withdraw and only eligible statuses.
- **Expected Outcome:** Lifecycle rules validated.
- **Dependencies:** TASK-023

---

## 13. Dependencies and Assumptions
### Dependencies (TBD decisions)
- Authentication method and user provisioning.
- Overlap policy (which statuses are considered overlapping).
- Withdrawal eligibility rules and final lifecycle status names.
- Comment mandatory rules on reject/approve.
- DB migration approach for adding fields.

### Assumptions
- Existing leave balance validation remains as-is and is not weakened.
- Employees only manage their own requests; managers can review all employees’ requests.

---

## 14. Risks and Open Questions
### Risks
- Implementing authentication may require additional data model changes (users table, password hashing).
- Schema changes need a safe migration path for existing `leave.db`.
- Unclear policies (overlap statuses, cancellation lifecycle) can cause rework.

### Open Questions (still TBD)
OQ-01: Authentication mechanism (username/password vs other).  
OQ-02: User provisioning approach (seeded vs admin UI).  
OQ-03: Overlap policy: which statuses block new requests?  
OQ-04: Withdrawal: pending-only or also approved cancellation?  
OQ-05: Withdrawal status naming: Withdrawn vs Cancelled (or both).  
OQ-06: Manager comment mandatory rules (esp. for rejection).  

---

## 15. Requirements Traceability Matrix
| Approved Enhancement | Description | Functional Requirements | EPICs | User Stories |
|---|---|---|---|---|
| 1 | Authentication & RBAC | FR-001..FR-005 | EPIC-1 | US-001..US-003 |
| 2 | CSRF Protection | FR-006..FR-008 | EPIC-2 | US-004 |
| 3 | Overlap Validation | FR-009..FR-010 | EPIC-3 | US-005 |
| 4 | Audit Trail | FR-011..FR-015 | EPIC-4 | US-006..US-007 |
| 5 | Withdrawal/Cancellation | FR-016..FR-019 | EPIC-5 | US-008 |
