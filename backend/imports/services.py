"""XML and CSV data importers for Library and Accounting office records."""

import csv
from datetime import date
from decimal import Decimal, InvalidOperation
import io
import json
import re
import xml.etree.ElementTree as ET

from django.db import transaction

from audit.services import record_import
from clearance.models import OfficeClearance
from clearance.services import apply_office_decision, ensure_clearance
from imports.models import AccountingRecord, ImportLog, LibraryRecord, RejectedRecord
from offices.models import Office
from students.models import Student

STUDENT_ID_PATTERN = re.compile(r"^[A-Za-z0-9-]{4,32}$")
XML_UNSAFE_PATTERN = re.compile(r"<!\s*(DOCTYPE|ENTITY)", re.IGNORECASE)

LIBRARY_ALIASES = {
    "student_id": ("student_id", "studentId", "student_number"),
    "unreturned_books": ("unreturned_books", "unreturnedBooks", "books"),
    "unpaid_fines": ("unpaid_fines", "unpaidFines", "fines"),
}

ACCOUNTING_ALIASES = {
    "student_id": ("student_id", "studentId", "student_number"),
    "outstanding_balance": ("outstanding_balance", "balance", "amount"),
    "transaction_date": ("transaction_date", "date"),
}


def _parse_money(raw_value: str) -> Decimal | None:
    cleaned = raw_value.strip().replace(",", "")
    if not cleaned:
        return None
    if not re.fullmatch(r"\d+(\.\d{1,2})?", cleaned):
        return None
    try:
        amount = Decimal(cleaned)
    except InvalidOperation:
        return None
    if amount < 0 or amount > Decimal("99999999.99"):
        return None
    return amount.quantize(Decimal("0.01"))


def _parse_non_negative_int(raw_value: str) -> int | None:
    cleaned = raw_value.strip()
    if not cleaned or not cleaned.isdigit():
        return None
    number = int(cleaned)
    if number < 0 or number > 10000:
        return None
    return number


def _parse_iso_date(raw_value: str) -> date | None:
    cleaned = raw_value.strip()
    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", cleaned):
        return None
    try:
        return date.fromisoformat(cleaned)
    except ValueError:
        return None


def _log_rejection(
    import_log: ImportLog,
    source_file: str,
    source_type: str,
    raw_data,
    reason: str,
) -> None:
    if isinstance(raw_data, str):
        serialized = raw_data
    else:
        serialized = json.dumps(raw_data, ensure_ascii=True, default=str)
    RejectedRecord.objects.create(
        import_log=import_log,
        source_file=source_file[:255],
        source_type=source_type,
        record_data=serialized[:4000],
        rejection_reason=reason[:255],
    )


def _finalize_import_log(
    import_log: ImportLog,
    processed: int,
    rejected: int,
    error_message: str = "",
) -> ImportLog:
    if error_message and processed == 0:
        status = ImportLog.Status.FAILED
    elif processed > 0 and rejected == 0:
        status = ImportLog.Status.SUCCESS
    elif processed > 0 and rejected > 0:
        status = ImportLog.Status.PARTIAL
    elif rejected > 0:
        status = ImportLog.Status.REJECTED
    else:
        status = ImportLog.Status.FAILED
        error_message = error_message or "No valid records were found in the file."

    import_log.status = status
    import_log.processed_records = processed
    import_log.rejected_records = rejected
    import_log.error_message = error_message
    import_log.save(
        update_fields=["status", "processed_records", "rejected_records", "error_message"]
    )
    record_import(import_log)
    return import_log


def _update_office_clearance(
    student: Student,
    office_code: str,
    status: str,
    hold_reason: str,
    actor,
) -> None:
    ensure_clearance(student)
    record = OfficeClearance.objects.select_related("student", "office").get(
        student=student,
        office__office_code=office_code,
    )
    apply_office_decision(record, status, hold_reason, actor)


def _extract_xml_fields(element: ET.Element) -> dict[str, str]:
    raw = {}
    for child in element:
        tag = child.tag.split("}")[-1]
        raw[tag] = (child.text or "").strip()
    mapped = {}
    for target, aliases in LIBRARY_ALIASES.items():
        for alias in aliases:
            if alias in raw:
                mapped[target] = raw[alias]
                break
        else:
            mapped[target] = ""
    return mapped, raw


def _extract_csv_fields(row: dict) -> tuple[dict[str, str], dict]:
    normalized = {}
    for key, value in row.items():
        if key is None:
            continue
        normalized[key.strip()] = value.strip() if isinstance(value, str) else value
    mapped = {}
    for target, aliases in ACCOUNTING_ALIASES.items():
        for alias in aliases:
            if alias in normalized:
                val = normalized[alias]
                mapped[target] = val if isinstance(val, str) else ""
                break
        else:
            mapped[target] = ""
    return mapped, normalized


