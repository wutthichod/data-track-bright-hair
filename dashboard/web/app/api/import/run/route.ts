import { NextResponse } from "next/server";
import { INBOX, inboxFiles, isLocal, readStatus, startJob } from "@/lib/importer";

export const dynamic = "force-dynamic";

export async function POST(req: Request) {
  if (!isLocal(req)) return NextResponse.json({ error: "ใช้ได้เฉพาะบนเครื่องที่รัน dashboard" }, { status: 403 });
  if (readStatus().state === "running") return NextResponse.json({ error: "กำลังนำเข้าข้อมูลอยู่แล้ว" }, { status: 409 });
  const inbox = inboxFiles();
  if (!inbox.length) return NextResponse.json({ error: "ยังไม่ได้อัปโหลดไฟล์" }, { status: 400 });
  if (inbox.some((f) => !f.ok)) return NextResponse.json({ error: "มีไฟล์ที่ไม่ผ่านการตรวจ ลบออกก่อน" }, { status: 400 });
  startJob(["--inbox", INBOX]);
  return NextResponse.json({ started: true });
}
