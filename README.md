# Employee Leave Management System

A beginner-friendly baseline app built with Flask, SQLite, Bootstrap 5.

## Setup

1. Create and activate a virtual environment:

   Windows (PowerShell):
   ```
   python -m venv venv
   venv\Scripts\Activate.ps1
   ```

   macOS / Linux:
   ```
   python3 -m venv venv
   source venv/bin/activate
   ```

2. Install dependencies:
   ```
   pip install -r requirements.txt
   ```

## Run

```
python app.py
```

Open http://127.0.0.1:5000 in your browser.

The SQLite database (`leave.db`) is created automatically with sample employees and users on first run. To reset the data, stop the app and delete `leave.db`.

## Demo credentials

| Username | Password   | Role     |
|----------|------------|----------|
| alice    | alice123   | Employee |
| bob      | bob123     | Employee |
| maria    | maria123   | Manager  |

These passwords are for local demo use only.

## Demo user switching (optional)

Set `LEAVE_DEMO_MODE=1` before starting the app to show a user switcher in the navigation bar. Without it, the `/switch-user` route returns 404.

```
$env:LEAVE_DEMO_MODE = "1"
python app.py
```

## Usage

- **Login / Logout**: sign in with a demo account. All pages except login require authentication.
- **Apply Leave**: submit a leave request (Annual, Sick, or Casual). Overlapping pending or approved requests are rejected.
- **My Leaves**: view your requests, including the reviewer, review time, and manager comment. Pending requests can be withdrawn.
- **Balance**: view your annual quota, approved days used, and remaining days.
- **Manager**: approve (optional comment) or reject (comment required) pending requests. Manager users only.

## Tests

```
python -m pytest
```
