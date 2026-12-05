# API Specification — DNSC e-Clearance Hub

Base URL on this machine: `http://127.0.0.1:8000`

The browser sends `Authorization: Token <token>` after login. `GET /api/health/` does not need a token. Every other route below requires one.

Unexpected JSON fields are rejected. Query text is limited to letters, numbers, spaces, and `.`, `_`, `-`.

## Public and session

| Method | Path | Who | What it does |
|---|---|---|---|
| GET | `/api/health/` | Anyone | Reports `ok` and the connected database name |
| POST | `/api/auth/login/` | Anyone | Body `username`, `password`. Returns `token` and the account. Wrong password and an inactive account both return 401 |
| POST | `/api/auth/logout/` | Signed in | Deletes the token. Returns 204 |
| GET | `/api/auth/me/` | Signed in | Returns the account for the token |

## Accounts and offices

| Method | Path | Who | What it does |
|---|---|---|---|
| GET | `/api/users/` | ADMIN | Lists accounts |
| POST | `/api/users/` | ADMIN | Creates a staff or student account. Staff must have an office. Students must not |
| PATCH | `/api/users/<id>/` | ADMIN | Changes `role`, `office_code`, or `student_id`. An administrator cannot change their own role |
| GET | `/api/offices/` | ADMIN, STAFF | Admin receives four offices. Staff receives only the assigned office. Students receive 403 |

## Students

| Method | Path | Who | What it does |
|---|---|---|---|
| GET | `/api/students/` | ADMIN, STAFF | Masterlist. Query: `search`, `program`, `year_level`, `enrollment_status`, `page`, `page_size` |
| GET | `/api/students/filters/` | ADMIN, STAFF | Values for the filter lists |
| GET | `/api/students/me/` | STUDENT | The linked student row, or 404 when the account is not linked |
| GET | `/api/students/<id>/` | ADMIN, STAFF | One student |
| POST | `/api/students/sync/` | ADMIN | Pulls the starter-kit Registrar API. Blank URL or key returns 503 and does not invent a connection |

## Clearance

| Method | Path | Who | What it does |
|---|---|---|---|
| GET | `/api/clearance/` | ADMIN, STAFF | Office rows and summary counts. Staff counts are for their office. Query: `search`, `status`, `page`, `page_size` |
| GET | `/api/clearance/me/` | STUDENT | Own offices, history, and deadline |
| GET | `/api/clearance/students/<id>/` | ADMIN, STAFF | One student's offices. Staff history is limited to their office |
| PATCH | `/api/clearance/offices/<id>/` | ADMIN, STAFF | Body `status`, `hold_reason`. HOLD requires a reason. Staff can change only their office |
| GET, PUT | `/api/clearance/settings/` | GET: signed in. PUT: ADMIN | Reads or saves the working-day deadline |
| GET, POST | `/api/clearance/student-affairs/` | ADMIN and Student Affairs staff | Lists or records a manual requirement, then updates that office |
| GET | `/api/clearance/slip/` | STUDENT | Signed slip when every office is cleared. Otherwise 403 |
| POST | `/api/clearance/slip/verify/` | ADMIN, STAFF | Body `qr_text`. A forged code and a code from a student who is no longer cleared are both refused |

## Imports, holidays, audit, reports

| Method | Path | Who | What it does |
|---|---|---|---|
| POST | `/api/imports/run/` | ADMIN, matching STAFF | Multipart `source_type` (`LIBRARY_XML` or `ACCOUNTING_CSV`) and `file` |
| GET | `/api/imports/` | ADMIN, matching STAFF | Import history. Query: `source_type`, `status`, `page`, `page_size` |
| GET | `/api/imports/rejected/` | ADMIN, matching STAFF | Rejected rows |
| GET | `/api/imports/summary/` | ADMIN, matching STAFF | Latest library and accounting totals |
| GET | `/api/holidays/` | Signed in | Nager.Date holidays for a year. Query: `year` |
| GET | `/api/audit-logs/` | ADMIN | Sign-in, clearance, import, report, and slip-check rows. Query: `action`, `search`, `page`, `page_size` |
| GET | `/api/reports/clearance/` | ADMIN, STAFF | File download. Query `export` is `csv`, `json`, or `xml`. Optional `status` is `CLEARED`, `HOLD`, or `PENDING`. Do not send this as `format`; Django REST reserves that word |

Staff report files contain only the assigned office. Administrator files contain all four offices.
