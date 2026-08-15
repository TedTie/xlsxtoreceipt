from __future__ import annotations

import argparse
import json
from pathlib import Path
import tempfile
import zipfile

from receipt_core import derive_operation_date, load_receipt_records, render_html, safe_output_filename
from render_receipts import render_pdf
from validate_receipts import validate_pdf


# Coordinates use the bundled 1191 x 1684 reference image. They mask only Excel-driven text,
# keeping borders, labels, logo, company details, title, and footer in the visual comparison.
DYNAMIC_MASKS = [
    (334, 585, 659, 658), (861, 585, 1030, 658),
    (520, 660, 659, 733), (861, 660, 1030, 733),
    (263, 809, 518, 882), (520, 809, 659, 882),
    (861, 809, 1030, 882), (861, 959, 1030, 1031),
]


def package_verified_pdfs(validation_results: list[tuple[Path, bool]], archive_path: Path) -> None:
    if not validation_results or not all(passed for _, passed in validation_results):
        raise ValueError("Cannot create ZIP because receipt validation did not pass")
    archive_path.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(archive_path, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        for pdf_path, _ in validation_results:
            archive.write(pdf_path, arcname=pdf_path.name)


def generate_receipts(input_path: Path, output_dir: Path) -> Path:
    operation_date = derive_operation_date(input_path)
    records = load_receipt_records(input_path)
    assets_dir = Path(__file__).resolve().parents[1] / "assets"
    archive_path = output_dir / f"{operation_date}.zip"
    report_path = output_dir / f"{operation_date}-validation-report.json"
    if archive_path.exists():
        raise FileExistsError(f"Refusing to overwrite existing archive: {archive_path}")
    output_dir.mkdir(parents=True, exist_ok=True)

    report: list[dict[str, object]] = []
    validation_results: list[tuple[Path, bool]] = []
    with tempfile.TemporaryDirectory(prefix=f"receipt-{operation_date}-") as temporary_dir:
        staging_dir = Path(temporary_dir)
        for record in records:
            pdf_path = staging_dir / safe_output_filename(record.output_stem)
            render_pdf(render_html(record, assets_dir / "receipt-template.html"), pdf_path, assets_dir)
            result = validate_pdf(pdf_path, record, assets_dir / "reference-page-sanitized.png", DYNAMIC_MASKS)
            validation_results.append((pdf_path, result.passed))
            report.append({
                "file": pdf_path.name,
                "passed": result.passed,
                "missing_fields": result.missing_fields,
                "static_visual_difference_ratio": result.visual_difference_ratio,
            })

        if not all(passed for _, passed in validation_results):
            report_path.write_text(json.dumps({"input": str(input_path), "operation_date": operation_date, "results": report}, ensure_ascii=False, indent=2), encoding="utf-8")
            raise ValueError(f"Receipt validation failed; see {report_path}")
        package_verified_pdfs(validation_results, archive_path)

    report_path.write_text(json.dumps({"input": str(input_path), "operation_date": operation_date, "results": report}, ensure_ascii=False, indent=2), encoding="utf-8")
    return archive_path


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate verified receipt PDFs and a date-named ZIP archive")
    parser.add_argument("input_xlsx", type=Path)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    print(generate_receipts(args.input_xlsx, args.output))


if __name__ == "__main__":
    main()
