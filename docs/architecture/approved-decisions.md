# Approved architecture decisions

Recorded when Phase 1 was accepted and Phase 2 setup began.

## Authentication

The Hub uses Django session cookies with CSRF protection.

- The access pattern is a server session, not a JWT access token.
- `SessionAuthentication` is the Django REST Framework default.
- The session cookie is HTTP-only. The CSRF cookie is readable by the React app so state-changing requests can send `X-CSRFToken`.
- Remember me sets the session age to 7 days. Leaving it unchecked expires the session when the browser closes.
- Administrators reset passwords. Email reset waits until a school mail server exists.
- React sends requests with credentials included. It never stores a database password or an HMAC secret.

Login and logout endpoints are Phase 3. Phase 2 exposes `GET /api/v1/auth/csrf/` so the browser can receive the CSRF cookie.

## Data model gate

Phase 2 creates only the records required before the first migration:

- `accounts.User` with role `student`, `staff`, or `admin`
- `offices.Office` with the four participating offices

A staff user must reference one office. Student and administrator users have no office. PostgreSQL enforces that with a check constraint.

The remaining approved models wait for Phase 3: AcademicTerm, Student, Clearance, OfficeClearance, Obligation, source records, import logs, tokens, audit logs, announcements, and holidays. Column names for library XML and accounting CSV stay open until the sample files are inspected.

## Offices

| Order | Code | Name | Source |
|---|---|---|---|
| 1 | REGISTRAR | Registrar | Read-only REST API |
| 2 | LIBRARY | Library | XML export |
| 3 | ACCOUNTING | Accounting/Cashier | CSV export |
| 4 | STUDENT_AFFAIRS | Student Affairs | Manual entry |

## Emerging technology

Demonstrate an installable Progressive Web App and a signed QR clearance slip. Cloud hosting and a hash-chain audit log are optional later work.

## API change from the first draft

Replace the draft token routes with session routes:

| Method | Path | Who | Result |
|---|---|---|---|
| GET | /api/v1/auth/csrf/ | Public | Sets the CSRF cookie and returns the token |
| POST | /api/v1/auth/login/ | Public | Phase 3. Starts a session |
| POST | /api/v1/auth/logout/ | Signed in | Phase 3. Ends the session |
| GET | /api/v1/auth/me/ | Signed in | Phase 3. Current user, role, and office |

`POST /api/v1/auth/token/` and `POST /api/v1/auth/token/refresh/` are not part of this system.