def import_library_xml(raw_bytes: bytes, file_name: str, actor=None) -> ImportLog:
    """Parse, validate, and apply Library borrower XML records."""
    import_log = ImportLog.objects.create(
        file_name=file_name[:255],
        source_type=ImportLog.SourceType.LIBRARY_XML,
        status=ImportLog.Status.FAILED,
        uploaded_by=actor,
    )

    try:
        text = raw_bytes.decode("utf-8-sig").strip()
    except UnicodeDecodeError:
        _log_rejection(import_log, file_name, ImportLog.SourceType.LIBRARY_XML, "", "File is not valid UTF-8 text.")
        return _finalize_import_log(import_log, 0, 1, "Library XML file must be UTF-8 encoded.")

    if not text:
        _log_rejection(import_log, file_name, ImportLog.SourceType.LIBRARY_XML, "", "XML file is empty.")
        return _finalize_import_log(import_log, 0, 1, "XML file is empty.")

    if XML_UNSAFE_PATTERN.search(text):
        _log_rejection(
            import_log,
            file_name,
            ImportLog.SourceType.LIBRARY_XML,
            file_name,
            "XML DOCTYPE or ENTITY declarations are not allowed.",
        )
        return _finalize_import_log(
            import_log, 0, 1, "Unsafe XML declarations (DOCTYPE/ENTITY) are not allowed."
        )

    try:
        root = ET.fromstring(text)
    except ET.ParseError as exc:
        _log_rejection(
            import_log,
            file_name,
            ImportLog.SourceType.LIBRARY_XML,
            text[:500],
            f"Malformed XML: {exc}",
        )
        return _finalize_import_log(import_log, 0, 1, "Malformed XML file.")

    elements = [
        child for child in root if child.tag.split("}")[-1] in {"record", "borrower", "student"}
    ]
    if not elements:
        _log_rejection(
            import_log,
            file_name,
            ImportLog.SourceType.LIBRARY_XML,
            root.tag,
            "No <record> or <borrower> elements found in XML.",
        )
        return _finalize_import_log(
            import_log, 0, 1, "XML contains no <record> or <borrower> entries."
        )

    processed = 0
    rejected = 0
    seen_ids: set[str] = set()

    for elem in elements:
        mapped, raw = _extract_xml_fields(elem)
        student_id = mapped["student_id"]
        books_raw = mapped["unreturned_books"]
        fines_raw = mapped["unpaid_fines"]

        if not student_id or books_raw == "" or fines_raw == "":
            rejected += 1
            _log_rejection(
                import_log,
                file_name,
                ImportLog.SourceType.LIBRARY_XML,
                raw,
                "Missing required field (student_id, unreturned_books, or unpaid_fines).",
            )
            continue

        if not STUDENT_ID_PATTERN.fullmatch(student_id):
            rejected += 1
            _log_rejection(
                import_log,
                file_name,
                ImportLog.SourceType.LIBRARY_XML,
                raw,
                "Invalid student_id format.",
            )
            continue

        if student_id in seen_ids:
            rejected += 1
            _log_rejection(
                import_log,
                file_name,
                ImportLog.SourceType.LIBRARY_XML,
                raw,
                "Duplicate student_id in XML file.",
            )
            continue

        books = _parse_non_negative_int(books_raw)
        if books is None:
            rejected += 1
            _log_rejection(
                import_log,
                file_name,
                ImportLog.SourceType.LIBRARY_XML,
                raw,
                "unreturned_books must be a non-negative whole number.",
            )
            continue

        fines = _parse_money(fines_raw)
        if fines is None:
            rejected += 1
            _log_rejection(
                import_log,
                file_name,
                ImportLog.SourceType.LIBRARY_XML,
                raw,
                "unpaid_fines must be a valid non-negative monetary amount.",
            )
            continue

        student = Student.objects.filter(student_id=student_id).first()
        if student is None:
            rejected += 1
            _log_rejection(
                import_log,
                file_name,
                ImportLog.SourceType.LIBRARY_XML,
                raw,
                "Unknown student_id: not found in the Registrar/Hub masterlist.",
            )
            continue

        seen_ids.add(student_id)
        with transaction.atomic():
            LibraryRecord.objects.create(
                student=student,
                unreturned_books=books,
                unpaid_fines=fines,
                source_file=file_name[:255],
            )
            if books > 0 or fines > 0:
                parts = []
                if books > 0:
                    parts.append(f"Unreturned books {books}")
                if fines > 0:
                    parts.append(f"Unpaid fines PHP {fines:.2f}")
                reason = ", ".join(parts)
                _update_office_clearance(
                    student,
                    Office.Code.LIBRARY,
                    OfficeClearance.Status.HOLD,
                    reason,
                    actor,
                )
            else:
                _update_office_clearance(
                    student,
                    Office.Code.LIBRARY,
                    OfficeClearance.Status.CLEARED,
                    "",
                    actor,
                )
        processed += 1

    return _finalize_import_log(import_log, processed, rejected)


