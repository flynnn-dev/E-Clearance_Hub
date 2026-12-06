# Data Mapping Specification — DNSC e-Clearance Hub

This specification defines how external data sources map into the Hub's common clearance schema.

## 1. Registrar API (JSON -> `students.Student`)

| Source field | Target field | Transformation | Reject condition |
|---|---|---|---|
| `student_id` / `studentId` / `student_number` | `Student.student_id` | Trim whitespace | Empty or does not match `^[A-Za-z0-9-]{4,32}$`, or duplicate in batch |
| `full_name` / `fullName` / `name` | `Student.full_name` | Trim whitespace | Empty or length > 200 |
| `program` / `course` | `Student.program` | Trim whitespace | Empty or length > 150 |
| `year_level` / `yearLevel` / `year` | `Student.year_level` | Convert to string and trim | Empty |
| `email` | `Student.email` | Trim whitespace (optional) | Non-empty value missing `@` |
| `enrollment_status` / `enrollmentStatus` / `status` | `Student.enrollment_status` | Trim whitespace | Empty |

---

## 2. Library Borrower Export (XML -> `imports.LibraryRecord` & `OfficeClearance`)

Root element: `<library_records>` (or `<records>`) containing `<record>` / `<borrower>` elements.

| Source field | Target field | Transformation | Reject condition |
|---|---|---|---|
| `student_id` / `studentId` / `student_number` / `studentNo` | `LibraryRecord.student` | Trim and look up `Student.student_id` | Missing, invalid format, duplicate in file, or unknown student ID |
| `name` | Checked, not stored on the library row | Require `LAST, First M.` when the tag is present | Name is present but not in that format |
| `program` | Checked, not stored on the library row | Allow `BSA`, `BSED-MATH`, `BSCRIM`, `BSIT`, `BSIS` when the tag is present | Unknown code such as `BSHM` |
| `lastBorrowed` | Checked, not stored on the library row | Accept `YYYY-MM-DD` or `MM/DD/YYYY` when the tag is present | Impossible calendar date such as `31/09/2026` |
| `unreturned_books` / `unreturnedBooks` / `books` | `LibraryRecord.unreturned_books` | Parse whole integer | Missing, non-numeric, negative, or > 10000 |
| `unpaid_fines` / `unpaidFines` / `fines` | `LibraryRecord.unpaid_fines` | Strip commas, quantize to `Decimal("0.01")` | Missing, non-numeric, negative, or > 2 decimal places |
| Derived clearance status | `OfficeClearance(LIBRARY).status` | `HOLD` if `unreturned_books > 0` or `unpaid_fines > 0`, else `CLEARED` | File contains `<!DOCTYPE` or `<!ENTITY` or malformed XML |

---

## 3. Accounting Balance Export (CSV -> `imports.AccountingRecord` & `OfficeClearance`)

| Source field | Target field | Transformation | Reject condition |
|---|---|---|---|
| `student_id` / `studentId` / `student_number` / `studentNo` | `AccountingRecord.student` | Trim and look up `Student.student_id`. Header match ignores case, so `StudentNo` is accepted | Missing, invalid format, duplicate in file, or unknown student ID |
| `outstanding_balance` / `balance` / `amount` | `AccountingRecord.outstanding_balance` | Strip commas (e.g. `"1,500.00"` or `"10,450.50"`), quantize to `Decimal("0.01")`. `Balance` matches `balance` | Missing, non-numeric, negative, or > 2 decimal places |
| `transaction_date` / `date` / `LastPaymentDate` | `AccountingRecord.transaction_date` | Parse ISO `YYYY-MM-DD` | Missing, wrong format, or invalid calendar date |
| Row column structure | Row integrity | Validate via `csv.DictReader` | Corrupted row (`None` key or `None` value) or missing required CSV headers |
| Derived clearance status | `OfficeClearance(ACCOUNTING).status` | `HOLD` if `outstanding_balance > 0`, else `CLEARED` | — |

---

## 4. Student Affairs Manual Entry (Hub Web Form -> `clearance.StudentAffairsRecord` & `OfficeClearance`)

| Source field | Target field | Transformation | Reject condition |
|---|---|---|---|
| `student_id` | `StudentAffairsRecord.student` | Trim and match `Student.student_id` | Invalid format or unknown student ID |
| `requirement_type` | `StudentAffairsRecord.requirement_type` | Trim whitespace | Outside allow-list `^[A-Za-z0-9 .,'-]{3,200}$` |
| `description` | `StudentAffairsRecord.description` | Trim whitespace | Outside allow-list `^[A-Za-z0-9 .,'-]{3,200}$` |
| `status` | `StudentAffairsRecord.status` & `OfficeClearance(STUDENT_AFFAIRS).status` | Exact choice (`CLEARED`, `HOLD`, `PENDING`) | Any value outside allowed choices |
