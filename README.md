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

The SQLite database (`leave.db`) is created automatically with sample employees on first run. To reset the data, stop the app and delete `leave.db`.

## Usage

- Use the user dropdown in the navigation bar to switch between employees and the manager.
- **Apply Leave**: submit a leave request (Annual, Sick, or Casual).
- **My Leaves**: view your leave requests and their status.
- **Balance**: view your annual quota, approved days used, and remaining days.
- **Manager**: approve or reject pending requests (manager users only).
