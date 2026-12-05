# Windows Task Scheduler Configuration Guide — DNSC e-Clearance Hub

This guide explains how to schedule the automated drop-folder import processor and daily HOLD summary generator using **Windows Task Scheduler**.

## Prerequisites

1. XAMPP MariaDB/MySQL is running on `127.0.0.1:3306`.
2. `backend/.env` is configured with `DB_*`, `DJANGO_SECRET_KEY`, and a private `IMPORT_HMAC_SECRET` (at least 16 characters, not the starter-kit demo key).
3. The Python virtual environment exists at `backend\venv\Scripts\python.exe`.

## What the Scheduled Script Does

The script [`backend/automation/run_scheduled_automation.ps1`](../backend/automation/run_scheduled_automation.ps1) runs two Django management commands in sequence:

1. `manage.py process_drop_folder`
   - Scans `backend/drop_folder/` for `.xml` and `.csv` files.
   - Verifies `<filename>.manifest.json` (SHA-256 integrity, HMAC-SHA256 signature, and nonce/content replay protection).
   - Imports valid records into MariaDB and logs rejected rows.
   - Moves valid batches to `backend/archive/` and failed/tampered/replayed files to `backend/rejected/`.
   - Writes timestamped execution entries to `backend/logs/automation.log`.
2. `manage.py generate_daily_hold_summary`
   - Generates per-office daily HOLD CSV files (`hold_summary_<OFFICE>_<YYYY-MM-DD>.csv`) and a combined JSON report (`daily_hold_summary_<YYYY-MM-DD>.json`) in `backend/reports/` with masked student IDs.
   - Logs execution results to `backend/logs/automation.log`.

---

## Option A — Create Task via Task Scheduler GUI

1. Press **Win + R**, type `taskschd.msc`, and press **Enter**.
2. Click **Create Task...** in the right-hand Actions pane.
3. **General tab**:
   - Name: `DNSC e-Clearance Hub Automation`
   - Description: `Processes drop_folder imports with HMAC verification and generates daily HOLD summaries.`
   - Select **Run whether user is logged on or not** (or **Run only when user is logged on** during local classroom demos).
4. **Triggers tab** -> Click **New...**:
   - Begin the task: **On a schedule** -> **Daily**
   - Repeat task every: **15 minutes** (or **1 hour**) for a duration of **1 day**.
   - Ensure **Enabled** is checked, then click **OK**.
5. **Actions tab** -> Click **New...**:
   - Action: **Start a program**
   - Program/script: `powershell.exe`
   - Add arguments:
     ```text
     -NoProfile -ExecutionPolicy Bypass -File "J:\Documents\Web\E-Clearance_Hub\backend\automation\run_scheduled_automation.ps1"
     ```
   - Start in:
     ```text
     J:\Documents\Web\E-Clearance_Hub\backend
     ```
   *(Update the drive/folder path if your repository is cloned elsewhere.)*
6. **Conditions & Settings tabs**:
   - Under **Settings**, check **Allow task to be run on demand** and **If the task fails, restart every 5 minutes**.
7. Click **OK** to save. Right-click the task and choose **Run** to test immediately.

---

## Option B — Create Task via PowerShell (`schtasks`)

Run in PowerShell (adjust the path if needed):

```powershell
schtasks /Create /TN "DNSC_eClearance_Automation" `
  /TR "powershell.exe -NoProfile -ExecutionPolicy Bypass -File \"J:\Documents\Web\E-Clearance_Hub\backend\automation\run_scheduled_automation.ps1\"" `
  /SC MINUTE /MO 15 /F
```

To run it manually right away and inspect logs:

```powershell
schtasks /Run /TN "DNSC_eClearance_Automation"
Get-Content J:\Documents\Web\E-Clearance_Hub\backend\logs\automation.log -Tail 20
```
