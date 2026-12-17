---
name: csv-encoding-doctor
description: "诊断并修复 CSV/TSV 的编码、BOM 与分隔符问题：识别 UTF-8、GBK/GB18030、Big5、UTF-16，判断分隔符和列数不齐，输出可复核报告，并可另存为 UTF-8 新文件。当用户说「CSV 乱码」「Excel 导出 CSV 打不开」「GBK 转 UTF-8」「分隔符不对」「列对不上」「批量转编码」时使用。Diagnose CSV/TSV encoding, BOM, delimiter and row-width problems offline; write a UTF-8 copy without touching the original."
metadata:
  version: "1.0.0"
license: Apache-2.0
---

# CSV Encoding Doctor

## When to use

Use this skill when a CSV/TSV file is unreadable or suspicious:

- Chinese text shows as mojibake after opening a CSV exported by Excel, ERP,
  government portals, or legacy systems.
- A file is UTF-8 but another tool expects UTF-8 with BOM, or vice versa.
- Columns look shifted because the file uses `;`, tab, or `|` instead of `,`.
- Some rows have a different number of fields than the header.
- The user asks to convert a CSV to UTF-8 without damaging the original.

Do not use it for `.xlsx`/`.xls` binary workbooks (use the spreadsheet skill),
for PDF/Word conversion, or for data cleaning beyond encoding/delimiter/shape
diagnosis.

## What it does

The bundled `scripts/csv_encoding_doctor.py` is offline and standard-library
only. It:

1. Detects BOM and candidate encodings (ASCII, UTF-8/UTF-8 BOM, GB18030/GBK,
   Big5, UTF-16, Latin-1 fallback) and scores decoded text for plausibility.
2. Detects the delimiter (`comma`, `tab`, `semicolon`, `pipe`) from a sample.
3. Parses rows, reports the header, row/column counts, empty rows, and rows
   whose field count differs from the first row.
4. Prints a short preview and warnings.
5. Optionally writes a new UTF-8 (or UTF-8 BOM) file. It refuses to overwrite
   an existing output path and never modifies the input file.

## Workflow

1. Run a read-only diagnosis first:

   ```bash
   python3 scripts/csv_encoding_doctor.py /path/to/file.csv
   ```

2. If the report is ambiguous, or the user knows the source, pin the encoding
   or delimiter:

   ```bash
   python3 scripts/csv_encoding_doctor.py /path/to/file.csv --encoding gb18030
   python3 scripts/csv_encoding_doctor.py /path/to/file.csv --delimiter ';'
   ```

3. Inspect the preview and warnings. If the preview still looks wrong, stop and
   ask the user for a known-good sample or the source system.

4. Convert to a new file only after the user agrees on the output path:

   ```bash
   python3 scripts/csv_encoding_doctor.py /path/to/file.csv \
     --write-utf8 /path/to/file.utf8.csv
   ```

   Add `--write-utf8-bom` instead when the target tool requires a BOM. Use
   `--out-delimiter ';'` to normalize the delimiter in the converted file.

5. Re-run diagnosis on the converted file and confirm the encoding is UTF-8 and
   the row/column counts match the original report.

## Safety and boundaries

- Read-only by default; conversion writes a new file and never edits the input.
- No network, no external packages, no upload of user data.
- Encoding detection is heuristic. UTF-8 and GB18030 can both decode some
  byte sequences; always check the preview and allow `--encoding` override.
- Big5 and GB18030 can both decode some Chinese text. Report candidates when
  scores are close; do not claim certainty without a preview.
- Very large files are read into memory in this prototype. If the user has a
  multi-gigabyte file, stream or split it first.
- Never treat a successful decode as proof that the content is semantically
  correct. Column meaning still needs domain review.

## Output

The default output is a human-readable report. `--json` returns the same data
as structured JSON for scripts or CI.
