import { NextResponse } from "next/server";
import { inboxFiles, isLocal, listBackups, readStatus } from "@/lib/importer";

export const dynamic = "force-dynamic";

export async function GET(req: Request) {
  if (!isLocal(req)) return NextResponse.json({ error: "ใช้ได้เฉพาะบนเครื่องที่รัน dashboard" }, { status: 403 });
  return NextResponse.json({ status: readStatus(), inbox: inboxFiles(), backups: listBackups() });
}
