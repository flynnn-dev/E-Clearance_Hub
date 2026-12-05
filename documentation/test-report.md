# Test Report — DNSC e-Clearance Hub

This report records automated test cases for the Hub. Each row names the Django test that was run. The result is from one full run, not a guessed outcome.

## How the run was made

```powershell
cd backend
.\venv\Scripts\python.exe manage.py test
```

Run date: 4 December 2026.

Result: **74 tests, all passed.** The lines below are 24 of those tests, chosen to cover the required groups. The other 50 passing tests stay in the same suite.

The tests use a temporary database named `test_dnsc_clearance_hub`. They do not change the live `dnsc_clearance_hub` data.

## Authentication

| ID | Description | Input | Expected result | Actual result |
|---|---|---|---|---|
| TC-AUTH-01 | Valid login | `POST /api/auth/login/` with username `admin` and the demo password | HTTP 200, a token, role `ADMIN`, and no password in the response | PASS — `accounts.tests.AuthenticationTests.test_valid_login_returns_a_token_and_role` |
| TC-AUTH-02 | Invalid password | Same username with `wrong-password-2026` | HTTP 401, message "Invalid username or password." | PASS — `accounts.tests.AuthenticationTests.test_invalid_password_is_rejected` |
| TC-AUTH-03 | Inactive account | Student account set inactive, then the correct password | HTTP 401 and no token | PASS — `accounts.tests.AuthenticationTests.test_inactive_account_is_rejected` |
| TC-AUTH-04 | Logout | Sign in as `library_staff`, then `POST /api/auth/logout/` | HTTP 204, and the old token is rejected on the next request | PASS — `accounts.tests.AuthenticationTests.test_logout_removes_the_token` |
| TC-AUTH-05 | Missing token | `GET /api/auth/me/` with no token | HTTP 401 | PASS — `accounts.tests.AuthenticationTests.test_current_user_requires_a_token` |

## Role permissions

| ID | Description | Input | Expected result | Actual result |
|---|---|---|---|---|
| TC-ROLE-01 | Administrator sees every office | `GET /api/offices/` as `admin` | HTTP 200 and all four offices | PASS — `accounts.tests.RoleAccessTests.test_admin_sees_every_office` |
| TC-ROLE-02 | Staff sees only the assigned office | `GET /api/offices/` as `library_staff` | HTTP 200 and only Library | PASS — `accounts.tests.RoleAccessTests.test_staff_sees_only_the_assigned_office` |
| TC-ROLE-03 | Staff cannot decide for another office | Accounting staff sends a Library clearance update | HTTP 403 | PASS — `clearance.tests.ClearanceTests.test_staff_cannot_decide_for_another_office` |
| TC-ROLE-04 | Student sees only a personal record | Student calls the masterlist, then their own record | Masterlist HTTP 403; own record HTTP 200 | PASS — `students.tests.StudentMasterlistTests.test_student_cannot_list_other_records_but_can_open_their_own` |
| TC-ROLE-05 | Student cannot list accounts | `GET /api/users/` and `GET /api/offices/` as `student` | Both HTTP 403 | PASS — `accounts.tests.RoleAccessTests.test_student_cannot_list_accounts_or_offices` |

## API behavior

| ID | Description | Input | Expected result | Actual result |
|---|---|---|---|---|
| TC-API-01 | Unexpected login field | Login JSON that also sends `role` | HTTP 400 | PASS — `accounts.tests.AuthenticationTests.test_login_rejects_unexpected_fields` |
| TC-API-02 | Allow-list search | Student search `' OR 1=1 --` | HTTP 400, and the text is not run as a query | PASS — `students.tests.StudentMasterlistTests.test_search_rejects_characters_outside_the_allow_list` |
| TC-API-03 | Registrar error meanings | Mocked HTTP 401, 404, 400, and repeated 503 | The Hub reports those failures and does not invent students | PASS — `students.tests.RegistrarSyncTests.test_http_errors_keep_their_meaning` |
| TC-API-04 | Missing starter-kit values | Registrar URL and key set to blank | HTTP 503, and no connection is invented | PASS — `students.tests.RegistrarSyncTests.test_sync_without_starter_kit_values_does_not_invent_a_connection` |

