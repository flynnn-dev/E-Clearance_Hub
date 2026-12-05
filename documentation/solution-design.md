# Solution Design — DNSC e-Clearance Hub

This note describes the system that is in the repository. It is not a proposal for features that are still missing.

## What the Hub does

The Hub replaces a paper clearance walk. A student record starts pending at Registrar, Library, Accounting, and Student Affairs. Staff approve their own office or place a hold with a reason. The overall status is calculated by the server:

- **HOLD** if any office is on hold.
- **CLEARED** only when all four offices are cleared.
- **PENDING** otherwise.

A signed QR slip is issued only while the overall status is CLEARED. A later hold makes that code fail a check.

## How the pieces connect

```text
Browser (React, http://127.0.0.1:5173)
    |  Axios, Authorization: Token ...
    v
Django REST API (http://127.0.0.1:8000)
    |  PyMySQL
    v
MariaDB database dnsc_clearance_hub (127.0.0.1:3306)

Outside the browser:
    Registrar mock (127.0.0.1:8001)  ->  POST /api/students/sync/
    Nager.Date public holidays       ->  working-day deadline
    backend/drop_folder/             ->  HMAC check, then the same importers
```

The React app does not open MariaDB and does not call the Registrar mock directly. Both of those talks happen in Django.

## Roles

| Role | What they can do |
|---|---|
| ADMIN | Every office, accounts, imports, reports, audit log, settings, and slip checks |
| STAFF | Their assigned office only. Library uploads XML. Accounting uploads CSV. Student Affairs enters requirements by hand |
| STUDENT | Their own record, their own clearance, and their own slip when fully cleared |

Passwords are stored as Django `pbkdf2_sha256` hashes. The API uses a token. Logging out deletes that token.

## Data rules that must stay true

- Registrar rows are the official masterlist. A later practice load must not overwrite a `REGISTRAR` row.
- Practice rows stay labeled `SAMPLE`.
- Rejected import rows are stored. They are not dropped silently.
- The drop folder accepts a file only when its manifest hash and HMAC signature match, and the nonce has not been used.
- Daily HOLD files in `backend/reports/` mask student IDs. The on-screen clearance report used by staff keeps the real student ID so the office can act on it.
- Email addresses are left out of the clearance export.

## What is not in this design

Evaluation by 30 external raters has not been done. This document does not include rating scores, rater names, or photos.
