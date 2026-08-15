---
name: xlsx-to-receipt
description: Use when converting a daily 51Talk receipt Excel workbook such as `【26年】发票收据开具 0815.xlsx` into individually named E-receipt PDFs and a date-named ZIP, especially when each PDF must match a locked HTML receipt template and pass text and visual validation before release.
---

# XLSX to Receipt

Generate controlled receipt batches. Treat the bundled template and logo as locked assets; treat Excel row values as the only dynamic content.

## Run

1. Read [references/excel-schema.md](references/excel-schema.md) and confirm the workbook has the required headers.
2. Keep the workbook filename suffix as the four-digit operation date, for example `0815`.
3. Run from this skill folder:

```powershell
python scripts/generate_receipts.py "C:\path\【26年】发票收据开具 0815.xlsx" --output "C:\path\receipt-output"
```

4. Report the generated `<date>.zip` only when the command succeeds. If it fails, open `<date>-validation-report.json`; do not manually zip the staging PDFs.

## Non-negotiable rules

- Do not use Word mail merge, a system print dialog, or another template.
- Do not alter `assets/receipt-template.html`, `assets/source-receipt-logo.png`, or `assets/reference-page-sanitized.png` while processing a normal batch.
- Keep the `命名` column as the filename authority. If it repeats, append `1`, `2`, and so on after the existing stem, as the legacy web-rename process did.
- Require every PDF to be exactly one A4 page, contain its row’s required fields, and pass fixed-region image comparison. A failed record prevents ZIP creation.
- Do not place reports, HTML, or source Excel files in the ZIP; ZIP root must contain PDFs only.

## Resources

| Resource | Purpose |
| --- | --- |
| `scripts/generate_receipts.py` | Batch command and ZIP gate |
| `scripts/receipt_core.py` | Excel mapping, naming, HTML substitution |
| `scripts/render_pdf.mjs` | Bundled Chromium PDF renderer |
| `scripts/validate_receipts.py` | Text, page-count, and fixed-region checks |
| `assets/receipt-template.html` | Locked A4 HTML/CSS template |
| `references/workflow.md` | Failure handling and acceptance workflow |
