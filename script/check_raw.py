"""Check that every raw.<table> has exactly as many rows as the CSV it was loaded
from (minus header). The source file is read from each table's _source_file column,
so tables loaded from data/raw, data/hub or data/external are all covered."""
import csv
import sys
from pathlib import Path

import duckdb

ROOT = Path(__file__).resolve().parent.parent

con = duckdb.connect(str(ROOT / "bright.duckdb"), read_only=True)
all_ok = True

tables = [t for (t,) in con.execute(
    "SELECT table_name FROM information_schema.columns "
    "WHERE table_schema = 'raw' AND column_name = '_source_file' ORDER BY 1").fetchall()]

print(f"{'table':<20}{'source':<45}{'csv':>9}{'raw':>9}  status")
for t in tables:
    src, n_raw = con.execute(f"SELECT any_value(_source_file), count(*) FROM raw.{t}").fetchone()
    path = ROOT / src
    if path.suffix.lower() != ".csv":     # e.g. raw.readme from README.txt
        continue
    if path.exists():
        with path.open(newline="", encoding="utf-8-sig") as fh:
            n_csv = sum(1 for row in csv.reader(fh) if row) - 1   # data rows, header excluded
    else:
        n_csv = None

    ok = n_csv is not None and n_raw == n_csv
    all_ok &= ok
    status = "OK" if ok else ("MISSING FILE" if n_csv is None else "MISMATCH")
    print(f"{t:<20}{src:<45}{n_csv if n_csv is not None else '-':>9}{n_raw:>9}  {status}")

con.close()
print("\nALL OK" if all_ok else "\nCHECK FAILED")
sys.exit(0 if all_ok else 1)