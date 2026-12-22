# Database Design — Employee Leave Management Enhancements (1–5)

## 1. Overview

This document defines the **target SQLite schema changes** required to support:

- AuthN/AuthZ (users table, sessions use `user_id`)
- CSRF (no DB changes)
- Overlap prevention (query-based; optional index support)
- Manager audit trail (reviewed_by, reviewed_at, manager_comment)
- Employee withdrawal (new status `Withdrawn`)

Implementation constraint: **no migration framework**. Schema changes are performed in `database.init_db()` using **idempotent checks**, and for `leave_requests` status CHECK expansion we will **rebuild the table** if needed (approved).

---

## 2. Entities & Relationships

### 2.1 `employees` (existing)
- One employee has **zero or one** login account (`users`) (target: one-to-one)
- One employee has **many** leave requests

### 2.2 `users` (new)
- Each user belongs to exactly one employee (`employee_id` FK, unique)
- The user’s effective role is derived from `employees.role`

### 2.3 `leave_requests` (extended)
- Each request belongs to an employee (`employee_id`)
- When approved/rejected, it records reviewer/time/comment
- Supports new state: `Withdrawn`

---

## 3. Table Definitions (Target)

## 3.1 employees
| Column | Type | Constraints |
|---|---|---|
| id | INTEGER | PK, autoincrement |
| name | TEXT | NOT NULL |
| role | TEXT | NOT NULL, CHECK role in ('employee','manager') |
| annual_leave_quota | INTEGER | NOT NULL DEFAULT 20 |

## 3.2 users (new)
| Column | Type | Constraints |
|---|---|---|
| id | INTEGER | PK, autoincrement |
| employee_id | INTEGER | NOT NULL, UNIQUE, FK → employees(id) ON DELETE CASCADE |
| username | TEXT | NOT NULL, UNIQUE |
| password_hash | TEXT | NOT NULL |
| is_active | INTEGER | NOT NULL DEFAULT 1, CHECK in (0,1) |
| created_at | TEXT | NOT NULL DEFAULT datetime('now','localtime') |

## 3.3 leave_requests (extended)
| Column | Type | Constraints |
|---|---|---|
| id | INTEGER | PK, autoincrement |
| employee_id | INTEGER | NOT NULL FK → employees(id) |
| leave_type | TEXT | NOT NULL |
| start_date | TEXT | NOT NULL (YYYY-MM-DD) |
| end_date | TEXT | NOT NULL (YYYY-MM-DD) |
| days | INTEGER | NOT NULL |
| reason | TEXT | NOT NULL |
| status | TEXT | NOT NULL DEFAULT 'Pending', CHECK in ('Pending','Approved','Rejected','Withdrawn') |
| created_at | TEXT | NOT NULL DEFAULT datetime('now','localtime') |
| reviewed_by_user_id | INTEGER | NULL FK → users(id) |
| reviewed_at | TEXT | NULL |
| manager_comment | TEXT | NULL |

Recommended indexes:
- `(employee_id, start_date, end_date)`
- `status`

---

## 4. SQLite Schema SQL (Target)

```sql
PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS employees (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  name TEXT NOT NULL,
  role TEXT NOT NULL CHECK (role IN ('employee', 'manager')),
  annual_leave_quota INTEGER NOT NULL DEFAULT 20
);

CREATE TABLE IF NOT EXISTS users (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  employee_id INTEGER NOT NULL UNIQUE,
  username TEXT NOT NULL UNIQUE,
  password_hash TEXT NOT NULL,
  is_active INTEGER NOT NULL DEFAULT 1 CHECK (is_active IN (0, 1)),
  created_at TEXT NOT NULL DEFAULT (datetime('now', 'localtime')),
  FOREIGN KEY (employee_id) REFERENCES employees(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS leave_requests (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  employee_id INTEGER NOT NULL,
  leave_type TEXT NOT NULL,
  start_date TEXT NOT NULL,
  end_date TEXT NOT NULL,
  days INTEGER NOT NULL,
  reason TEXT NOT NULL,
  status TEXT NOT NULL DEFAULT 'Pending'
    CHECK (status IN ('Pending', 'Approved', 'Rejected', 'Withdrawn')),
  created_at TEXT NOT NULL DEFAULT (datetime('now', 'localtime')),
  reviewed_by_user_id INTEGER NULL,
  reviewed_at TEXT NULL,
  manager_comment TEXT NULL,
  FOREIGN KEY (employee_id) REFERENCES employees(id),
  FOREIGN KEY (reviewed_by_user_id) REFERENCES users(id)
);

CREATE INDEX IF NOT EXISTS idx_leave_requests_employee_dates
  ON leave_requests(employee_id, start_date, end_date);

CREATE INDEX IF NOT EXISTS idx_leave_requests_status
  ON leave_requests(status);
