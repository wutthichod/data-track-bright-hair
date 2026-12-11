const TH_MONTHS = ["ม.ค.", "ก.พ.", "มี.ค.", "เม.ย.", "พ.ค.", "มิ.ย.", "ก.ค.", "ส.ค.", "ก.ย.", "ต.ค.", "พ.ย.", "ธ.ค."];

function parts(iso: string) {
  const [y, m, d] = iso.slice(0, 10).split("-").map(Number);
  return { y, m, d };
}

/** "31 ต.ค." or "31 ต.ค. 2569" (Buddhist year). */
export function thDate(iso: string, withYear = false): string {
  const { y, m, d } = parts(iso);
  return `${d} ${TH_MONTHS[m - 1]}${withYear ? ` ${y + 543}` : ""}`;
}

/** "ต.ค. 2569" */
export function thMonth(iso: string): string {
  const { y, m } = parts(iso);
  return `${TH_MONTHS[m - 1]} ${y + 543}`;
}

export function thMonthShort(iso: string): string {
  return TH_MONTHS[parts(iso).m - 1];
}

export function addDays(iso: string, days: number): string {
  const t = new Date(`${iso.slice(0, 10)}T00:00:00Z`);
  t.setUTCDate(t.getUTCDate() + days);
  return t.toISOString().slice(0, 10);
}

export function daysBetween(a: string, b: string): number {
  return Math.round((Date.parse(`${b}T00:00:00Z`) - Date.parse(`${a}T00:00:00Z`)) / 86_400_000);
}

export function lastDayOfMonth(iso: string): string {
  const { y, m } = parts(iso);
  return new Date(Date.UTC(y, m, 0)).toISOString().slice(0, 10);
}

export const num = (x: number, digits = 0) =>
  x.toLocaleString("en-US", { minimumFractionDigits: digits, maximumFractionDigits: digits });

export const baht = (x: number) => `฿${num(x)}`;

/** 0.057 -> "+6%" ; uses a real minus sign. */
export const signedPct = (x: number) => {
  const r = Math.round(x * 100);
  return `${r > 0 ? "+" : r < 0 ? "−" : ""}${Math.abs(r)}%`;
};

export const pct = (x: number) => `${Math.round(x * 100)}%`;

/** Difference of two rates in percentage points: "+9 จุด". */
export const signedPts = (a: number, b: number) => {
  const d = Math.round((a - b) * 100);
  return `${d >= 0 ? "+" : "−"}${Math.abs(d)} จุด`;
};

export const genderTh = (g: "M" | "F") => (g === "F" ? "ผู้หญิง" : "ผู้ชาย");

/** Same date one year earlier, as ISO. */
export const lastYear = (iso: string) => `${Number(iso.slice(0, 4)) - 1}${iso.slice(4, 10)}`;
