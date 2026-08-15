from __future__ import annotations

from pathlib import Path
import sys
import tempfile
import unittest

from pypdf import PdfReader


SKILL_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SKILL_ROOT / "scripts"))

from receipt_core import ReceiptRecord, render_html
from render_receipts import render_pdf


class ReceiptRendererTests(unittest.TestCase):
    def test_renders_one_a4_pdf_with_the_receipt_text(self):
        record = ReceiptRecord(
            recipient_name="Kuay Chau Chun", student_id="63704041", purchase_date="2026-07-31",
            invoice_number="240738-F4", package_name="51TALK--KICKSTART CLASS PACKAGE",
            quantity="1", price="1,999.00", output_stem="Kuay Chau Chun E-receipt",
        )
        html = render_html(record, SKILL_ROOT / "assets" / "receipt-template.html")
        with tempfile.TemporaryDirectory() as temp_dir:
            output_path = Path(temp_dir) / "receipt.pdf"
            render_pdf(html, output_path, SKILL_ROOT / "assets")
            reader = PdfReader(output_path)
            self.assertEqual(len(reader.pages), 1)
            self.assertIn("Kuay Chau Chun", reader.pages[0].extract_text())


if __name__ == "__main__":
    unittest.main()
