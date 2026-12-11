import { ImportPanel } from "@/components/ImportPanel";
import { Card, PageHeader, SectionHeading } from "@/components/ui";
import { thDate } from "@/lib/format";
import { currentFiles, inboxFiles, listBackups, readStatus } from "@/lib/importer";
import { num } from "@/lib/format";

export const dynamic = "force-dynamic";
export const metadata = { title: "Bright Hair Studio | นำเข้าข้อมูล" };

const range = (a: string | null, b: string | null) =>
  a && b ? `${a.length > 7 ? thDate(a, true) : a} – ${b.length > 7 ? thDate(b, true) : b}` : "–";

export default function ImportPage() {
  const files = currentFiles();
  return (
    <main className="mx-auto flex max-w-[1100px] flex-col gap-8 px-5 py-8 lg:px-10 lg:py-9">
      <PageHeader
        title="นำเข้าข้อมูล"
        sub="อัปโหลดไฟล์ที่ export จาก POS หรือสรุปการตลาดชุดใหม่ ระบบจะตรวจไฟล์ คำนวณใหม่ทั้งหมดในพื้นที่ชั่วคราว แล้วค่อยเปลี่ยนเป็นข้อมูลชุดใหม่เมื่อทุกขั้นผ่าน ข้อมูลเดิมถูกสำรองไว้ย้อนกลับได้"
      />
      <ImportPanel initial={{ status: readStatus(), inbox: inboxFiles(), backups: listBackups() }} />
      <section className="flex flex-col gap-3.5">
        <SectionHeading title="ไฟล์ที่ใช้อยู่ตอนนี้" sub="ไฟล์ใหม่ต้องใช้ชื่อเดียวกันและมีคอลัมน์เหมือนเดิมทุกคอลัมน์ ไฟล์ที่อัปโหลดจะแทนที่ไฟล์เดิมทั้งไฟล์" />
        <Card className="overflow-x-auto">
          <table className="w-full min-w-[640px] text-left text-[13.5px]">
            <thead className="text-[12.5px] text-ink-muted">
              <tr>
                <th className="px-3 pb-2 font-medium">ไฟล์</th>
                <th className="px-3 pb-2 font-medium">ข้อมูล</th>
                <th className="px-3 pb-2 text-right font-medium">แถว</th>
                <th className="px-3 pb-2 font-medium">ช่วงวันที่</th>
                <th className="px-3 pb-2 font-medium">แก้ไขล่าสุด</th>
              </tr>
            </thead>
            <tbody>
              {files.map((f) => (
                <tr key={f.name} className="border-t border-page">
                  <td className="px-3 py-2.5 font-semibold">{f.name}</td>
                  <td className="px-3 py-2.5">{f.label}</td>
                  <td className="px-3 py-2.5 text-right tabular-nums">{num(f.rows)}</td>
                  <td className="px-3 py-2.5 whitespace-nowrap text-ink-muted">{range(f.dateMin, f.dateMax)}</td>
                  <td className="px-3 py-2.5 whitespace-nowrap text-ink-muted">{f.modified ?? "ไม่มีไฟล์"}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </Card>
      </section>
    </main>
  );
}
