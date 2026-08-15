from __future__ import annotations

from datetime import date
from pathlib import Path
import sys
import tempfile
import unittest

import openpyxl


SKILL_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SKILL_ROOT / "scripts"))

from receipt_core import derive_operation_date, load_receipt_records, render_html, safe_output_filename


HEADERS = [
    "receipent name 收据人姓名",
    "student ID 学员ID",
    "purchased date 付费日期",
    "票据使用代码",
    "票据套餐名字",
    "票据套餐数量",
    "票据套餐价格",
    "命名",
]


class ReceiptCoreTests(unittest.TestCase):
    def make_workbook(self, folder: Path, filename: str = "【26年】发票收据开具 0815.xlsx") -> Path:
        path = folder / filename
        workbook = openpyxl.Workbook()
        sheet = workbook.active
        sheet.title = "Sheet1"
        sheet.append(HEADERS)
        sheet.append([
            "Kuay Chau Chun", "63704041", date(2026, 7, 31), "240738-F4",
            "51TALK--KICKSTART CLASS PACKAGE", 1, 1999, "Kuay Chau Chun E-receipt",
        ])
        workbook.save(path)
        return path

    def test_derives_operation_date_from_input_filename(self):
        self.assertEqual(derive_operation_date(Path("【26年】发票收据开具 0815.xlsx")), "0815")

    def test_rejects_input_filename_without_four_digit_suffix(self):
        with self.assertRaisesRegex(ValueError, "four-digit operation date"):
            derive_operation_date(Path("receipts.xlsx"))

    def test_loads_one_normalized_receipt_record_from_required_columns(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            workbook_path = self.make_workbook(Path(temp_dir))
            records = load_receipt_records(workbook_path)

        self.assertEqual(len(records), 1)
        record = records[0]
        self.assertEqual(record.recipient_name, "Kuay Chau Chun")
        self.assertEqual(record.student_id, "63704041")
        self.assertEqual(record.purchase_date, "2026-07-31")
        self.assertEqual(record.invoice_number, "240738-F4")
        self.assertEqual(record.package_name, "51TALK--KICKSTART CLASS PACKAGE")
        self.assertEqual(record.quantity, "1")
        self.assertEqual(record.price, "1,999.00")
        self.assertEqual(record.output_stem, "Kuay Chau Chun E-receipt")

    def test_preserves_internal_spaces_but_removes_unsafe_name_characters(self):
        self.assertEqual(safe_output_filename("Wong Siew Wei  E-receipt"), "Wong Siew Wei  E-receipt.pdf")
        with self.assertRaisesRegex(ValueError, "unsafe"):
            safe_output_filename("../escape")

    def test_renders_all_dynamic_fields_but_keeps_no_placeholders(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            workbook_path = self.make_workbook(Path(temp_dir))
            record = load_receipt_records(workbook_path)[0]

        html = render_html(record, SKILL_ROOT / "assets" / "receipt-template.html")

        self.assertIn("Kuay Chau Chun", html)
        self.assertIn("63704041", html)
        self.assertIn("1,999.00", html)
        self.assertNotIn("{{recipient_name}}", html)

    def test_escapes_excel_text_before_inserting_it_into_html(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            workbook_path = self.make_workbook(Path(temp_dir))
            workbook = openpyxl.load_workbook(workbook_path)
            workbook["Sheet1"].cell(2, 1).value = "A & B < C"
            workbook.save(workbook_path)
            record = load_receipt_records(workbook_path)[0]

        html = render_html(record, SKILL_ROOT / "assets" / "receipt-template.html")
        self.assertIn("A &amp; B &lt; C", html)

    def test_formats_a_price_that_already_contains_a_thousands_separator(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            workbook_path = self.make_workbook(Path(temp_dir))
            workbook = openpyxl.load_workbook(workbook_path)
            workbook["Sheet1"].cell(2, 7).value = "1,999.00"
            workbook.save(workbook_path)
            record = load_receipt_records(workbook_path)[0]

        self.assertEqual(record.price, "1,999.00")

    def test_appends_a_number_when_excel_output_names_collide(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            workbook_path = self.make_workbook(Path(temp_dir))
            workbook = openpyxl.load_workbook(workbook_path)
            sheet = workbook["Sheet1"]
            sheet.append(["Second", "2", date(2026, 8, 1), "INV-2", "Package", 1, 10, "Kuay Chau Chun E-receipt"])
            workbook.save(workbook_path)
            records = load_receipt_records(workbook_path)

        self.assertEqual([record.output_stem for record in records], ["Kuay Chau Chun E-receipt", "Kuay Chau Chun E-receipt1"])


if __name__ == "__main__":
    unittest.main()
