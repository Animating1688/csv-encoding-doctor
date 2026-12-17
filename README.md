# csv-encoding-doctor

Offline CSV/TSV encoding, BOM, delimiter and row-width diagnosis. Pure Python
standard library; read-only by default.

## Quick start

```bash
python3 scripts/csv_encoding_doctor.py sample.csv
python3 scripts/csv_encoding_doctor.py sample.csv --json
python3 scripts/csv_encoding_doctor.py sample.csv --write-utf8 sample.utf8.csv
```

## Files

- `SKILL.md` — skill instructions and triggers.
- `scripts/csv_encoding_doctor.py` — diagnostic/conversion CLI.
- `tests/test_csv_encoding_doctor.py` — fixture-based regression tests.

## Tests

```bash
python3 -m unittest discover -s tests -v
```
