from decimal import Decimal
import json

from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.management import call_command
from django.test import SimpleTestCase, TestCase
from rest_framework.test import APIClient

from accounts.management.commands.seed_demo_accounts import DEMO_ACCOUNTS
from clearance.models import OfficeClearance
from imports.models import AccountingRecord, ImportLog, LibraryRecord, RejectedRecord
from imports.services import _parse_iso_date, _parse_money, import_accounting_csv, import_library_xml
from students.models import Student


def demo_password(username: str) -> str:
    return next(account["password"] for account in DEMO_ACCOUNTS if account["username"] == username)


def client_for(username: str) -> APIClient:
    response = APIClient().post(
        "/api/auth/login/",
        {"username": username, "password": demo_password(username)},
        format="json",
    )
    client = APIClient()
    client.credentials(HTTP_AUTHORIZATION=f"Token {response.data['token']}")
    return client


class ImportParserUnitTests(SimpleTestCase):
    def test_parse_money_handles_commas_and_rejects_invalid_amounts(self):
        self.assertEqual(_parse_money("1,250.50"), Decimal("1250.50"))
        self.assertEqual(_parse_money("0"), Decimal("0.00"))
        self.assertIsNone(_parse_money("-10.00"))
        self.assertIsNone(_parse_money("12.345"))
        self.assertIsNone(_parse_money("not-a-number"))

    def test_parse_iso_date_validates_calendar_dates(self):
        self.assertIsNotNone(_parse_iso_date("2026-12-01"))
        self.assertIsNone(_parse_iso_date("2026-02-30"))
        self.assertIsNone(_parse_iso_date("12/01/2026"))


class LibraryXmlImportTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command("seed_demo_accounts")
        call_command("load_sample_students")

    def test_valid_library_xml_updates_clearance_and_logs_rejected_rows(self):
        xml_bytes = b"""<?xml version="1.0" encoding="UTF-8"?>
<library_records>
  <record>
    <student_id>2026-0001</student_id>
    <unreturned_books>0</unreturned_books>
    <unpaid_fines>0.00</unpaid_fines>
  </record>
  <record>
    <student_id>2026-0002</student_id>
    <unreturned_books>2</unreturned_books>
    <unpaid_fines>150.00</unpaid_fines>
  </record>
  <record>
    <student_id>2026-0002</student_id>
    <unreturned_books>1</unreturned_books>
    <unpaid_fines>20.00</unpaid_fines>
  </record>
  <record>
    <student_id>2099-9999</student_id>
    <unreturned_books>1</unreturned_books>
    <unpaid_fines>50.00</unpaid_fines>
  </record>
  <record>
    <student_id>2026-0003</student_id>
    <unreturned_books>-1</unreturned_books>
    <unpaid_fines>0.00</unpaid_fines>
  </record>
</library_records>"""

        log = import_library_xml(xml_bytes, "library_batch.xml")

        self.assertEqual(log.status, ImportLog.Status.PARTIAL)
        self.assertEqual(log.processed_records, 2)
        self.assertEqual(log.rejected_records, 3)
        self.assertEqual(LibraryRecord.objects.count(), 2)
        self.assertEqual(RejectedRecord.objects.filter(import_log=log).count(), 3)

        lib_1 = OfficeClearance.objects.get(student__student_id="2026-0001", office__office_code="LIBRARY")
        lib_2 = OfficeClearance.objects.get(student__student_id="2026-0002", office__office_code="LIBRARY")
        self.assertEqual(lib_1.status, "CLEARED")
        self.assertEqual(lib_2.status, "HOLD")
        self.assertIn("Unreturned books 2", lib_2.hold_reason)
        self.assertEqual(Student.objects.get(student_id="2026-0002").overall.status, "HOLD")

    def test_xml_with_doctype_declaration_is_blocked(self):
        unsafe = b"<!DOCTYPE foo [<!ENTITY xxe SYSTEM 'file:///etc/passwd'>]><library_records></library_records>"
        log = import_library_xml(unsafe, "unsafe.xml")

        self.assertEqual(log.status, ImportLog.Status.FAILED)
        self.assertEqual(log.processed_records, 0)
        self.assertEqual(log.rejected_records, 1)

    def test_starter_library_names_keep_good_rows_and_reject_planted_rows(self):
        xml_bytes = b"""<?xml version="1.0" encoding="UTF-8"?>
<borrowers>
  <borrower>
    <name>MORALES, Rhea B.</name>
    <studentNo>2026-0001</studentNo>
    <program>BSIT</program>
    <lastBorrowed>10/27/2026</lastBorrowed>
    <unreturnedBooks>0</unreturnedBooks>
    <unpaidFines>0.00</unpaidFines>
  </borrower>
  <borrower>
    <name>PASCUAL Ramil</name>
    <studentNo>2026-0002</studentNo>
    <program>BSIT</program>
    <lastBorrowed>09/10/2026</lastBorrowed>
    <unreturnedBooks>0</unreturnedBooks>
    <unpaidFines>0.00</unpaidFines>
  </borrower>
  <borrower>
    <name>TORRES, Ana B.</name>
    <studentNo>2026-0003</studentNo>
    <program>BSHM</program>
    <lastBorrowed>31/09/2026</lastBorrowed>
    <unreturnedBooks>0</unreturnedBooks>
    <unpaidFines>15.00</unpaidFines>
  </borrower>
  <borrower>
    <name>MORALES, Rhea B.</name>
    <studentNo>2026-0001</studentNo>
    <program>BSIT</program>
    <lastBorrowed>10/20/2026</lastBorrowed>
    <unreturnedBooks>0</unreturnedBooks>
    <unpaidFines>-5.00</unpaidFines>
  </borrower>
  <borrower>
    <name>CRUZ, Ella M.</name>
    <studentNo>2026-1234</studentNo>
    <program>BSIT</program>
    <lastBorrowed>09/15/2026</lastBorrowed>
    <unreturnedBooks>1</unreturnedBooks>
    <unpaidFines>0.00</unpaidFines>
  </borrower>
</borrowers>"""

        log = import_library_xml(xml_bytes, "library_export_2026-11-20.xml")
        reasons = list(RejectedRecord.objects.filter(import_log=log).values_list("rejection_reason", flat=True))

        self.assertEqual(log.processed_records, 1)
        self.assertEqual(log.rejected_records, 4)
        self.assertTrue(any("LAST, First M." in reason for reason in reasons))
        self.assertTrue(any("Unknown program code." in reason and "Impossible borrow date." in reason for reason in reasons))
        self.assertTrue(any("Duplicate student_id" in reason and "non-negative" in reason for reason in reasons))
        self.assertTrue(any("Unknown student_id" in reason for reason in reasons))
        cleared = OfficeClearance.objects.get(student__student_id="2026-0001", office__office_code="LIBRARY")
        self.assertEqual(cleared.status, "CLEARED")


class AccountingCsvImportTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command("seed_demo_accounts")
        call_command("load_sample_students")

    def test_accounting_csv_handles_commas_and_rejects_corrupted_rows(self):
        csv_bytes = (
            "student_id,outstanding_balance,transaction_date\n"
            '2026-0001,"0.00",2026-12-01\n'
            '2026-0002,"1,250.50",2026-12-01\n'
            "2026-0002,500.00,2026-12-01\n"
            "2099-9999,100.00,2026-12-01\n"
            "2026-0003,100.00\n"
            "2026-0004,-50.00,2026-12-01\n"
            "2026-0005,100.00,2026-02-30\n"
        ).encode("utf-8")

        log = import_accounting_csv(csv_bytes, "accounting_batch.csv")

        self.assertEqual(log.status, ImportLog.Status.PARTIAL)
        self.assertEqual(log.processed_records, 2)
        self.assertEqual(log.rejected_records, 5)
        self.assertEqual(AccountingRecord.objects.count(), 2)

        acc_1 = OfficeClearance.objects.get(student__student_id="2026-0001", office__office_code="ACCOUNTING")
        acc_2 = OfficeClearance.objects.get(student__student_id="2026-0002", office__office_code="ACCOUNTING")
        self.assertEqual(acc_1.status, "CLEARED")
        self.assertEqual(acc_2.status, "HOLD")
        self.assertIn("1250.50", acc_2.hold_reason)

    def test_starter_accounting_columns_keep_comma_amounts_and_reject_planted_rows(self):
        csv_bytes = (
            "StudentNo,Name,Term,Assessed,Paid,Balance,LastPaymentDate\n"
            '2026-0001,"Sample, One",1S 2026-2027,"9,200.00","9,200.00",0.00,2026-09-11\n'
            '2026-0002,"Sample, Two",1S 2026-2027,"10,450.50","8,950.50","1,500.00",2026-10-27\n'
            '2026-0003,"Sample, Three",1S 2026-2027,"10,450.50",0.00,"10,450.50",\n'
            '2023-55555,"Ghost, Student",1S 2026-2027,"9,200.00",0.00,"9,200.00",\n'
            '2026-0001,dup row,1S 2026-2027,"9,200.00",abc,x,2026-13-01\n'
        ).encode("utf-8")

        log = import_accounting_csv(csv_bytes, "accounting_balances_2026-11-20.csv")
        reasons = list(RejectedRecord.objects.filter(import_log=log).values_list("rejection_reason", flat=True))

        self.assertEqual(log.processed_records, 2)
        self.assertEqual(log.rejected_records, 3)
        self.assertTrue(any(reason == "Missing transaction_date." for reason in reasons))
        self.assertTrue(any("Missing transaction_date." in reason and "Unknown student_id" in reason for reason in reasons))
        self.assertTrue(any("Duplicate student_id" in reason and "Invalid monetary amount" in reason and "Invalid transaction_date" in reason for reason in reasons))
        held = OfficeClearance.objects.get(student__student_id="2026-0002", office__office_code="ACCOUNTING")
        self.assertEqual(held.status, "HOLD")
        self.assertIn("1500.00", held.hold_reason)


class ImportApiPermissionTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command("seed_demo_accounts")
        call_command("load_sample_students")

    def test_staff_can_upload_only_their_own_office_format_and_student_is_denied(self):
        xml_bytes = b"<library_records><record><student_id>2026-0001</student_id><unreturned_books>0</unreturned_books><unpaid_fines>0</unpaid_fines></record></library_records>"
        csv_bytes = b"student_id,outstanding_balance,transaction_date\n2026-0001,0.00,2026-12-01\n"

        self.assertEqual(
            client_for("student")
            .post(
                "/api/imports/run/",
                {"source_type": "LIBRARY_XML", "file": SimpleUploadedFile("lib1.xml", xml_bytes, content_type="application/xml")},
            )
            .status_code,
            403,
        )

        wrong_office = client_for("accounting_staff").post(
            "/api/imports/run/",
            {"source_type": "LIBRARY_XML", "file": SimpleUploadedFile("lib2.xml", xml_bytes, content_type="application/xml")},
        )
        self.assertEqual(wrong_office.status_code, 403)

        ok_library = client_for("library_staff").post(
            "/api/imports/run/",
            {"source_type": "LIBRARY_XML", "file": SimpleUploadedFile("lib3.xml", xml_bytes, content_type="application/xml")},
        )
        self.assertEqual(ok_library.status_code, 200)
        self.assertEqual(ok_library.data["import_log"]["processed_records"], 1)

        ok_accounting = client_for("accounting_staff").post(
            "/api/imports/run/",
            {"source_type": "ACCOUNTING_CSV", "file": SimpleUploadedFile("acc1.csv", csv_bytes, content_type="text/csv")},
        )
        self.assertEqual(ok_accounting.status_code, 200)
        self.assertEqual(ok_accounting.data["import_log"]["processed_records"], 1)

        lib_history = client_for("library_staff").get("/api/imports/")
        self.assertEqual(lib_history.status_code, 200)
        self.assertTrue(all(item["source_type"] == "LIBRARY_XML" for item in lib_history.data["results"]))
        self.assertTrue(json.loads(lib_history.content))
