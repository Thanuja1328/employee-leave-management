---

## docs/api-design.md

```md
# API Design — Employee Leave Management Enhancements (1–5)

## 1. Overview

This application is primarily **server-rendered HTML** (Jinja). This “API design” specifies:
- HTTP endpoints (routes)
- Methods and purposes
- Request fields (form inputs)
- Responses (HTML pages / redirects)
- Authentication and authorization rules
- CSRF requirements
- Validation and error handling behavior

No JSON REST API is introduced.

---

## 2. Cross-Cutting Concerns

## 2.1 Authentication
- Session key: `session["user_id"]`
- Unauthenticated access to protected endpoints redirects to `GET /login`
- Manager authorization uses linked `employees.role`

## 2.2 CSRF
- All POST endpoints require CSRF token.
- Implemented via `CSRFProtect(app)` and `{{ csrf_token() }}` in all POST forms.

## 2.3 Flash messages
- Use `flash()` and display in `base.html`.

---

## 3. Routes (Endpoints)

## 3.1 Home
### GET `/`
- Purpose: Home/dashboard
- Auth: `login_required`
- Response: `200 OK` HTML

---

## 3.2 Authentication

### GET `/login`
- Purpose: render login form
- Auth: public
- Response: `200 OK` HTML (`login.html`)

### POST `/login`
- Purpose: authenticate
- Auth: public
- CSRF: required
- Form: `username` (required), `password` (required), `csrf_token`
- Success: set `session["user_id"]`, `302` to `/`
- Failure: `200` render login with error

### POST `/logout`
- Purpose: logout
- Auth: `login_required`
- CSRF: required
- Form: `csrf_token`
- Response: clear session; `302` to `/login`

---

## 3.3 Demo-only Identity Switch (Default OFF)

### POST `/switch-user` *(demo mode only)*
- Purpose: demo-only identity switch
- CSRF: required
- Form: `employee_id` (int), `csrf_token`
- Response: switch to demo user mapped to that employee; `302` to `/`
- If demo mode OFF: 404 (recommended)

---

## 3.4 Employee: Apply Leave

### GET `/apply`
- Auth: `login_required`
- Response: `200` HTML

### POST `/apply`
- Auth: `login_required`
- CSRF: required
- Form: leave_type, start_date, end_date, reason, csrf_token
- Validations:
  - existing date/reason/type rules
  - overlap against Pending/Approved for same employee
  - balance rule (existing)
- Success: `302` → `/my-leaves`
- Failure: `200` render apply page with errors

---

## 3.5 Employee: My Leaves

### GET `/my-leaves`
- Auth: `login_required`
- Response: `200` HTML list (includes audit info where present)

---

## 3.6 Employee: Withdraw

### POST `/my-leaves/withdraw/<int:request_id>`
- Auth: `login_required`
- CSRF: required
- Form: csrf_token
- Rules: exists, owned by user, status Pending
- Success: `302` → `/my-leaves` (flash success)
- Failure: `302` → `/my-leaves` (flash error)

---

## 3.7 Employee: Balance

### GET `/balance`
- Auth: `login_required`
- Response: `200` HTML
- Computation: approved days used vs quota

---

## 3.8 Manager: Pending Requests

### GET `/manager`
- Auth: `manager_required`
- Response: `200` HTML (pending only)

---

## 3.9 Manager: Approve

### POST `/manager/approve/<int:request_id>`
- Auth: `manager_required`
- CSRF: required
- Form: `manager_comment` (optional), csrf_token
- Rules: Pending only; re-check balance
- Success: `302` → `/manager`
- Failure: `302` → `/manager` with flash

---

## 3.10 Manager: Reject (comment required)

### POST `/manager/reject/<int:request_id>`
- Auth: `manager_required`
- CSRF: required
- Form: `manager_comment` (**required**), csrf_token
- Rules: Pending only; comment required
- Success: `302` → `/manager`
- Failure: `302` → `/manager` with flash `"Rejection comment is required."`

---

## 4. Status Code Summary
- 200: render pages; re-render login/apply on validation errors
- 302: redirects after POST (success and most failures)
- 404: demo-only switch-user when demo mode OFF (recommended)
