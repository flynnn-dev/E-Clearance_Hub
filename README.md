# DNSC e-Clearance Hub

Digital end-of-semester clearance for Davao del Norte State College. The React app talks only to the Django API. Django is the only program that talks to PostgreSQL.

## Approved decisions

- Login uses Django session cookies. The API does not use JWT.
- Remember me will keep a session for 7 days. Without it, the session ends when the browser closes. The login screen is Phase 3.
- Library, accounting, and Student Affairs rows will each keep a source record and a common Obligation row. Those models are Phase 3.
- The two emerging technologies to demonstrate are an installable PWA and a signed QR clearance slip.
- An office stays Pending until a successful import. That rule is enforced when clearance calculation is built.
- The participating offices are Registrar, Library, Accounting/Cashier, and Student Affairs.

## Phase 2 status

This repository currently contains the running skeleton:

- Django project and the eight application packages
- Custom user model and the four offices
- Session, CSRF, and CORS settings
- `GET /api/v1/health/`
- `GET /api/v1/auth/csrf/`
- React, TypeScript, Vite, and Tailwind setup screen

Login, clearance, imports, dashboards, and the PWA are later phases.

## Requirements

- Python 3.12 or newer
- Node.js 20 or newer
- PostgreSQL 16 or newer, running on the machine

PostgreSQL is not installed automatically. Create a database named `eclearance` and a user that owns it, then copy the example environment file.

## Backend

```powershell
cd backend
copy .env.example .env
# Edit .env and set DJANGO_SECRET_KEY, DB_PASSWORD, and the database name.
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python manage.py migrate
python manage.py runserver
```

The API is at http://localhost:8000/api/v1/health/

## Frontend

```powershell
cd frontend
copy .env.example .env
npm install
npm run dev
```

The app is at http://localhost:5173/

Place the official DNSC logo at `frontend/public/dnsc-logo.png` before the dashboard phase. Do not redraw it.

## Git branches

Feature work uses these branches, not `main`:

- `feature/architecture`
- `feature/api`
- `feature/data-integration`
- `feature/security`
- `feature/frontend`

## Tests

From `backend`, with the virtual environment active and `.env` pointed at PostgreSQL:

```powershell
python -m pytest
```
