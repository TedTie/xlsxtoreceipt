# XLSX to Receipt

An offline Codex Skill for converting a daily 51Talk receipt workbook into one verified PDF per row and one date-named ZIP file. It uses HTML/CSS and Chromium—not Word.

## What it produces

For `【26年】发票收据开具 0815.xlsx`, the command produces:

```text
receipt-output/
├── 0815.zip
└── 0815-validation-report.json
```

`0815.zip` contains only independently named, single-page PDF receipts.

## Install

Copy or link [xlsx-to-receipt](xlsx-to-receipt) into your Codex skills folder, then restart or refresh Codex skills. The package contains the HTML template, source logo, reference page, renderer, validation scripts, and tests.

## Use

Ask Codex to use the **XLSX to Receipt** Skill with your workbook, or run:

```powershell
cd xlsx-to-receipt
python scripts/generate_receipts.py "C:\path\【26年】发票收据开具 0815.xlsx" --output "C:\path\receipt-output"
```

Requirements: Codex Desktop’s bundled Python/Node runtime with Chromium/Playwright available. No Word installation or manual print dialog is used.

## Safety gate

Each generated PDF is checked against its Excel row and against the fixed visual structure of the approved sample. If any item fails, no ZIP is created; inspect `<date>-validation-report.json` instead.

See [workflow.md](xlsx-to-receipt/references/workflow.md) for the complete flow and [excel-schema.md](xlsx-to-receipt/references/excel-schema.md) for the required worksheet headers.
