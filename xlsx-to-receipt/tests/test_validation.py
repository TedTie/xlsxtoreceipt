from __future__ import annotations

from pathlib import Path
import sys
import unittest


SKILL_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SKILL_ROOT / "scripts"))

from validate_receipts import compare_static_images, render_first_pdf_page, validate_pdf, validate_extracted_text


class ReceiptValidationTests(unittest.TestCase):
    def test_text_validation_reports_the_missing_expected_field(self):
        result = validate_extracted_text(
            "Kuay Chau Chun 63704041 2026-07-31 240738-F4 1,999.00",
            ["Kuay Chau Chun", "63704041", "240738-F4", "51TALK--KICKSTART CLASS PACKAGE"],
        )

        self.assertFalse(result.passed)
        self.assertIn("51TALK--KICKSTART CLASS PACKAGE", result.missing_fields)

    def test_static_image_comparison_ignores_the_dynamic_mask(self):
        from PIL import Image, ImageDraw

        reference = Image.new("RGB", (100, 100), "white")
        candidate = reference.copy()
        ImageDraw.Draw(candidate).rectangle((40, 40, 60, 60), fill="black")

        result = compare_static_images(reference, candidate, [(40, 40, 60, 60)], allowed_difference_ratio=0)

        self.assertTrue(result.passed)
        self.assertEqual(result.difference_ratio, 0)

    def test_renders_first_pdf_page_for_visual_validation(self):
        from reportlab.pdfgen import canvas

        with self.subTest("real one-page PDF"):
            import tempfile
            with tempfile.TemporaryDirectory() as temp_dir:
                pdf_path = Path(temp_dir) / "sample.pdf"
                pdf = canvas.Canvas(str(pdf_path), pagesize=(595.32, 841.92))
                pdf.drawString(72, 720, "Receipt")
                pdf.save()
                image = render_first_pdf_page(pdf_path)

        self.assertGreater(image.width, 500)
        self.assertGreater(image.height, 800)

    def test_pdf_validation_rejects_an_incorrect_dynamic_field(self):
        import tempfile
        from receipt_core import ReceiptRecord, render_html
        from render_receipts import render_pdf

        record = ReceiptRecord("Kuay Chau Chun", "63704041", "2026-07-31", "240738-F4", "Correct package", "1", "1,999.00", "One")
        wrong_record = ReceiptRecord("Kuay Chau Chun", "63704041", "2026-07-31", "240738-F4", "Wrong package", "1", "1,999.00", "One")
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            pdf_path = root / "one.pdf"
            render_pdf(render_html(record, SKILL_ROOT / "assets" / "receipt-template.html"), pdf_path, SKILL_ROOT / "assets")
            reference_path = root / "reference.png"
            render_first_pdf_page(pdf_path).save(reference_path)
            result = validate_pdf(pdf_path, wrong_record, reference_path, dynamic_masks=[])

        self.assertFalse(result.passed)
        self.assertIn("Wrong package", result.missing_fields)


if __name__ == "__main__":
    unittest.main()
