1) Application Overview (as-is)
This is a beginner-friendly Leave Management web app built with Flask and SQLite. It supports:


Switching between seeded sample users (2 employees + 1 manager) via a dropdown (session-based)

Employees applying for leave requests

Employees viewing their leave request history

Employees viewing leave balance (annual quota vs. approved usage)

Manager reviewing pending requests and approving/rejecting them

No real authentication is implemented; the “user switch” is the primary identity mechanism.


2) Existing Functionalities
User / Identity (session-based switching)
Switch user: POST /switch-user

Sets session["employee_id"] if employee exists.

Defaults to employee id 1 if not set.

“Role” is read from employees.role (employee or manager).

Leave application
Apply leave: GET|POST /apply

Employee submits: leave type, start date, end date, reason.

Business rules enforced in service layer (see validations below).

Creates record in leave_requests with status = Pending.

Employee views
My leaves: GET /my-leaves

Shows leave request list for current employee.

Balance: GET /balance

Computes annual leave balance based on approved leave days.

Manager review
Pending list: GET /manager

Manager-only gate (role check).

Displays all pending requests with employee name.

Approve: POST /manager/approve/&#60;id&#62;

Reject: POST /manager/reject/&#60;id&#62;

Only pending requests can be updated.

Approval checks remaining balance again before approving.

3) Data Model (SQLite)
employees
id (PK)

name (NOT NULL)

role (CHECK in employee|manager)

annual_leave_quota (default 20)

Seeded employees:


Alice Johnson (employee)

Bob Smith (employee)

Maria Lopez (manager)

leave_requests
id (PK)

employee_id (FK -> employees.id)

leave_type (TEXT)

start_date (TEXT)

end_date (TEXT)

days (INTEGER)

reason (TEXT)

status (Pending/Approved/Rejected)

created_at default local datetime

Notes:


Dates stored as text; calculation is done in Python at request time.

No fields for audit (reviewed_by, reviewed_at), cancellation, attachments, etc.

4) Validation Rules (as-is)
Implemented in leave_service.validate_leave_input():


Leave type must be in ("Annual","Sick","Casual")

Start date required; must parse as %Y-%m-%d

End date required; must parse as %Y-%m-%d

Start date cannot be in the past

End date cannot be before start date

Reason required; trimmed; max length 500

Additional checks in apply_leave():


Employee must exist

Requested days (inclusive date range) must not exceed remaining balance

Additional checks in update_leave_status():


Only valid statuses allowed

Request must exist

Only pending requests can be updated

When approving, remaining balance is checked again

5) Missing Features (functional gaps)
Based on code review, the following features are not present:


Real authentication & authorization (username/password/SSO; role-based access controls beyond UI gating).

CSRF protection on POST endpoints (/switch-user, approve/reject, apply).

Leave policies by type (separate quotas for Sick/Casual vs Annual, carry-forward rules, etc.).

Half-day / hourly leave support.

Cancellation / withdrawal of leave requests by employees.

Editing pending requests (date changes, reason updates).

Conflict detection / overlapping leave checks for an employee.

Manager audit trail (who approved/rejected, when, comments).

Holiday/weekend exclusion from day calculations.

Notifications (email/in-app) to manager/employee on submission and decision.

Reporting/export for manager/admin (filters, CSV export).

Employee management UI (add/edit employees, set quotas) and admin role.

6) Functional & Technical Gaps
Functional gaps
Identity model is non-secure (session user switching) and not suitable for production use.

Balance logic uses a single annual quota but does not distinguish leave categories.

No prevention of duplicate submissions or overlapping requests.

No process metadata (review comments, timestamps, reviewer identity).

Technical gaps
SECRET_KEY is hardcoded ("change-me-for-production").

App is run with debug=True in __main__.

No centralized error pages (404/500) and no structured exception handling around DB access.

SQLite usage is straightforward; no migrations strategy (schema evolves manually).

Templates appear minimal and may be missing proper Bootstrap form markup (based on current template content).

7) Validation & Error-Handling Issues Observed
No CSRF validation on any POST route.

Date/day calculation is inclusive and does not exclude weekends/holidays (may be acceptable for demo, but not typical HR policy).

No overlap validation: an employee can request leave that overlaps already-approved or pending leave.

Balance view assumes service.get_leave_balance() returns a dict; if employee is missing, template may break (though switching user validates existence, it’s still a defensive gap).

Database execution error handling: DB helpers don’t catch sqlite exceptions to provide user-friendly messages.

No input normalization for leave_type beyond strict membership check (OK, but may cause UX issues if form changes).

8) Security & Usability Improvements (high-level)
Security improvements needed:


Real authentication, role-based authorization, and secure session management.

CSRF protection across all POST routes.

Secure secret management and disable debug in production.

Usability improvements needed:


Better form UX (field validation feedback next to fields, preserving entered values consistently).

Clearer manager actions (confirmation prompts, optional comments).

Filters/sorting and better readability for request lists.

9) Recommended Enhancements (prioritized with business value)
> At least 6 enhancements required; below are 10. Priorities consider production-readiness and risk.


Enhancement 1: Implement real authentication (login/logout) and role-based access control
Priority: High
What: Replace “switch user” with actual authentication; enforce manager-only endpoints server-side (beyond current role check) and prevent identity spoofing.
Business value: Prevents unauthorized access and protects employee data; baseline requirement for compliance and trust.


Enhancement 2: Add CSRF protection to all POST forms
Priority: High
What: Implement CSRF tokens for /apply, /switch-user, and manager approve/reject actions.
Business value: Reduces risk of malicious request forgery that could submit or approve/reject leave without user intent.


Enhancement 3: Add overlap/conflict validation for leave requests
Priority: High
What: Prevent employees from submitting leave that overlaps with existing pending/approved leave.
Business value: Avoids payroll/attendance conflicts, reduces manager workload, improves data integrity.


Enhancement 4: Add approval audit trail (reviewed_by, reviewed_at, manager comments)
Priority: Medium
What: Store who approved/rejected, when, and optional notes. Display these in employee history and manager view.
Business value: Improves accountability, supports dispute resolution, and strengthens governance.


Enhancement 5: Support leave cancellation/withdrawal (employee) and status lifecycle
Priority: Medium
What: Allow employees to withdraw pending requests; optionally allow cancellation rules for approved leave.
Business value: Reduces manual HR/manager intervention and reflects real-world leave changes.


Enhancement 6: Improve leave balance rules (by leave type; configurable quotas)
Priority: Medium
What: Track quotas and usage by leave type (Annual/Sick/Casual), optionally with policy controls (carry forward, caps).
Business value: Aligns system with common HR policies; improves accuracy and reduces policy exceptions.


Enhancement 7: Exclude weekends/holidays from day calculation (policy-driven)
Priority: Medium
What: Calculate working days rather than calendar days; maintain holiday calendar table/config.
Business value: Prevents over-deduction of leave and reduces correction requests.


Enhancement 8: Add manager reporting (filters, export CSV)
Priority: Low
What: Filter by employee/date/status/type; export for HR.
Business value: Supports operational reporting and audits with less manual effort.


Enhancement 9: Add global error handling + user-friendly error pages
Priority: Low
What: Centralize exception handling, add 404/500 templates, log errors safely.
Business value: Improves reliability perception and reduces support time when errors occur.


Enhancement 10: Production hardening (config management, disable debug, secret key via env)
Priority: High
What: Move secret key to environment variables, turn off debug, add basic configuration patterns.
Business value: Prevents sensitive data leaks and lowers production incident risk.
