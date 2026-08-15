from __future__ import annotations

from pathlib import Path
import sys
import tempfile
import unittest
import zipfile


SKILL_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SKILL_ROOT / "scripts"))

from generate_receipts import package_verified_pdfs


class ReceiptPackagingTests(unittest.TestCase):
    def test_refuses_to_create_zip_when_any_validation_result_failed(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            pdf = root / "One E-receipt.pdf"
            pdf.write_bytes(b"pdf")

            with self.assertRaisesRegex(ValueError, "validation"):
                package_verified_pdfs([(pdf, False)], root / "0815.zip")

            self.assertFalse((root / "0815.zip").exists())

    def test_packages_only_verified_pdf_filenames_at_zip_root(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            first = root / "First E-receipt.pdf"
            second = root / "Second E-receipt.pdf"
            first.write_bytes(b"first")
            second.write_bytes(b"second")
            archive = root / "0815.zip"

            package_verified_pdfs([(first, True), (second, True)], archive)

            with zipfile.ZipFile(archive) as zip_file:
                self.assertEqual(sorted(zip_file.namelist()), ["First E-receipt.pdf", "Second E-receipt.pdf"])


if __name__ == "__main__":
    unittest.main()
