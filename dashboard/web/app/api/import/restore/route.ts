import { NextResponse } from "next/server";
import { isLocal, listBackups, readStatus, startJob } from "@/lib/importer";

export const dynamic = "force-dynamic";

export async function POST(req: Request) {
  if (!isLocal(req)) return NextResponse.json({ error: "ใช้ได้เฉพาะบนเครื่องที่รัน dashboard" }, { status: 403 });
  if (readStatus().state === "running") return NextResponse.json({ error: "กำลังนำเข้าข้อมูลอยู่" }, { status: 409 });
  const { id } = (await req.json().catch(() => ({}))) as { id?: string };
  if (!id || !listBackups().some((b) => b.id === id)) return NextResponse.json({ error: "ไม่พบชุดข้อมูลสำรอง" }, { status: 400 });
  startJob(["--restore", id]);
  return NextResponse.json({ started: true });
}
