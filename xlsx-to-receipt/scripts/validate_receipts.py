from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from PIL import Image, ImageChops, ImageDraw
import pypdfium2 as pdfium
from pypdf import PdfReader

from receipt_core import ReceiptRecord


@dataclass(frozen=True)
class TextValidationResult:
    passed: bool
    missing_fields: list[str]


@dataclass(frozen=True)
class ImageValidationResult:
    passed: bool
    difference_ratio: float


@dataclass(frozen=True)
class PdfValidationResult:
    passed: bool
    missing_fields: list[str]
    visual_difference_ratio: float


def _normalized(value: str) -> str:
    return " ".join(value.replace("\u00a0", " ").split()).casefold()


def validate_extracted_text(extracted_text: str, expected_fields: list[str]) -> TextValidationResult:
    actual = _normalized(extracted_text)
    missing = [field for field in expected_fields if _normalized(field) not in actual]
    return TextValidationResult(not missing, missing)


def render_first_pdf_page(pdf_path: Path) -> Image.Image:
    document = pdfium.PdfDocument(str(pdf_path))
    try:
        if len(document) != 1:
            raise ValueError(f"Expected one page, found {len(document)}")
        return document[0].render(scale=2).to_pil().convert("RGB")
    finally:
        document.close()


def compare_static_images(
    reference: Image.Image,
    candidate: Image.Image,
    dynamic_masks: list[tuple[int, int, int, int]],
    allowed_difference_ratio: float,
) -> ImageValidationResult:
    if reference.size != candidate.size:
        return ImageValidationResult(False, 1.0)
    reference_copy = reference.convert("RGB").copy()
    candidate_copy = candidate.convert("RGB").copy()
    for mask in dynamic_masks:
        ImageDraw.Draw(reference_copy).rectangle(mask, fill="white")
        ImageDraw.Draw(candidate_copy).rectangle(mask, fill="white")
    difference = ImageChops.difference(reference_copy, candidate_copy)
    changed = sum(1 for pixel in difference.get_flattened_data() if pixel != (0, 0, 0))
    ratio = changed / (reference.width * reference.height)
    return ImageValidationResult(ratio <= allowed_difference_ratio, ratio)


def validate_pdf(
    pdf_path: Path,
    record: ReceiptRecord,
    reference_path: Path,
    dynamic_masks: list[tuple[int, int, int, int]],
    allowed_difference_ratio: float = 0.06,
) -> PdfValidationResult:
    reader = PdfReader(pdf_path)
    if len(reader.pages) != 1:
        return PdfValidationResult(False, ["one-page PDF"], 1.0)
    expected_fields = [
        record.recipient_name, record.student_id, record.purchase_date, record.invoice_number,
        record.package_name, record.quantity, record.price,
    ]
    text_result = validate_extracted_text(reader.pages[0].extract_text() or "", expected_fields)
    with Image.open(reference_path) as reference:
        candidate = render_first_pdf_page(pdf_path)
        if candidate.size != reference.size:
            if max(abs(candidate.width - reference.width), abs(candidate.height - reference.height)) > 2:
                visual_result = ImageValidationResult(False, 1.0)
            else:
                candidate = candidate.resize(reference.size, Image.Resampling.LANCZOS)
                visual_result = compare_static_images(reference, candidate, dynamic_masks, allowed_difference_ratio)
        else:
            visual_result = compare_static_images(reference, candidate, dynamic_masks, allowed_difference_ratio)
    return PdfValidationResult(
        text_result.passed and visual_result.passed,
        text_result.missing_fields,
        visual_result.difference_ratio,
    )
