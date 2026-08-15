# Release workflow

1. Load records from `Sheet1` and derive the operation date from the input filename.
2. Render one HTML and one A4 PDF for each row with Chromium.
3. Validate each PDF: exactly one page; row-specific recipient, ID, date, invoice, package, quantity, and amount exist in extracted text; fixed visual regions pass comparison against `reference-page-sanitized.png`, while dynamic cells are masked.
4. If any record fails, create `<date>-validation-report.json` and stop. Do not generate a ZIP.
5. If all records pass, create `<date>.zip` containing the individual PDFs at its root and write the all-pass report.

The static-image allowance is 6%. It accommodates rasterization differences while retaining logo, border, company block, title, labels, table structure, and footer as validation targets.
