import "server-only";
import { spawn } from "node:child_process";
import fs from "node:fs";
import path from "node:path";

/* Paths: web/ runs with cwd = dashboard/web */
export const DASH = path.resolve(process.cwd(), "..");
export const REPO = path.resolve(DASH, "..");
export const RAW = path.join(REPO, "data", "raw");
export const IMPORT_DIR = path.join(DASH, "data", "import");
export const INBOX = path.join(IMPORT_DIR, "inbox");
export const STATUS_FILE = path.join(IMPORT_DIR, "status.json");
export const BACKUPS = path.join(DASH, "data", "backups");
const SCRIPT = path.join(DASH, "pipeline", "import_data.py");

export const MAX_BYTES = 60 * 1024 * 1024;

/** Files the shop can replace. Same names as the POS / marketing exports in data/raw. */
export const FILES: Record<string, { label: string; dateCol?: string }> = {
  "bills.csv": { label: "บิล (1 แถวต่อบิล)", dateCol: "date" },
  "bill_items.csv": { label: "รายการในบิล", dateCol: "date" },
  "customers.csv": { label: "ลูกค้า", dateCol: "first_visit" },
  "promotions.csv": { label: "การใช้โปรโมชัน" },
  "daily.csv": { label: "สรุปรายวัน", dateCol: "date" },
  "monthly_summary.csv": { label: "สรุปรายเดือน", dateCol: "month" },
  "channels.csv": { label: "ช่องทางจองรายเดือน", dateCol: "ym" },
  "marketing_ads.csv": { label: "งบโฆษณารายเดือน", dateCol: "month" },
  "sponsorships.csv": { label: "สปอนเซอร์", dateCol: "month" },
  "staff.csv": { label: "รายชื่อตำแหน่งช่าง (รหัส)" },
};

export interface FileInfo {
  name: string;
  label: string;
  rows: number;
  sizeKb: number;
  modified: string | null;
  dateMin: string | null;
  dateMax: string | null;
}

export interface Validation extends FileInfo {
  ok: boolean;
  errors: string[];
}

const splitHeader = (line: string) => line.replace(/^﻿/, "").replace(/\r$/, "").split(",").map((h) => h.trim());

