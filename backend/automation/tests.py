import csv
import json
from pathlib import Path
import tempfile

from django.core.management import call_command
from django.test import TestCase

from automation.drop_processor import process_drop_folder
from automation.hold_summary import generate_daily_hold_summaries, mask_student_id
from automation.manifest import ManifestConfigurationError, build_manifest, get_hmac_secret, write_manifest
from clearance.models import OfficeClearance
from imports.models import AccountingRecord, ImportLog, LibraryRecord, ProcessedManifest, RejectedRecord
from students.models import Student

TEST_SECRET = "team-dnsc-hub-test-hmac-secret-2026"


class AutomationDropFolderTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command("seed_demo_accounts")
        call_command("load_sample_students")

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.base = Path(self.tmp.name)
        self.drop_dir = self.base / "drop_folder"
        self.archive_dir = self.base / "archive"
        self.rejected_dir = self.base / "rejected"
        self.logs_dir = self.base / "logs"
        self.reports_dir = self.base / "reports"
        for directory in (
            self.drop_dir,
            self.archive_dir,
            self.rejected_dir,
            self.logs_dir,
            self.reports_dir,
        ):
            directory.mkdir(parents=True, exist_ok=True)

    def tearDown(self):
        # Close file handlers attached to automation.log before cleaning temp directory on Windows.
        import logging

        logger = logging.getLogger("dnsc.automation")
        for handler in list(logger.handlers):
            logger.removeHandler(handler)
            handler.close()
        self.tmp.cleanup()

    def _run_drop(self):
        return process_drop_folder(
            drop_dir=self.drop_dir,
            archive_dir=self.archive_dir,
            rejected_dir=self.rejected_dir,
            logs_dir=self.logs_dir,
            secret=TEST_SECRET,
        )

    def test_placeholder_hmac_secret_is_rejected(self):
        with self.assertRaises(ManifestConfigurationError):
            get_hmac_secret("your_private_hmac_secret")
        with self.assertRaises(ManifestConfigurationError):
            get_hmac_secret("short")

    def test_signed_library_xml_and_accounting_csv_are_processed_and_archived(self):
        xml_path = self.drop_dir / "library_auto.xml"
        xml_path.write_text(
            """<?xml version="1.0" encoding="UTF-8"?>
<library_records>
  <record>
    <student_id>2026-0001</student_id>
    <unreturned_books>0</unreturned_books>
    <unpaid_fines>0.00</unpaid_fines>
  </record>
  <record>
    <student_id>2026-0002</student_id>
    <unreturned_books>1</unreturned_books>
    <unpaid_fines>75.00</unpaid_fines>
  </record>
</library_records>""",
            encoding="utf-8",
        )
        write_manifest(xml_path, ImportLog.SourceType.LIBRARY_XML, secret=TEST_SECRET)

        csv_path = self.drop_dir / "accounting_auto.csv"
        csv_path.write_text(
            'student_id,outstanding_balance,transaction_date\n2026-0002,"1,500.00",2026-12-03\n',
            encoding="utf-8",
        )
        write_manifest(csv_path, ImportLog.SourceType.ACCOUNTING_CSV, secret=TEST_SECRET)

        summary = self._run_drop()

        self.assertEqual(summary["processed_files"], 2)
        self.assertEqual(summary["rejected_files"], 0)
        self.assertEqual(LibraryRecord.objects.count(), 2)
        self.assertEqual(AccountingRecord.objects.count(), 1)
        self.assertEqual(ProcessedManifest.objects.count(), 2)
        self.assertEqual(list(self.drop_dir.iterdir()), [])
        self.assertEqual(len(list(self.archive_dir.iterdir())), 4)
        self.assertEqual(
            OfficeClearance.objects.get(student__student_id="2026-0002", office__office_code="LIBRARY").status,
            "HOLD",
        )
        self.assertEqual(
            OfficeClearance.objects.get(student__student_id="2026-0002", office__office_code="ACCOUNTING").status,
            "HOLD",
        )
        log_text = (self.logs_dir / "automation.log").read_text(encoding="utf-8")
        self.assertIn("PROCESSED library_auto.xml", log_text)
        self.assertIn("PROCESSED accounting_auto.csv", log_text)

    def test_missing_manifest_and_tampered_files_are_rejected(self):
        no_manifest = self.drop_dir / "no_manifest.csv"
        no_manifest.write_text("student_id,outstanding_balance,transaction_date\n2026-0001,0,2026-12-03\n", encoding="utf-8")

        tampered = self.drop_dir / "tampered.xml"
        tampered.write_text(
            "<library_records><record><student_id>2026-0001</student_id><unreturned_books>0</unreturned_books><unpaid_fines>0</unpaid_fines></record></library_records>",
            encoding="utf-8",
        )
        write_manifest(tampered, ImportLog.SourceType.LIBRARY_XML, secret=TEST_SECRET)
        # Modify the XML after signing to simulate tampering.
        tampered.write_text(
            "<library_records><record><student_id>2026-0001</student_id><unreturned_books>9</unreturned_books><unpaid_fines>500</unpaid_fines></record></library_records>",
            encoding="utf-8",
        )

        bad_sig = self.drop_dir / "bad_sig.csv"
        bad_sig.write_text("student_id,outstanding_balance,transaction_date\n2026-0003,0,2026-12-03\n", encoding="utf-8")
        bad_manifest = build_manifest(bad_sig, ImportLog.SourceType.ACCOUNTING_CSV, secret=TEST_SECRET)
        bad_manifest["signature"] = "0" * 64
        (self.drop_dir / "bad_sig.csv.manifest.json").write_text(json.dumps(bad_manifest), encoding="utf-8")

        summary = self._run_drop()

        self.assertEqual(summary["processed_files"], 0)
        self.assertEqual(summary["rejected_files"], 3)
        self.assertEqual(LibraryRecord.objects.count(), 0)
        self.assertEqual(AccountingRecord.objects.count(), 0)
        self.assertEqual(ProcessedManifest.objects.count(), 0)
        self.assertEqual(ImportLog.objects.filter(status=ImportLog.Status.REJECTED).count(), 3)
        self.assertEqual(RejectedRecord.objects.count(), 3)
        self.assertEqual(len(list(self.rejected_dir.iterdir())), 5)

    def test_replayed_manifest_nonce_and_duplicate_file_content_are_rejected(self):
        csv_content = "student_id,outstanding_balance,transaction_date\n2026-0001,0.00,2026-12-03\n"
        first = self.drop_dir / "batch_one.csv"
        first.write_text(csv_content, encoding="utf-8")
        manifest_path = write_manifest(first, ImportLog.SourceType.ACCOUNTING_CSV, secret=TEST_SECRET, nonce="fixed-nonce-1001")
        saved_manifest = manifest_path.read_text(encoding="utf-8")

        first_run = self._run_drop()
        self.assertEqual(first_run["processed_files"], 1)

        # Replay 1: exact same file + same manifest nonce.
        replayed = self.drop_dir / "batch_one.csv"
        replayed.write_text(csv_content, encoding="utf-8")
        (self.drop_dir / "batch_one.csv.manifest.json").write_text(saved_manifest, encoding="utf-8")

        replay_run = self._run_drop()
        self.assertEqual(replay_run["processed_files"], 0)
        self.assertEqual(replay_run["rejected_files"], 1)
        self.assertIn("nonce", replay_run["results"][0]["reason"].lower())

        # Replay 2: identical file bytes re-signed with a brand-new nonce.
        renamed = self.drop_dir / "batch_one_copy.csv"
        renamed.write_text(csv_content, encoding="utf-8")
        write_manifest(renamed, ImportLog.SourceType.ACCOUNTING_CSV, secret=TEST_SECRET, nonce="fresh-nonce-1002")

        dup_run = self._run_drop()
        self.assertEqual(dup_run["processed_files"], 0)
        self.assertEqual(dup_run["rejected_files"], 1)
        self.assertIn("identical file", dup_run["results"][0]["reason"].lower())

    def test_daily_hold_summary_masks_student_ids_and_writes_office_reports(self):
        student = Student.objects.get(student_id="2026-0002")
        lib_clearance = OfficeClearance.objects.get(student=student, office__office_code="LIBRARY")
        lib_clearance.status = OfficeClearance.Status.HOLD
        lib_clearance.hold_reason = "Unreturned books 2"
        lib_clearance.save()

        self.assertEqual(mask_student_id("2026-0002"), "2026-***2")
        summary = generate_daily_hold_summaries(reports_dir=self.reports_dir, logs_dir=self.logs_dir)

        self.assertEqual(summary["total_holds"], 1)
        json_path = self.reports_dir / f"daily_hold_summary_{summary['report_date']}.json"
        self.assertTrue(json_path.exists())
        payload = json.loads(json_path.read_text(encoding="utf-8"))
        self.assertEqual(payload["total_holds"], 1)

        lib_csv = self.reports_dir / f"hold_summary_LIBRARY_{summary['report_date']}.csv"
        self.assertTrue(lib_csv.exists())
        with lib_csv.open("r", encoding="utf-8") as handle:
            rows = list(csv.DictReader(handle))
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["masked_student_id"], "2026-***2")
        self.assertEqual(rows[0]["hold_reason"], "Unreturned books 2")
