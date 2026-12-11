import { TrendView } from "@/components/trend";
import { PageHeader, SetupMessage } from "@/components/ui";
import { MissingMetricsError } from "@/lib/db";
import { thDate } from "@/lib/format";
import { getTrend, type Trend } from "@/lib/metrics";

export const dynamic = "force-dynamic";

export default async function TrendPage() {
  let t: Trend;
  try {
    t = await getTrend();
  } catch (e) {
    if (e instanceof MissingMetricsError) return <SetupMessage file={e.file} />;
    throw e;
  }
  return (
    <main className="mx-auto flex max-w-[1240px] flex-col gap-9 px-5 py-8 lg:px-10 lg:py-9">
      <PageHeader
        title="ภาพรวมร้าน"
        sub={`กราฟชุดนี้เลือกไว้ตายตัวว่าร้านควรดูอะไร ตัวเลขอัปเดตทุกครั้งที่นำเข้าข้อมูลใหม่ ข้อมูลถึง ${thDate(t.meta.asOf, true)}`}
      />
      <TrendView t={t} />
    </main>
  );
}