## Data integration

| ID | Description | Input | Expected result | Actual result |
|---|---|---|---|---|
| TC-DATA-01 | Valid Library XML with rejected rows | XML containing cleared, hold, duplicate, unknown, and negative book counts | Partial import; unknown and invalid rows are stored as rejections | PASS — `imports.tests.LibraryXmlImportTests.test_valid_library_xml_updates_clearance_and_logs_rejected_rows` |
| TC-DATA-02 | Unsafe XML | A file with a `DOCTYPE` declaration | Import fails and no records are applied | PASS — `imports.tests.LibraryXmlImportTests.test_xml_with_doctype_declaration_is_blocked` |
| TC-DATA-03 | Accounting CSV with bad rows | Commas in money, duplicate ID, unknown student, missing date, negative amount, impossible date | Two valid rows applied; five rows rejected | PASS — `imports.tests.AccountingCsvImportTests.test_accounting_csv_handles_commas_and_rejects_corrupted_rows` |
| TC-DATA-04 | Staff upload limited to their office | Library staff uploads XML; Accounting staff uploads that same XML; a student uploads either file | Library upload succeeds; the other two are HTTP 403 | PASS — `imports.tests.ImportApiPermissionTests.test_staff_can_upload_only_their_own_office_format_and_student_is_denied` |

## Security

| ID | Description | Input | Expected result | Actual result |
|---|---|---|---|---|
| TC-SEC-01 | Tampered drop-folder file | A manifest whose file hash does not match | Import rejected and recorded | PASS — `automation.tests.AutomationDropFolderTests.test_missing_manifest_and_tampered_files_are_rejected` |
| TC-SEC-02 | Replayed manifest | The same nonce or file content submitted again | Second submission rejected | PASS — `automation.tests.AutomationDropFolderTests.test_replayed_manifest_nonce_and_duplicate_file_content_are_rejected` |
| TC-SEC-03 | Invalid QR slip | A signed slip with one changed signature character | HTTP 400, "This slip could not be verified." | PASS — `clearance.test_slip.ClearanceSlipTests.test_a_changed_code_or_a_later_hold_does_not_verify` |
| TC-SEC-04 | Slip after a later hold | A previously valid code after Library places a hold | HTTP 400, and the message says the slip is no longer valid | PASS — same test as TC-SEC-03 |
| TC-SEC-05 | Removed token | After logout, call `GET /api/auth/me/` with the old token | HTTP 401 | PASS — `accounts.tests.AuthenticationTests.test_logout_removes_the_token` |

## Clearance

| ID | Description | Input | Expected result | Actual result |
|---|---|---|---|---|
| TC-CLR-01 | Incomplete clearance | Eight practice students before any office decision | Every office row is `PENDING` | PASS — `clearance.tests.ClearanceTests.test_sample_students_start_pending_at_every_office` |
| TC-CLR-02 | One office on hold | Library sets `HOLD` with reason "Unreturned books" | That office and the overall status become `HOLD` | PASS — `clearance.tests.ClearanceTests.test_hold_requires_a_reason_and_overrides_the_overall_status` |
| TC-CLR-03 | Hold reason is required | `HOLD` with an empty reason | HTTP 400 and the status stays unchanged | PASS — same test as TC-CLR-02 |
| TC-CLR-04 | Cleared only when every office approves | All four required offices set to `CLEARED` | Overall status becomes `CLEARED` | PASS — `clearance.tests.ClearanceTests.test_overall_is_cleared_only_when_every_required_office_approves` |
| TC-CLR-05 | Signed slip for a cleared student | Student `2026-0001` after every office is cleared | HTTP 200 with a `DNSC1` code; Library staff can verify it; the student cannot verify other slips | PASS — `clearance.test_slip.ClearanceSlipTests.test_a_cleared_student_receives_a_signed_code_that_staff_can_check` |

## What this report does not include

Thirty external raters have not been collected. Rating sheets, rater names, and photos are not invented here. Those belong to the evaluation after real raters use the Hub.
