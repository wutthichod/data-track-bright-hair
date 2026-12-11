#!/usr/bin/env python3
"""Import new POS/marketing CSV exports and rebuild everything, safely.

    python dashboard/pipeline/import_data.py --inbox dashboard/data/import/inbox
    python dashboard/pipeline/import_data.py --restore 20261210-143000

How it stays safe:
  1. Each uploaded file must have exactly the same columns as the file it replaces in data/raw/.
  2. The whole pipeline (sql/01-06 -> bright.duckdb, then dashboard metrics) runs in a staging
     copy. Nothing in the repo changes until every step has passed.
  3. The new data may not end earlier than the current data, and the bill count may not drop by
     more than 10% (protects against importing a partial or old export by mistake).
  4. The current CSVs, bright.duckdb and metrics.duckdb are backed up before being replaced;
     the last 5 backups are kept and can be restored with --restore.
Progress is written to dashboard/data/import/status.json, which the web page polls.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import shutil
import subprocess
import sys
import traceback
from pathlib import Path

import duckdb

HERE = Path(__file__).resolve().parent
DASH = HERE.parent
REPO = DASH.parent
RAW = REPO / "data" / "raw"
IMPORT_DIR = DASH / "data" / "import"
STATUS = IMPORT_DIR / "status.json"
LOCK = IMPORT_DIR / "lock"
STAGING = IMPORT_DIR / "staging"
BACKUPS = DASH / "data" / "backups"
METRICS = DASH / "data" / "metrics.duckdb"
KEEP_BACKUPS = 5

ALLOWED = {
    "bills.csv", "bill_items.csv", "customers.csv", "promotions.csv", "daily.csv",
    "monthly_summary.csv", "channels.csv", "marketing_ads.csv", "sponsorships.csv", "staff.csv",
}

IMPORT_STEPS = [
    ("validate", "ตรวจไฟล์"),
    ("stage", "เตรียมพื้นที่ชั่วคราว"),
    ("build", "สร้างฐานข้อมูลใหม่ (clean, DQ, mart)"),
    ("metrics", "คำนวณตัวชี้วัดสำหรับ dashboard"),
    ("check", "เทียบกับข้อมูลเดิม"),
    ("backup", "สำรองข้อมูลเดิม"),
    ("publish", "ใช้ข้อมูลชุดใหม่"),
]
RESTORE_STEPS = [
    ("backup", "สำรองข้อมูลปัจจุบัน"),
    ("publish", "คืนข้อมูลจากชุดที่เลือก"),
]


class Status:
    def __init__(self, mode: str, steps: list[tuple[str, str]]):
        self.data = {
            "state": "running",
            "mode": mode,
            "pid": os.getpid(),
            "started_at": dt.datetime.now().isoformat(timespec="seconds"),
            "finished_at": None,
            "steps": [{"id": i, "label": l, "state": "pending"} for i, l in steps],
            "log": [],
            "as_of_before": None,
            "as_of_after": None,
            "error": None,
        }
        self.write()

    def write(self) -> None:
        IMPORT_DIR.mkdir(parents=True, exist_ok=True)
        tmp = STATUS.with_suffix(".tmp")
        tmp.write_text(json.dumps(self.data, ensure_ascii=False, indent=1), encoding="utf-8")
        os.replace(tmp, STATUS)

    def log(self, msg: str) -> None:
        print(msg, flush=True)
        self.data["log"] = (self.data["log"] + [msg])[-80:]
        self.write()

    def step(self, step_id: str, state: str) -> None:
        for s in self.data["steps"]:
            if s["id"] == step_id:
                s["state"] = state
        self.write()

    def finish(self, ok: bool, error: str | None = None) -> None:
        self.data["state"] = "done" if ok else "failed"
        self.data["error"] = error
        self.data["finished_at"] = dt.datetime.now().isoformat(timespec="seconds")
        for s in self.data["steps"]:
            if s["state"] == "running":
                s["state"] = "failed" if not ok else "done"
        self.write()


class ImportError_(Exception):
    """A problem the user can fix (shown on the page)."""


def acquire_lock() -> None:
    IMPORT_DIR.mkdir(parents=True, exist_ok=True)
    if LOCK.exists():
        try:
            pid = int(LOCK.read_text().strip() or 0)
            os.kill(pid, 0)  # still running?
            raise ImportError_("มีการนำเข้าข้อมูลกำลังทำงานอยู่ รอให้เสร็จก่อน")
        except (ProcessLookupError, ValueError):
            LOCK.unlink(missing_ok=True)  # stale lock from a crashed run
    fd = os.open(LOCK, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
    os.write(fd, str(os.getpid()).encode())
    os.close(fd)


def header_of(path: Path) -> list[str]:
    with open(path, encoding="utf-8-sig", newline="") as f:
        return [h.strip() for h in f.readline().rstrip("\r\n").split(",")]


def as_of_of(metrics_db: Path) -> str | None:
    if not metrics_db.exists():
        return None
    con = duckdb.connect(str(metrics_db), read_only=True)
    try:
        return str(con.execute("SELECT as_of FROM meta").fetchone()[0])
    finally:
        con.close()


def bill_count(bright_db: Path) -> int | None:
    if not bright_db.exists():
        return None
    con = duckdb.connect(str(bright_db), read_only=True)
    try:
        return int(con.execute("SELECT count(*) FROM mart.fct_bill").fetchone()[0])
    finally:
        con.close()


def run_sql_pipeline(root: Path, db: Path, st: Status) -> None:
    files = sorted(p for p in (root / "sql").glob("*.sql") if not p.name.startswith("00_"))
    cwd = os.getcwd()
    os.chdir(root)  # the SQL reads CSVs with paths relative to the project root
    con = duckdb.connect(str(db))
    try:
        for p in files:
            st.log(f"  รัน {p.name}")
            con.execute(p.read_text(encoding="utf-8"))
    finally:
        con.close()
        os.chdir(cwd)


def backup_current(st: Status, label: str) -> Path:
    stamp = dt.datetime.now().strftime("%Y%m%d-%H%M%S")
    dest = BACKUPS / stamp
    (dest / "raw").mkdir(parents=True, exist_ok=True)
    for name in sorted(ALLOWED):
        if (RAW / name).exists():
            shutil.copy2(RAW / name, dest / "raw" / name)
    if (REPO / "bright.duckdb").exists():
        shutil.copy2(REPO / "bright.duckdb", dest / "bright.duckdb")
    if METRICS.exists():
        shutil.copy2(METRICS, dest / "metrics.duckdb")
    (dest / "manifest.json").write_text(
        json.dumps({"label": label, "as_of": as_of_of(METRICS), "created_at": stamp}, ensure_ascii=False),
        encoding="utf-8",
    )
    st.log(f"  สำรองไว้ที่ {dest.relative_to(REPO)}")
    return dest


def prune_backups() -> None:
    if not BACKUPS.exists():
        return
    dirs = sorted(d for d in BACKUPS.iterdir() if d.is_dir())
    for d in dirs[:-KEEP_BACKUPS]:
        shutil.rmtree(d, ignore_errors=True)


def do_import(inbox: Path, allow_older: bool) -> None:
    st = Status("import", IMPORT_STEPS)
    try:
        acquire_lock()
    except ImportError_ as e:
        st.finish(False, str(e))
        return
    try:
        st.data["as_of_before"] = as_of_of(METRICS)

        st.step("validate", "running")
        files = sorted(p for p in inbox.glob("*.csv"))
        if not files:
            raise ImportError_("ยังไม่ได้อัปโหลดไฟล์")
        for p in files:
            if p.name not in ALLOWED:
                raise ImportError_(f"{p.name}: ไม่ใช่ไฟล์ที่ระบบรู้จัก")
            want, got = header_of(RAW / p.name), header_of(p)
            if want != got:
                missing = [c for c in want if c not in got]
                extra = [c for c in got if c not in want]
                raise ImportError_(f"{p.name}: คอลัมน์ไม่ตรงกับไฟล์เดิม ขาด {missing or '-'} เกิน {extra or '-'}")
            st.log(f"  {p.name} คอลัมน์ตรง")
        st.step("validate", "done")

        st.step("stage", "running")
        shutil.rmtree(STAGING, ignore_errors=True)
        STAGING.mkdir(parents=True)
        for sub in ("sql", "seeds"):
            shutil.copytree(REPO / sub, STAGING / sub)
        shutil.copytree(REPO / "data", STAGING / "data")
        for p in files:
            shutil.copy2(p, STAGING / "data" / "raw" / p.name)
        st.log(f"  แทนที่ {len(files)} ไฟล์ในพื้นที่ชั่วคราว")
        st.step("stage", "done")

        st.step("build", "running")
        staging_db = STAGING / "bright.duckdb"
        try:
            run_sql_pipeline(STAGING, staging_db, st)
        except duckdb.Error as e:
            st.log(f"  {e}")
            raise ImportError_(
                "ตรวจคุณภาพข้อมูลไม่ผ่าน ไฟล์อาจไม่ครบชุด (เช่น bills.csv กับ promotions.csv ต้องมาจาก export ช่วงเดียวกัน) ดูรายละเอียดใน log"
            ) from e
        st.step("build", "done")

        st.step("metrics", "running")
        staging_metrics = STAGING / "metrics.duckdb"
        r = subprocess.run(
            [sys.executable, str(HERE / "build_metrics.py"), "--src", str(staging_db), "--out", str(staging_metrics)],
            capture_output=True, text=True,
        )
        for line in (r.stdout + r.stderr).splitlines():
            st.log("  " + line)
        if r.returncode != 0:
            raise ImportError_("คำนวณตัวชี้วัดไม่ผ่าน check ดูรายละเอียดใน log")
        st.step("metrics", "done")

        st.step("check", "running")
        new_as_of = as_of_of(staging_metrics)
        st.data["as_of_after"] = new_as_of
        old_as_of = st.data["as_of_before"]
        if old_as_of and new_as_of and new_as_of < old_as_of and not allow_older:
            raise ImportError_(f"ข้อมูลใหม่จบที่ {new_as_of} เก่ากว่าข้อมูลเดิม ({old_as_of}) อาจเลือกไฟล์ผิดชุด")
        old_n, new_n = bill_count(REPO / "bright.duckdb"), bill_count(staging_db)
        if old_n and new_n is not None and new_n < old_n * 0.9:
            raise ImportError_(f"จำนวนบิลลดลงจาก {old_n:,} เป็น {new_n:,} ไฟล์อาจไม่ครบ")
        st.log(f"  ข้อมูลถึง {old_as_of} → {new_as_of}, บิล {old_n} → {new_n}")
        st.step("check", "done")

        st.step("backup", "running")
        backup_current(st, "ก่อนนำเข้า")
        st.step("backup", "done")

        st.step("publish", "running")
        for p in files:
            shutil.copy2(p, RAW / p.name)
        os.replace(staging_db, REPO / "bright.duckdb")
        os.replace(staging_metrics, METRICS)
        for p in files:
            p.unlink(missing_ok=True)
        shutil.rmtree(STAGING, ignore_errors=True)
        prune_backups()
        st.log("  เสร็จ")
        st.step("publish", "done")
        st.finish(True)
    except ImportError_ as e:
        st.log(f"หยุด: {e}")
        st.finish(False, str(e))
    except Exception as e:  # unexpected: keep the traceback in the log
        st.log(traceback.format_exc())
        st.finish(False, f"เกิดข้อผิดพลาด: {e}")
    finally:
        LOCK.unlink(missing_ok=True)


def do_restore(stamp: str) -> None:
    st = Status("restore", RESTORE_STEPS)
    try:
        acquire_lock()
    except ImportError_ as e:
        st.finish(False, str(e))
        return
    try:
        src = BACKUPS / stamp
        if not stamp.replace("-", "").isdigit() or not src.is_dir():
            raise ImportError_("ไม่พบชุดข้อมูลสำรองที่เลือก")
        st.data["as_of_before"] = as_of_of(METRICS)
        st.step("backup", "running")
        backup_current(st, "ก่อนย้อนกลับ")
        st.step("backup", "done")
        st.step("publish", "running")
        for p in (src / "raw").glob("*.csv"):
            if p.name in ALLOWED:
                shutil.copy2(p, RAW / p.name)
        if (src / "bright.duckdb").exists():
            shutil.copy2(src / "bright.duckdb", REPO / "bright.duckdb.restoring")
            os.replace(REPO / "bright.duckdb.restoring", REPO / "bright.duckdb")
        if (src / "metrics.duckdb").exists():
            shutil.copy2(src / "metrics.duckdb", METRICS.with_suffix(".restoring"))
            os.replace(METRICS.with_suffix(".restoring"), METRICS)
        st.data["as_of_after"] = as_of_of(METRICS)
        prune_backups()
        st.step("publish", "done")
        st.finish(True)
    except ImportError_ as e:
        st.finish(False, str(e))
    except Exception as e:
        st.log(traceback.format_exc())
        st.finish(False, f"เกิดข้อผิดพลาด: {e}")
    finally:
        LOCK.unlink(missing_ok=True)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--inbox", type=Path, help="folder with the new CSV files")
    g.add_argument("--restore", help="backup folder name, e.g. 20261210-143000")
    ap.add_argument("--allow-older", action="store_true", help="allow data that ends earlier than the current data")
    a = ap.parse_args()
    if a.inbox:
        do_import(a.inbox.resolve(), a.allow_older)
    else:
        do_restore(a.restore)
    final = json.loads(STATUS.read_text(encoding="utf-8"))
    return 0 if final["state"] == "done" else 1


if __name__ == "__main__":
    sys.exit(main())
