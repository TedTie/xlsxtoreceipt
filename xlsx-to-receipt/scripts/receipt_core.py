from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime
from decimal import Decimal
from pathlib import Path
import html as html_lib
import re

import openpyxl


REQUIRED_COLUMNS = {
    "receipent name 收据人姓名": "recipient_name",
    "student ID 学员ID": "student_id",
    "purchased date 付费日期": "purchase_date",
    "票据使用代码": "invoice_number",
    "票据套餐名字": "package_name",
    "票据套餐数量": "quantity",
    "票据套餐价格": "price",
    "命名": "output_stem",
}
DATE_SUFFIX = re.compile(r"(\d{4})(?=\.[^.]+$)")
UNSAFE_FILENAME = re.compile(r'[<>:"/\\|?*]|(?:^|[\\/])\.\.(?:[\\/]|$)')


@dataclass(frozen=True)
class ReceiptRecord:
    recipient_name: str
    student_id: str
    purchase_date: str
    invoice_number: str
    package_name: str
    quantity: str
    price: str
    output_stem: str


def derive_operation_date(input_path: Path) -> str:
    match = DATE_SUFFIX.search(input_path.name)
    if not match:
        raise ValueError("Input filename must end with a four-digit operation date before .xlsx")
    return match.group(1)


def _text(value: object) -> str:
    if value is None:
        return ""
    return str(value).replace("\r", "").replace("\n", "").strip()


def _date_text(value: object) -> str:
    if isinstance(value, (date, datetime)):
        return value.strftime("%Y-%m-%d")
    return _text(value)


def _quantity_text(value: object) -> str:
    if isinstance(value, float) and value.is_integer():
        return str(int(value))
    return _text(value)


def _money_text(value: object) -> str:
    try:
        return f"{Decimal(_text(value).replace(',', '')):,.2f}"
    except Exception as exc:
        raise ValueError(f"Invalid receipt price: {value!r}") from exc


def safe_output_filename(stem: str) -> str:
    normalized = _text(stem)
    if not normalized or UNSAFE_FILENAME.search(normalized):
        raise ValueError(f"Output name is empty or unsafe: {stem!r}")
    return f"{normalized}.pdf"


def load_receipt_records(workbook_path: Path) -> list[ReceiptRecord]:
    workbook = openpyxl.load_workbook(workbook_path, data_only=True, read_only=False)
    if "Sheet1" not in workbook.sheetnames:
        raise ValueError("Workbook must contain Sheet1")
    sheet = workbook["Sheet1"]
    headers = {_text(value): index for index, value in enumerate(next(sheet.iter_rows(values_only=True)), start=1)}
    missing = [name for name in REQUIRED_COLUMNS if name not in headers]
    if missing:
        raise ValueError(f"Workbook is missing required columns: {', '.join(missing)}")

    records: list[ReceiptRecord] = []
    seen_names: set[str] = set()
    for row_number, row in enumerate(sheet.iter_rows(min_row=2, values_only=True), start=2):
        values = {field: row[headers[column] - 1] if headers[column] - 1 < len(row) else None for column, field in REQUIRED_COLUMNS.items()}
        if not any(value is not None and _text(value) for value in values.values()):
            continue
        output_stem = _text(values["output_stem"])
        suffix = 1
        while safe_output_filename(output_stem).casefold() in seen_names:
            output_stem = f"{_text(values['output_stem'])}{suffix}"
            suffix += 1
        record = ReceiptRecord(
            recipient_name=_text(values["recipient_name"]), student_id=_text(values["student_id"]),
            purchase_date=_date_text(values["purchase_date"]), invoice_number=_text(values["invoice_number"]),
            package_name=_text(values["package_name"]), quantity=_quantity_text(values["quantity"]),
            price=_money_text(values["price"]), output_stem=output_stem,
        )
        missing_fields = [field for field, value in record.__dict__.items() if not value]
        if missing_fields:
            raise ValueError(f"Row {row_number} has empty required fields: {', '.join(missing_fields)}")
        filename_key = safe_output_filename(record.output_stem).casefold()
        seen_names.add(filename_key)
        records.append(record)
    if not records:
        raise ValueError("Workbook contains no receipt records")
    return records


def render_html(record: ReceiptRecord, template_path: Path) -> str:
    html = template_path.read_text(encoding="utf-8")
    replacements = {
        "recipient_name": record.recipient_name, "student_id": record.student_id,
        "purchase_date": record.purchase_date, "invoice_number": record.invoice_number,
        "package_name": record.package_name, "quantity": record.quantity, "price": record.price,
    }
    for key, value in replacements.items():
        html = html.replace("{{" + key + "}}", html_lib.escape(value))
    if re.search(r"{{[a-z_]+}}", html):
        raise ValueError("Receipt template contains unreplaced placeholders")
    return html
