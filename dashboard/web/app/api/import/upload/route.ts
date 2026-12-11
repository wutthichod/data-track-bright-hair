import fs from "node:fs";
import path from "node:path";
import { NextResponse } from "next/server";
import { FILES, INBOX, MAX_BYTES, inboxFiles, isLocal, readStatus, validateFile } from "@/lib/importer";

export const dynamic = "force-dynamic";

/** Upload one or more CSVs into the inbox. Each file is checked against the file it will replace. */
export async function POST(req: Request) {
  if (!isLocal(req)) return NextResponse.json({ error: "ใช้ได้เฉพาะบนเครื่องที่รัน dashboard" }, { status: 403 });
  if (readStatus().state === "running") return NextResponse.json({ error: "กำลังนำเข้าข้อมูลอยู่ รอให้เสร็จก่อน" }, { status: 409 });
  const form = await req.formData();
  const files = form.getAll("files").filter((f): f is File => f instanceof File);
  if (!files.length) return NextResponse.json({ error: "ไม่พบไฟล์" }, { status: 400 });
  fs.mkdirSync(INBOX, { recursive: true });
  const results = [];
  for (const f of files) {
    const name = path.basename(f.name).toLowerCase();
    if (!(name in FILES)) {
      results.push({ name: f.name, ok: false, errors: [`ชื่อไฟล์ต้องเป็นหนึ่งใน: ${Object.keys(FILES).join(", ")}`] });
      continue;
    }
    if (f.size > MAX_BYTES) {
      results.push({ name, ok: false, errors: ["ไฟล์ใหญ่เกิน 60 MB"] });
      continue;
    }
    const text = await f.text();
    const v = validateFile(name, text, f.size);
    if (v.ok) fs.writeFileSync(path.join(INBOX, name), text, "utf8");
    results.push(v);
  }
  return NextResponse.json({ results, inbox: inboxFiles() });
}

/** Remove a file from the inbox (before running). */
export async function DELETE(req: Request) {
  if (!isLocal(req)) return NextResponse.json({ error: "ใช้ได้เฉพาะบนเครื่องที่รัน dashboard" }, { status: 403 });
  const name = new URL(req.url).searchParams.get("name") ?? "";
  if (!(name in FILES)) return NextResponse.json({ error: "ชื่อไฟล์ไม่ถูกต้อง" }, { status: 400 });
  fs.rmSync(path.join(INBOX, name), { force: true });
  return NextResponse.json({ inbox: inboxFiles() });
}