/** Read a CSV once: header, row count and min/max of its date column (first 10 chars). */
function scan(text: string, dateCol?: string) {
  const lines = text.split("\n");
  const header = splitHeader(lines[0] ?? "");
  const idx = dateCol ? header.indexOf(dateCol) : -1;
  let rows = 0;
  let min: string | null = null;
  let max: string | null = null;
  for (let i = 1; i < lines.length; i++) {
    const l = lines[i];
    if (!l.trim()) continue;
    rows++;
    if (idx >= 0) {
      // the date columns used here are never quoted and never contain commas
      const v = l.split(",")[idx]?.replace(/"/g, "").slice(0, 10);
      if (v && /^\d{4}-\d{2}/.test(v)) {
        if (!min || v < min) min = v;
        if (!max || v > max) max = v;
      }
    }
  }
  return { header, rows, min, max };
}

export function currentFiles(): FileInfo[] {
  return Object.entries(FILES).map(([name, meta]) => {
    const p = path.join(RAW, name);
    if (!fs.existsSync(p)) return { name, label: meta.label, rows: 0, sizeKb: 0, modified: null, dateMin: null, dateMax: null };
    const st = fs.statSync(p);
    const sc = scan(fs.readFileSync(p, "utf8"), meta.dateCol);
    return {
      name, label: meta.label, rows: sc.rows, sizeKb: Math.round(st.size / 1024),
      modified: st.mtime.toISOString().slice(0, 16).replace("T", " "), dateMin: sc.min, dateMax: sc.max,
    };
  });
}

export function validateFile(name: string, text: string, size: number): Validation {
  const meta = FILES[name];
  const base: Validation = { name, label: meta?.label ?? "", rows: 0, sizeKb: Math.round(size / 1024), modified: null, dateMin: null, dateMax: null, ok: false, errors: [] };
  if (!meta) return { ...base, errors: ["ชื่อไฟล์ไม่ตรงกับไฟล์ที่ระบบรู้จัก"] };
  if (size > MAX_BYTES) return { ...base, errors: ["ไฟล์ใหญ่เกิน 60 MB"] };
  const sc = scan(text, meta.dateCol);
  const errors: string[] = [];
  const cur = path.join(RAW, name);
  if (fs.existsSync(cur)) {
    const want = splitHeader(fs.readFileSync(cur, "utf8").split("\n")[0] ?? "");
    const missing = want.filter((c) => !sc.header.includes(c));
    const extra = sc.header.filter((c) => !want.includes(c));
    if (missing.length) errors.push(`ขาดคอลัมน์: ${missing.join(", ")}`);
    if (extra.length) errors.push(`มีคอลัมน์เกิน: ${extra.join(", ")}`);
    if (!missing.length && !extra.length && want.join(",") !== sc.header.join(",")) errors.push("ลำดับคอลัมน์ไม่ตรงกับไฟล์เดิม");
  }
  if (sc.rows === 0) errors.push("ไม่มีข้อมูล");
  return { ...base, rows: sc.rows, dateMin: sc.min, dateMax: sc.max, ok: errors.length === 0, errors };
}

export function inboxFiles(): Validation[] {
  if (!fs.existsSync(INBOX)) return [];
  return fs
    .readdirSync(INBOX)
    .filter((f) => f.endsWith(".csv"))
    .sort()
    .map((f) => {
      const p = path.join(INBOX, f);
      return validateFile(f, fs.readFileSync(p, "utf8"), fs.statSync(p).size);
    });
}

export interface JobStatus {
  state: "idle" | "running" | "done" | "failed";
  mode?: "import" | "restore";
  pid?: number;
  started_at?: string;
  finished_at?: string | null;
  steps?: { id: string; label: string; state: "pending" | "running" | "done" | "failed" }[];
  log?: string[];
  as_of_before?: string | null;
  as_of_after?: string | null;
  error?: string | null;
}

function alive(pid?: number) {
  if (!pid) return false;
  try {
    process.kill(pid, 0);
    return true;
  } catch {
    return false;
  }
}

export function readStatus(): JobStatus {
  if (!fs.existsSync(STATUS_FILE)) return { state: "idle" };
  try {
    const s = JSON.parse(fs.readFileSync(STATUS_FILE, "utf8")) as JobStatus;
    // a run that died without finishing (machine slept, killed) should not block forever
    if (s.state === "running" && !alive(s.pid)) return { ...s, state: "failed", error: "การนำเข้าหยุดกลางคัน ข้อมูลเดิมยังไม่ถูกแก้ ลองใหม่อีกครั้ง" };
    return s;
  } catch {
    return { state: "idle" };
  }
}

export interface Backup { id: string; label: string; asOf: string | null }

export function listBackups(): Backup[] {
  if (!fs.existsSync(BACKUPS)) return [];
  return fs
    .readdirSync(BACKUPS)
    .filter((d) => /^\d{8}-\d{6}$/.test(d))
    .sort()
    .reverse()
    .map((id) => {
      try {
        const m = JSON.parse(fs.readFileSync(path.join(BACKUPS, id, "manifest.json"), "utf8"));
        return { id, label: String(m.label ?? ""), asOf: m.as_of ?? null };
      } catch {
        return { id, label: "", asOf: null };
      }
    });
}

function python(): string {
  if (process.env.PYTHON) return process.env.PYTHON;
  const venv = path.join(REPO, ".venv", "bin", "python");
  return fs.existsSync(venv) ? venv : "python3";
}

/** Start the Python job in the background; it reports through status.json. */
export function startJob(args: string[]) {
  fs.mkdirSync(IMPORT_DIR, { recursive: true });
  const child = spawn(python(), [SCRIPT, ...args], { cwd: REPO, detached: true, stdio: "ignore" });
  child.unref();
}

/** The import endpoints change data on this machine: only answer requests made on this machine. */
export function isLocal(req: Request) {
  const host = (req.headers.get("host") ?? "").split(":")[0];
  return host === "localhost" || host === "127.0.0.1" || host === "[::1]";
}
