# Employee Leave Management System — User Stories
**Source:** Derived from `docs/requirements.md` (v0.2; approved enhancements 1–5)  
**Status:** Approved for implementation breakdown  

---

## EPIC-1: Authentication & RBAC (High)

### US-1.1 — Login to the system
**Priority:** High  
**User Story:** As a user, I want to log in to the system, so that I can securely access leave functionality.

#### Acceptance Criteria (Gherkin)
Feature: User authentication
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

Scenario: Invalid credentials are rejected
Given the user is on the login page
When the user submits invalid credentials
Then the system should not authenticate the user
And the system should display an authentication error message

Scenario: Missing required fields
Given the user is on the login page
When the user submits the login form with missing required fields
Then the system should not authenticate the user
And the system should display validation messages for the missing fields

---

### US-1.2 — Logout of the system
**Priority:** High  
**User Story:** As a user, I want to log out, so that my session cannot be reused by others.

#### Acceptance Criteria (Gherkin)
Feature: User logout
Scenario: User logs out successfully
Given the user is authenticated
When the user selects "Logout"
Then the system should terminate the session
And the user should be redirected to the login page

Scenario: Logged-out user cannot access protected pages
Given the user logged out successfully
When the user navigates to "/apply"
Then the system should redirect the user to the login page

---

### US-1.3 — Enforce authentication on protected routes
**Priority:** High  
**User Story:** As a system owner, I want protected pages to require authentication, so that unauthenticated users cannot access employee or manager functions.

#### Acceptance Criteria (Gherkin)
Feature: Protected route access
Scenario: Unauthenticated access is blocked for employee route
Given the user is not authenticated
When the user navigates to "/balance"
Then the system should redirect the user to the login page

Scenario: Unauthenticated access is blocked for manager route
Given the user is not authenticated
When the user navigates to "/manager"
Then the system should redirect the user to the login page

Scenario: Authenticated user can access employee routes
Given the user is authenticated
When the user navigates to "/my-leaves"
Then the system should display the "My Leave Requests" page

---

### US-1.4 — Enforce manager-only authorization for manager features
**Priority:** High  
**User Story:** As a system owner, I want manager actions restricted to managers, so that only authorized users can approve or reject leave requests.

#### Acceptance Criteria (Gherkin)
Feature: Manager-only authorization
Scenario: Employee cannot access manager queue
Given the user is authenticated as an employee
When the user navigates to "/manager"
Then the system should deny access
And the system should display a manager-only access message

Scenario: Employee cannot approve a request
Given the user is authenticated as an employee
And a pending leave request exists
When the user submits a POST request to "/manager/approve/{request_id}"
Then the system should deny access
And the request status should remain "Pending"

Scenario: Manager can access manager queue
Given the user is authenticated as a manager
When the user navigates to "/manager"
Then the system should display pending leave requests

---

### US-1.5 — Remove or restrict “switch user”
**Priority:** High  
**User Story:** As a system owner, I want the “switch user” capability removed or restricted, so that identity cannot be changed without authentication.

#### Acceptance Criteria (Gherkin)
Feature: Disable switch-user
Scenario: Switch-user is not available to end users
Given the system is running in non-demo mode
When the user views the navigation bar
Then the system should not display the "Switch" user control

Scenario: Switch-user endpoint cannot be used to change identity
Given the user is authenticated
When the user submits a POST request to "/switch-user"
Then the system should reject the request
And the current authenticated user should remain unchanged

Scenario: (Optional) Demo mode allows switching with clear labeling
Given the system is running in demo mode
When the user views the navigation bar
Then the system may display the "Switch" user control
And the UI should indicate that the feature is for demo use only

---

## EPIC-2: CSRF Protection (High)

### US-2.1 — CSRF tokens included in all POST forms
**Priority:** High  
**User Story:** As a system owner, I want CSRF tokens included in all POST forms, so that state-changing requests can be validated as legitimate.

#### Acceptance Criteria (Gherkin)
Feature: CSRF token presence
Scenario: Apply Leave form contains CSRF token
Given the user is authenticated
When the user loads the "/apply" page
Then the page should include a CSRF token in the form

Scenario: Manager approve/reject forms contain CSRF token
Given the user is authenticated as a manager
When the user loads the "/manager" page
Then the approve and reject actions should include CSRF tokens

Scenario: Withdraw/cancel form contains CSRF token
Given the user is authenticated
And the user has an eligible leave request
When the user loads the "My Leaves" page
Then the withdraw/cancel action should include a CSRF token

---

### US-2.2 — CSRF validation enforced on POST endpoints
**Priority:** High  
**User Story:** As a system owner, I want CSRF validation enforced on all POST endpoints, so that forged requests are rejected.

#### Acceptance Criteria (Gherkin)
Feature: CSRF validation
Scenario: Missing CSRF token causes rejection
Given the user is authenticated
When the user submits a POST request to "/apply" without a CSRF token
Then the system should reject the request
And the system should not create a leave request
And the system should display a CSRF error message

Scenario: Invalid CSRF token causes rejection
Given the user is authenticated
When the user submits a POST request to "/apply" with an invalid CSRF token
Then the system should reject the request
And the system should not create a leave request
And the system should display a CSRF error message

Scenario: Valid CSRF token allows processing
Given the user is authenticated
And the user submits a POST request with a valid CSRF token
When the request is otherwise valid
Then the system should process the request normally

