#!/usr/bin/env python3
"""Build dashboard/data/metrics.duckdb from the case-study database.

The source DB is attached READ ONLY. The output holds aggregates only (no customer_id),
and is written to a temp file first, then swapped in, so the web app never reads a
half-built file.

Usage (from the repo root):
    python dashboard/pipeline/build_metrics.py
    python dashboard/pipeline/build_metrics.py --as-of 2026-09-30   # rebuild as of a past date
"""
from __future__ import annotations

import argparse
import datetime as dt
import glob
import os
import sys

import duckdb

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", ".."))
DEFAULT_SRC = os.path.join(REPO, "bright.duckdb")
DEFAULT_OUT = os.path.join(REPO, "dashboard", "data", "metrics.duckdb")


def check(con: duckdb.DuckDBPyConnection) -> list[str]:
    """Return a list of problems; empty means the build is safe to publish."""
    problems: list[str] = []

    def one(sql: str):
        return con.execute(sql).fetchone()[0]

    for table in ["kpi_business", "kpi_new_customers"]:
        if one(f"SELECT count(*) FROM {table}") != 1:
            problems.append(f"{table} should have exactly 1 row")
    if one("SELECT count(*) FROM kpi_second_visit") != 2:
        problems.append("kpi_second_visit should have 1 row per gender")
    bad = one("""
        SELECT count(*) FROM (
            SELECT ret90 / n AS r FROM cohort_second_visit
            UNION ALL SELECT rate FROM visit_steps
        ) WHERE r < 0 OR r > 1 OR r IS NULL
    """)
    if bad:
        problems.append(f"{bad} rates outside 0..1")
    if one("SELECT count(*) FROM daily WHERE date > getvariable('as_of') - 7") != 7:
        problems.append("last 7 days are not all present in daily")
    leaked = one("""
        SELECT count(*) FROM information_schema.columns
        WHERE table_catalog = current_database() AND column_name ILIKE '%customer_id%'
    """)
    if leaked:
        problems.append("a customer_id column ended up in metrics.duckdb")
    return problems


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--src", default=DEFAULT_SRC, help="case-study DuckDB (read only)")
    ap.add_argument("--out", default=DEFAULT_OUT, help="metrics DuckDB to write")
    ap.add_argument("--as-of", help="YYYY-MM-DD; default = last day with bills in the source")
    args = ap.parse_args()

    if not os.path.exists(args.src):
        print(f"source DB not found: {args.src}", file=sys.stderr)
        return 1
    os.makedirs(os.path.dirname(os.path.abspath(args.out)), exist_ok=True)
    tmp = args.out + ".building"
    if os.path.exists(tmp):
        os.remove(tmp)

    con = duckdb.connect(tmp)
    con.execute(f"ATTACH '{args.src}' AS src (READ_ONLY)")
    if args.as_of:
        as_of = dt.date.fromisoformat(args.as_of)  # validates the format
        con.execute(f"SET VARIABLE as_of = DATE '{as_of.isoformat()}'")
    else:
        con.execute("SET VARIABLE as_of = (SELECT max(date) FROM src.mart.daily_features WHERE bills > 0)")
    as_of = con.execute("SELECT getvariable('as_of')").fetchone()[0]
    print(f"as_of = {as_of}")

    for path in sorted(glob.glob(os.path.join(HERE, "sql", "*.sql"))):
        print(f"  run {os.path.basename(path)}")
        with open(path, encoding="utf-8") as f:
            con.execute(f.read())

    con.execute(
        "CREATE OR REPLACE TABLE meta AS SELECT getvariable('as_of') AS as_of, "
        "current_localtimestamp() AS built_at, ? AS source",
        [os.path.basename(args.src)],
    )

    problems = check(con)
    con.execute("DETACH src")
    con.close()
    if problems:
        print("CHECKS FAILED, metrics not published:", file=sys.stderr)
        for p in problems:
            print(f"  - {p}", file=sys.stderr)
        return 2

    os.replace(tmp, args.out)
    print(f"wrote {args.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
