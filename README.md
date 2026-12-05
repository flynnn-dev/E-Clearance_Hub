# DNSC e-Clearance Hub

Desktop-focused clearance system for DNSC. React talks only to the Django REST API. Django uses MariaDB from XAMPP.

This repository is at **Phase 12: documentation**. The running Hub includes sign-in, the masterlist, office clearance, Registrar sync, working-day deadlines, XML and CSV imports, drop-folder automation, daily HOLD summaries, audit logs, CSV/JSON/XML reports, and the signed QR slip. Guides for the design, API, mapping, tests, users, and Task Scheduler are in `documentation/`. External rater sheets are not filled in yet.

## Confirmed local tools

| Tool | Found on this machine |
|---|---|
| Python | 3.15.2 |
| Node.js | 26.13.1 |
| npm | 11.20.0 |
| Git | 2.56.1 |
| Database | XAMPP MariaDB 10.11.16 at `127.0.0.1:3306` |

Django 6.1.3 accepts Python 3.12 and newer, so Python 3.15 is supported.

## Database

The application database is `dnsc_clearance_hub`.

On this machine, MariaDB `root` currently connects with an empty password. That was verified with a login, not assumed. If the password changes, update `DB_PASSWORD` in `backend/.env` only.

Start MariaDB from the XAMPP Control Panel, or run:

```powershell
C:\xampp\mysql_start.bat
```

Leave that window open while you work. To inspect tables, start Apache in XAMPP and open `http://localhost/phpmyadmin`.

## Backend

From the project folder:

```powershell
cd backend
python -m venv venv
.\venv\Scripts\python.exe -m pip install -r requirements.txt
copy .env.example .env
```

Fill in `backend/.env` before the next commands. Do not commit that file.

```powershell
.\venv\Scripts\python.exe manage.py makemigrations
.\venv\Scripts\python.exe manage.py migrate
.\venv\Scripts\python.exe manage.py seed_demo_accounts
.\venv\Scripts\python.exe manage.py runserver 127.0.0.1:8000
```

Health check: `http://127.0.0.1:8000/api/health/`

`seed_demo_accounts` creates the offices and four local accounts. Running it again resets those four passwords to the values below.

```powershell
.\venv\Scripts\python.exe manage.py load_sample_students
```

That command loads eight synthetic practice students and links the `student` account to `2026-0001`. It does not call the Registrar API. Running it again updates the same rows. A practice row never overwrites a row that already came from the Registrar.

The Registrar mock from the starter kit is the official source. Start it from the kit folder, using the same key stored in `backend/.env`:

```powershell
cd $env:USERPROFILE\Downloads
$env:REGISTRAR_API_KEY = "<the REGISTRAR_API_KEY value from backend\.env>"
python registrar_mock_api.py
```

That serves `http://127.0.0.1:8001/api/v1/students`. The Hub sends `X-API-Key`, requests `page` and `size` (size 20), and reads the `data` list until `has_next` is false. A name is built from `first_name`, `middle_initial`, and `last_name`. `program_name` is the program, and `status` is the enrollment status. An LOA student stays in the masterlist with status `LOA` and still has office clearance rows. The mock returns HTTP 503 on every 10th request; the Hub retries that response before failing the sync.

The starter HMAC key `it312-starter-demo-key-change-me` is only for checking the kit's own manifest files with `verify_manifest.py`. It is not the Hub's `IMPORT_HMAC_SECRET`.

## Development accounts

These passwords are for the local project only. Django stores them as salted hashes. Do not reuse them outside this class project.

| Username | Password | Role | Office |
|---|---|---|---|
| `admin` | `Clearance-Lead-2026` | ADMIN | All offices |
| `library_staff` | `Bookroom-Desk-2026` | STAFF | Library |
| `accounting_staff` | `Cashier-Desk-2026` | STAFF | Accounting |
| `student` | `Learner-Desk-2026` | STUDENT | Personal account |

Sign in at `http://127.0.0.1:5173`. An administrator can create more accounts on the account page. The API refuses that action for staff and students.

## Frontend

```powershell
cd frontend
copy .env.example .env
npm install
npm run dev
```

Open `http://127.0.0.1:5173` for sign-in. After sign-in, the sidebar matches the account role. The connection check remains at `http://127.0.0.1:5173/setup`.

The student count includes the practice masterlist. Clearance counts are calculated. A cleared count of 0 means no student has been approved by every office yet. It is not a placeholder.

A student is overall **CLEARED** only when Registrar, Library, Accounting, and Student Affairs are all cleared. Any **HOLD** overrides the other offices. A hold must include a reason. Each change is kept in the clearance history.

## Who owns this work

| Area | Owner | Files |
|---|---|---|
| Architecture and repository rules | Member 1 — Project lead | `README.md`, `.gitignore` |
| Django API, accounts, offices, students, and clearance | Member 2 — Backend | `backend/accounts/`, `backend/offices/`, `backend/students/`, `backend/clearance/` |
| Allow-list checks and role permissions | Member 4 — Security | `backend/accounts/permissions.py`, `backend/accounts/validation.py` |
| Login screen and account page | Member 5 — Frontend | `frontend/src/pages/`, `frontend/src/features/auth/` |
| Imports, drop folder, and daily HOLD summaries | Member 3 — Integration | `backend/imports/`, `backend/automation/` |

The written guides are listed in `documentation/README.md`.

## Tests

From `backend`, with MariaDB running:

```powershell
.\venv\Scripts\python.exe manage.py test
```

The latest full run on 4 December 2026 passed 74 tests. The written cases, with inputs and expected results, are in `documentation/test-report.md`.

## Secrets

Never commit `backend/.env` or `frontend/.env`. Registrar API values must come from the official starter kit. The HMAC secret must be created by the team and must not be the starter kit demonstration key.