---

## EPIC-3: Overlapping Leave Prevention (High)

### US-3.1 — Block overlapping leave submissions
**Priority:** High  
**User Story:** As an employee, I want the system to block overlapping leave requests, so that my leave entries do not conflict.

#### Acceptance Criteria (Gherkin)
Feature: Overlapping leave validation
Scenario: Overlap detected against existing approved request
Given the employee has an existing leave request from "2026-01-10" to "2026-01-12" with status "Approved"
When the employee submits a new request from "2026-01-11" to "2026-01-13"
Then the system should reject the request
And the system should display an overlap validation message indicating the conflicting dates

Scenario: Overlap detected against existing pending request (if policy includes Pending)
Given the employee has an existing leave request from "2026-01-10" to "2026-01-12" with status "Pending"
When the employee submits a new request from "2026-01-11" to "2026-01-13"
Then the system should reject the request
And the system should display an overlap validation message indicating the conflicting dates

Scenario: No overlap allows submission
Given the employee has an existing leave request from "2026-01-10" to "2026-01-12" with status "Approved"
When the employee submits a new request from "2026-01-13" to "2026-01-14"
Then the system should accept the request if other validations pass

Scenario: Boundary overlap (end date equals start date)
Given the employee has an existing leave request from "2026-01-10" to "2026-01-12"
When the employee submits a new request from "2026-01-12" to "2026-01-15"
Then the system should reject the request
And the system should display an overlap validation message

---

## EPIC-4: Review Audit Trail (Medium)

### US-4.1 — Capture reviewer identity, time, and comment on approve/reject
**Priority:** Medium  
**User Story:** As a manager, I want approvals and rejections to capture who reviewed the request, when it was reviewed, and any comment, so that decisions are auditable.

#### Acceptance Criteria (Gherkin)
Feature: Audit trail capture
Scenario: Manager approves and audit fields are stored
Given the user is authenticated as a manager
And a pending leave request exists
When the manager approves the request with a comment
Then the system should set the request status to "Approved"
And the system should store reviewed_by as the manager identity
And the system should store reviewed_at as the current timestamp
And the system should store the manager comment

Scenario: Manager rejects and audit fields are stored
Given the user is authenticated as a manager
And a pending leave request exists
When the manager rejects the request with a comment
Then the system should set the request status to "Rejected"
And the system should store reviewed_by as the manager identity
And the system should store reviewed_at as the current timestamp
And the system should store the manager comment

Scenario: Only pending requests can be reviewed
Given the user is authenticated as a manager
And a leave request exists with status "Approved"
When the manager attempts to reject the request
Then the system should reject the action
And the system should display a message indicating only pending requests can be updated

---

### US-4.2 — Show audit details in employee leave history
**Priority:** Medium  
**User Story:** As an employee, I want to see reviewer, review time, and comment in my leave history, so that I understand the outcome and rationale.

#### Acceptance Criteria (Gherkin)
Feature: Audit trail display to employee
Scenario: Employee sees audit details for reviewed request
Given the employee has a leave request with status "Rejected"
And the request has reviewed_by and reviewed_at values
When the employee views "My Leaves"
Then the system should display reviewed_by and reviewed_at for that request
And the system should display the manager comment if it exists

Scenario: Pending request does not show audit details
Given the employee has a leave request with status "Pending"
When the employee views "My Leaves"
Then the system should not display reviewed_by or reviewed_at for that request

---

### US-4.3 — Show audit details in manager views (where applicable)
**Priority:** Medium  
**User Story:** As a manager, I want to see audit details for reviewed requests, so that I can understand decision history and context.

#### Acceptance Criteria (Gherkin)
Feature: Audit trail display to manager
Scenario: Manager can view audit details for a reviewed request
Given the user is authenticated as a manager
And a leave request exists with status "Approved"
And the request has reviewed_by and reviewed_at values
When the manager views the request in a manager view that includes reviewed requests
Then the system should display reviewed_by and reviewed_at
And the system should display the manager comment if it exists

---

## EPIC-5: Withdrawal / Cancellation Workflow (Medium)

### US-5.1 — Withdraw/cancel an eligible leave request
**Priority:** Medium  
**User Story:** As an employee, I want to withdraw or cancel an eligible leave request, so that I can correct mistakes without manager intervention.

#### Acceptance Criteria (Gherkin)
Feature: Withdrawal/cancellation
Scenario: Employee withdraws an eligible pending request
Given the user is authenticated as an employee
And the employee has a leave request with status "Pending"
When the employee withdraws the request
Then the system should update the request status to the configured withdrawn/cancelled status
And the request should not appear in the manager pending approval queue

Scenario: Employee cannot withdraw an ineligible request
Given the user is authenticated as an employee
And the employee has a leave request with status "Approved"
When the employee attempts to withdraw the request
Then the system should reject the action
And the system should display an ineligibility message

Scenario: Employee cannot withdraw another employee’s request
Given the user is authenticated as an employee
And another employee has a leave request with status "Pending"
When the user attempts to withdraw that request
Then the system should reject the action
And the system should display an authorization error message

Scenario: Withdraw action is not shown when ineligible
Given the user is authenticated as an employee
And the employee has a leave request with status "Approved"
When the employee views "My Leaves"
Then the system should not display a withdraw/cancel action for that request
