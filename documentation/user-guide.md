# User Guide — DNSC e-Clearance Hub

Use this guide on the classroom machine. The screens are the ones in the running app.

## Start the Hub

1. Start MariaDB from XAMPP, or run `C:\xampp\mysql_start.bat`. Leave that window open.
2. In `backend`, run `.\venv\Scripts\python.exe manage.py runserver 127.0.0.1:8000`.
3. In `frontend`, run `npm run dev`.
4. Open `http://127.0.0.1:5173`.

Optional, only when an administrator will sync the Registrar:

```powershell
cd $env:USERPROFILE\Downloads
$env:REGISTRAR_API_KEY = "<the REGISTRAR_API_KEY value from backend\.env>"
python registrar_mock_api.py
```

## Sign in

| Username | Password | What you see |
|---|---|---|
| `admin` | `Clearance-Lead-2026` | Every menu |
| `library_staff` | `Bookroom-Desk-2026` | Library clearance and Library XML |
| `accounting_staff` | `Cashier-Desk-2026` | Accounting clearance and Accounting CSV |
| `student` | `Learner-Desk-2026` | Personal clearance for student `2026-0001` |

Sign out from the account button at the top right. The old token stops working.

## Administrator

- **Students** searches the masterlist. Rows marked practice data are synthetic. Registrar rows are official.
- **User Management** creates an account and assigns a role. A staff account needs one office. A student account can be linked to a student ID.
- **Clearance Management** shows overall status. Use **Update** to approve an office or place a hold. A hold needs a reason. **Check a signed slip** is at the bottom of this page.
- **Import Management** uploads a Library XML file or an Accounting CSV file. Rejected rows stay on **Rejected Records**.
- **Reports** downloads CSV, JSON, or XML. Choose Hold, Cleared, or Pending to limit the file. The download is written to the audit log.
- **Audit Logs** lists sign-ins, sign-outs, clearance changes, imports, report downloads, and successful slip checks.
- **Settings** saves the clearance period. The deadline skips weekends and Philippine public holidays from Nager.Date.

To pull the starter-kit masterlist, use the Registrar sync action on the Students page while the mock API is running.

## Staff

You only see your office.

- Search students, then approve or hold your office.
- Library staff upload XML. Accounting staff upload CSV. The other format is refused.
- Student Affairs staff record a requirement by hand on the clearance page. That entry updates the Student Affairs office.
- Reports include your office only.
- Paste a student's verification code into **Check a signed slip**.

## Student

- **My Clearance** shows each office, a hold reason when one exists, and the deadline when an administrator has saved one.
- **Clearance Slip** appears only after all four offices are cleared. The page shows a QR code and a verification line. Give that line to a staff member. If an office later places a hold, the same line no longer checks out.

The practice student `2026-0001` may already be on hold from an earlier Library test. The slip stays hidden until that hold is cleared and the other three offices approve.

## Clearance meaning

| Status | Meaning |
|---|---|
| PENDING | At least one office has not finished, and none are on hold |
| HOLD | At least one office saved a reason. This overrides pending and cleared |
| CLEARED | Registrar, Library, Accounting, and Student Affairs have all approved |
