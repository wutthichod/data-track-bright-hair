import { CampaignsView } from "@/components/campaigns";
import { PageHeader, SetupMessage } from "@/components/ui";
import { MissingMetricsError } from "@/lib/db";
import { thDate } from "@/lib/format";
import { getCampaigns, type Campaigns } from "@/lib/metrics";

export const dynamic = "force-dynamic";
export const metadata = { title: "Bright Hair Studio | ผลของแคมเปญ" };

export default async function CampaignsPage({ searchParams }: { searchParams: Promise<{ c?: string }> }) {
  const { c } = await searchParams;
  const id = c && /^\d+$/.test(c) ? Number(c) : null;
  let d: Campaigns;
  try {
    d = await getCampaigns(id);
  } catch (e) {
    if (e instanceof MissingMetricsError) return <SetupMessage file={e.file} />;
    throw e;
  }
  return (
    <main className="mx-auto flex max-w-[1240px] flex-col gap-8 px-5 py-8 lg:px-10 lg:py-9">
      <PageHeader
        title="ผลของแคมเปญ"
        sub={`แคมเปญที่ร้านเคยใช้ ใครใช้ และลูกค้าที่ใช้กลับมามากหรือน้อยกว่าปกติ ข้อมูลถึง ${thDate(d.meta.asOf, true)}`}
      />
      <CampaignsView d={d} />
    </main>
  );
}