def import_accounting_csv(raw_bytes: bytes, file_name: str, actor=None) -> ImportLog:
    """Parse, validate, and apply Accounting student balance CSV rows."""
    import_log = ImportLog.objects.create(
        file_name=file_name[:255],
        source_type=ImportLog.SourceType.ACCOUNTING_CSV,
        status=ImportLog.Status.FAILED,
        uploaded_by=actor,
    )

    try:
        text = raw_bytes.decode("utf-8-sig").strip()
    except UnicodeDecodeError:
        _log_rejection(import_log, file_name, ImportLog.SourceType.ACCOUNTING_CSV, "", "File is not valid UTF-8 text.")
        return _finalize_import_log(import_log, 0, 1, "Accounting CSV file must be UTF-8 encoded.")

    if not text:
        _log_rejection(import_log, file_name, ImportLog.SourceType.ACCOUNTING_CSV, "", "CSV file is empty.")
        return _finalize_import_log(import_log, 0, 1, "CSV file is empty.")

    reader = csv.DictReader(io.StringIO(text))
    if not reader.fieldnames:
        _log_rejection(import_log, file_name, ImportLog.SourceType.ACCOUNTING_CSV, "", "CSV header row is missing.")
        return _finalize_import_log(import_log, 0, 1, "CSV header row is missing.")

    headers = {name.strip() for name in reader.fieldnames if name}
    has_required_headers = all(
        any(alias in headers for alias in aliases)
        for aliases in ACCOUNTING_ALIASES.values()
    )
    if not has_required_headers:
        _log_rejection(
            import_log,
            file_name,
            ImportLog.SourceType.ACCOUNTING_CSV,
            list(headers),
            "Missing required CSV headers (student_id, outstanding_balance, transaction_date).",
        )
        return _finalize_import_log(
            import_log,
            0,
            1,
            "CSV must include student_id, outstanding_balance, and transaction_date columns.",
        )

    processed = 0
    rejected = 0
    seen_ids: set[str] = set()

    for row in reader:
        if None in row or any(value is None for value in row.values()):
            rejected += 1
            _log_rejection(
                import_log,
                file_name,
                ImportLog.SourceType.ACCOUNTING_CSV,
                {str(k): v for k, v in row.items()},
                "Corrupted CSV row: column count does not match header.",
            )
            continue

        mapped, raw = _extract_csv_fields(row)
        student_id = mapped["student_id"]
        balance_raw = mapped["outstanding_balance"]
        date_raw = mapped["transaction_date"]

        if not student_id or balance_raw == "" or not date_raw:
            rejected += 1
            _log_rejection(
                import_log,
                file_name,
                ImportLog.SourceType.ACCOUNTING_CSV,
                raw,
                "Missing required field (student_id, outstanding_balance, or transaction_date).",
            )
            continue

        if not STUDENT_ID_PATTERN.fullmatch(student_id):
            rejected += 1
            _log_rejection(
                import_log,
                file_name,
                ImportLog.SourceType.ACCOUNTING_CSV,
                raw,
                "Invalid student_id format.",
            )
            continue

        if student_id in seen_ids:
            rejected += 1
            _log_rejection(
                import_log,
                file_name,
                ImportLog.SourceType.ACCOUNTING_CSV,
                raw,
                "Duplicate student_id in CSV file.",
            )
            continue

        balance = _parse_money(balance_raw)
        if balance is None:
            rejected += 1
            _log_rejection(
                import_log,
                file_name,
                ImportLog.SourceType.ACCOUNTING_CSV,
                raw,
                "Invalid monetary amount for outstanding_balance.",
            )
            continue

        tx_date = _parse_iso_date(date_raw)
        if tx_date is None:
            rejected += 1
            _log_rejection(
                import_log,
                file_name,
                ImportLog.SourceType.ACCOUNTING_CSV,
                raw,
                "Invalid transaction_date (expected YYYY-MM-DD).",
            )
            continue

        student = Student.objects.filter(student_id=student_id).first()
        if student is None:
            rejected += 1
            _log_rejection(
                import_log,
                file_name,
                ImportLog.SourceType.ACCOUNTING_CSV,
                raw,
                "Unknown student_id: not found in the Registrar/Hub masterlist.",
            )
            continue

        seen_ids.add(student_id)
        with transaction.atomic():
            AccountingRecord.objects.create(
                student=student,
                outstanding_balance=balance,
                transaction_date=tx_date,
                source_file=file_name[:255],
            )
            if balance > 0:
                _update_office_clearance(
                    student,
                    Office.Code.ACCOUNTING,
                    OfficeClearance.Status.HOLD,
                    f"Outstanding balance PHP {balance:.2f}",
                    actor,
                )
            else:
                _update_office_clearance(
                    student,
                    Office.Code.ACCOUNTING,
                    OfficeClearance.Status.CLEARED,
                    "",
                    actor,
                )
        processed += 1

    return _finalize_import_log(import_log, processed, rejected)
