import Link from "next/link";
import type { CampaignRow, Campaigns, Effect } from "@/lib/metrics";
import { baht, daysBetween, num, pct, thDate, thMonth, thMonthShort } from "@/lib/format";
import { CampaignSelect } from "./CampaignSelect";
import { type LinePoint } from "./LineChart";
import { MultiLineChart } from "./MultiLineChart";
import { Card, SectionHeading } from "./ui";

export const GOAL_TH: Record<string, string> = {
  acquisition: "หาลูกค้าใหม่",
  retention: "รักษาลูกค้า",
  traffic: "เพิ่มคนเข้าร้าน",
  upsell: "เพิ่มยอดต่อบิล",
  manual: "ส่วนลดที่พนักงานใส่เอง",
};

const MIN_N = 30;

const bahtShort = (v: number) => (Math.abs(v) >= 1_000_000 ? `฿${(v / 1_000_000).toFixed(2)} ล้าน` : baht(v));

type Verdict = { label: string; cls: string };
function verdict(e: Effect | null): Verdict {
  if (!e || e.n < MIN_N) return { label: "ข้อมูลน้อย", cls: "bg-page text-ink-muted" };
  if (e.lift - e.margin > 0) return { label: "กลับมามากกว่า", cls: "bg-apricot text-ink" };
  if (e.lift + e.margin < 0) return { label: "กลับมาน้อยกว่า", cls: "bg-brown-700 text-white" };
  return { label: "ไม่ต่างชัด", cls: "bg-peach-50 text-ink" };
}

const pts = (x: number) => {
  const r = Math.round(x * 100);
  return `${r > 0 ? "+" : r < 0 ? "−" : ""}${Math.abs(r)} จุด`;
};

function caveat(c: CampaignRow): string | null {
  if (c.family === "package") return "แพ็กเกจจ่ายเงินล่วงหน้า ลูกค้าต้องกลับมาใช้สิทธิ์อยู่แล้ว ผลต่อการกลับมาจึงสูงเกินจริง";
  if (c.family === "manual") return "พนักงานมักให้ส่วนลดเองกับลูกค้าประจำ ผลต่อลูกค้าเก่าอาจสูงเพราะเป็นคนที่จะกลับมาอยู่แล้ว";
  return null;
}

function verdictSentence(e: Effect): { main: string; sub?: string } {
  if (e.n < MIN_N) return { main: `มีคนใช้แค่ ${num(e.n)} คน ยังสรุปไม่ได้` };
  const d = Math.round(Math.abs(e.lift) * 100);
  const lo = Math.max(0, Math.round((Math.abs(e.lift) - e.margin) * 100));
  const hi = Math.round((Math.abs(e.lift) + e.margin) * 100);
  if (e.lift - e.margin > 0) return { main: `กลับมามากกว่าคนที่ไม่ใช้โปร ${d} จุด`, sub: `ค่าจริงน่าจะอยู่ระหว่าง ${lo}–${hi} จุด` };
  if (e.lift + e.margin < 0) return { main: `กลับมาน้อยกว่าคนที่ไม่ใช้โปร ${d} จุด`, sub: `ค่าจริงน่าจะอยู่ระหว่าง ${lo}–${hi} จุด` };
  return { main: "ต่างจากคนที่ไม่ใช้โปรน้อยมาก สรุปไม่ได้ว่าดีหรือแย่กว่า" };
}

function EffectCard({ title, who, e, extra }: { title: string; who: string; e: Effect | null; extra?: string }) {
  const v = verdict(e);
  const max = e ? Math.max(e.rate, e.expected, 0.01) * 1.15 : 1;
  const bars = e
    ? [
        { label: "ใช้แคมเปญนี้", sub: `${num(e.n)} คน`, value: e.rate, cls: "bg-orange" },
        { label: "ไม่ใช้โปร", sub: "เดือนและเพศเดียวกัน", value: e.expected, cls: "bg-peach-200" },
      ]
    : [];
  const s = e ? verdictSentence(e) : null;
  return (
    <Card className="gap-4">
      <div className="flex items-start justify-between gap-3">
        <div>
          <h3 className="text-[17px] font-semibold">{title}</h3>
          <p className="text-[13px] text-ink-muted">{who}</p>
        </div>
        <span className={`shrink-0 rounded-full px-3 py-1 text-xs font-semibold ${v.cls}`}>{v.label}</span>
      </div>
      {e && s ? (
        <>
          <ul className="flex flex-col gap-3" aria-label="สัดส่วนที่กลับมา">
            {bars.map((b) => (
              <li key={b.label} className="grid grid-cols-[7.5rem_1fr] items-center gap-3">
                <span className="leading-tight">
                  <span className="block text-[14px] font-semibold">{b.label}</span>
                  <span className="block text-[12px] text-ink-muted">{b.sub}</span>
                </span>
                <span className="flex items-center gap-2">
                  <span className={`h-7 rounded-md ${b.cls}`} style={{ width: `${(b.value / max) * 85}%` }} />
                  <span className="text-[20px] font-bold tabular-nums">{pct(b.value)}</span>
                </span>
              </li>
            ))}
          </ul>
          <div className="rounded-lg bg-page px-4 py-3">
            <p className="text-[15px] font-semibold">{s.main}</p>
            {s.sub && <p className="text-[12.5px] text-ink-muted">{s.sub}</p>}
          </div>
          {extra && <p className="text-[13px] leading-relaxed">{extra}</p>}
        </>
      ) : (
        <p className="rounded-lg bg-page p-3 text-[13.5px] text-ink-muted">ไม่มีลูกค้ากลุ่มนี้ใช้แคมเปญนี้ หรือยังติดตามได้ไม่ครบ 90 วัน</p>
      )}
    </Card>
  );
}

function WhoBars({ rows, title, order, labels }: { rows: { level: string; campaign: number; all: number }[]; title: string; order: string[]; labels: Record<string, string> }) {
  const sorted = order.map((o) => rows.find((r) => r.level === o)).filter((r): r is NonNullable<typeof r> => !!r);
  if (!sorted.length) return null;
  const max = Math.max(...sorted.flatMap((r) => [r.campaign, r.all]), 0.01);
  return (
    <div className="flex flex-col gap-2 rounded-xl bg-page p-4">
      <h4 className="text-[14.5px] font-semibold">{title}</h4>
      <ul className="flex flex-col gap-2">
        {sorted.map((r) => (
          <li key={r.level} className="grid grid-cols-[5.5rem_1fr] items-center gap-2 text-[12.5px]">
            <span>{labels[r.level] ?? r.level}</span>
            <span className="flex flex-col gap-0.5">
              <span className="flex items-center gap-1.5">
                <span className="h-2.5 rounded-sm bg-orange" style={{ width: `${(r.campaign / max) * 80}%` }} />
                <span className="tabular-nums">{pct(r.campaign)}</span>
              </span>
              <span className="flex items-center gap-1.5">
                <span className="h-2.5 rounded-sm bg-peach-200" style={{ width: `${(r.all / max) * 80}%` }} />
                <span className="tabular-nums text-ink-muted">{pct(r.all)}</span>
              </span>
            </span>
          </li>
        ))}
      </ul>
    </div>
  );
}

export function CampaignsView({ d }: { d: Campaigns }) {
  const c = d.selected;
  if (!c || !d.detail) return <p className="text-ink-muted">ยังไม่มีแคมเปญที่ใช้อย่างน้อย 30 ครั้ง</p>;
  const active = daysBetween(c.lastUsed, d.meta.asOf) <= 31;
  const en = c.effectNew;
  const er = c.effectReturn;
  const extraReturners = en && en.n >= MIN_N && en.lift - en.margin > 0 ? en.lift * en.n : null;
  const costPerExtra = extraReturners ? en!.discount / extraReturners : null;
  const note = caveat(c);
  const monthly = d.detail.monthly;
  const long = monthly.length > 30;
  const points: LinePoint[] = monthly.map((m, i) => {
    const mm = m.month.slice(5, 7);
    const yy = String(Number(m.month.slice(0, 4)) + 543).slice(2);
    const show = mm === "01" ? `${thMonthShort(m.month)} ${yy}` : !long && mm === "07" ? thMonthShort(m.month) : "";
    return { x: show, tip: thMonth(m.month), v: m.uses, detail: `ส่วนลด ${baht(m.discount)}` };
  });
  const m = d.detail.money;
  const who = (dim: string) => d.detail!.who.filter((w) => w.dim === dim);

  return (
    <>
      <section className="flex flex-col gap-4">
        <CampaignSelect options={d.list.map((x) => ({ id: x.id, name: x.name, goal: x.goal, uses: x.uses }))} value={c.id} goalLabels={GOAL_TH} />
        <Card className="gap-2">
          <div className="flex flex-wrap items-center gap-2">
            <span className="rounded-full bg-peach-100 px-3 py-1 text-xs font-semibold">{GOAL_TH[c.goal] ?? c.goal}</span>
            <span className={`rounded-full px-3 py-1 text-xs font-semibold ${active ? "bg-orange text-ink" : "bg-page text-ink-muted"}`}>
              {active ? "ยังใช้อยู่" : "ไม่ได้ใช้แล้ว"}
            </span>
          </div>
          <h2 className="text-2xl font-bold tracking-tight">{c.name}</h2>
          <p className="text-[14px] text-ink-muted">
            ใช้ครั้งแรก {thDate(c.firstUsed, true)} ล่าสุด {thDate(c.lastUsed, true)}
          </p>
          {m && (
            <div className="mt-3 grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
              <div>
                <p className="text-[13px] text-ink-muted">รายได้จากบิลที่ใช้แคมเปญนี้</p>
                <p className="text-3xl font-bold tracking-tight tabular-nums">{bahtShort(m.revenue)}</p>
                <p className="text-[12.5px] text-ink-muted">{num(m.bills)} บิล หลังหักส่วนลดแล้ว</p>
              </div>
              <div>
                <p className="text-[13px] text-ink-muted">ส่วนลดที่ให้ไป</p>
                <p className="text-3xl font-bold tracking-tight tabular-nums">{bahtShort(m.discount)}</p>
                <p className="text-[12.5px] text-ink-muted">{pct(m.discount / (m.revenue + m.discount))} ของยอดก่อนลด</p>
              </div>
              <div>
                <p className="text-[13px] text-ink-muted">ลูกค้าใหม่ที่ได้</p>
                <p className="text-3xl font-bold tracking-tight tabular-nums">{num(m.newCustomers)} <span className="text-base font-medium text-ink-muted">คน</span></p>
                <p className="text-[12.5px] text-ink-muted">มาครั้งแรกด้วยแคมเปญนี้</p>
              </div>
              <div>
                <p className="text-[13px] text-ink-muted">ลูกค้าใหม่ที่กลับมาครั้งที่ 2 แล้ว</p>
                <p className="text-3xl font-bold tracking-tight tabular-nums">
                  {m.newCustomers ? (
                    <>
                      {num(m.newReturned)} <span className="text-base font-medium text-ink-muted">คน</span>
                    </>
                  ) : (
                    "–"
                  )}
                </p>
                <p className="text-[12.5px] text-ink-muted">
                  {m.newCustomers ? `${pct(m.newReturned / m.newCustomers)} ของลูกค้าใหม่ บางคนเพิ่งมา ยังมีเวลากลับ` : "แคมเปญนี้ไม่ได้ใช้กับลูกค้าใหม่"}
                </p>
              </div>
            </div>
          )}
        </Card>
      </section>

      <section className="grid gap-4 xl:grid-cols-[1fr_420px]">
        <Card className="gap-2">
          <h3 className="text-[17px] font-semibold">รายได้และส่วนลดรายเดือน (บาท)</h3>
          <div className="mt-2">
            <MultiLineChart
              labels={points.map((p) => p.x)}
              tips={monthly.map((r) => `${thMonth(r.month)} · ${num(r.uses)} บิล`)}
              series={[
                { name: "รายได้จากบิลที่ใช้แคมเปญ", color: "var(--color-orange)", values: monthly.map((r) => r.revenue) },
                { name: "ส่วนลดที่ให้ไป", color: "var(--color-ink)", values: monthly.map((r) => r.discount) },
              ]}
              kind="count"
              width={720}
              height={300}
              ariaLabel="รายได้และส่วนลดของแคมเปญรายเดือน"
            />
          </div>
        </Card>
        <Card className="gap-3">
          <h3 className="text-[17px] font-semibold">ใครใช้แคมเปญนี้</h3>
          <div className="flex gap-4 text-xs text-ink-muted">
            <span className="flex items-center gap-1.5"><span className="size-3 rounded-[3px] bg-orange" />คนที่ใช้แคมเปญนี้</span>
            <span className="flex items-center gap-1.5"><span className="size-3 rounded-[3px] bg-peach-200" />ลูกค้าทั้งร้าน (2 ปีล่าสุด)</span>
          </div>
          <div className="grid gap-3">
            <WhoBars title="ลูกค้าใหม่หรือเก่า" rows={who("visit")} order={["new", "returning"]} labels={{ new: "มาครั้งแรก", returning: "เคยมาแล้ว" }} />
            <WhoBars title="เพศ" rows={who("gender")} order={["M", "F"]} labels={{ M: "ผู้ชาย", F: "ผู้หญิง" }} />
          </div>
        </Card>
      </section>

      <section className="flex flex-col gap-3.5">
        <SectionHeading title="รายละเอียด: เทียบกับคนที่ไม่ใช้โปร" sub="กลับมาภายใน 90 วัน เทียบกับคนที่ไม่ได้ใช้โปรในเดือนและเพศเดียวกัน" />
        {note && <p className="rounded-xl bg-peach-100 px-4 py-3 text-[13.5px] leading-relaxed">{note}</p>}
        <div className="grid gap-4 lg:grid-cols-2">
          <EffectCard
            title="ลูกค้าใหม่ที่มาครั้งแรกด้วยแคมเปญนี้"
            who="กลับมาครั้งที่ 2 ภายใน 90 วัน"
            e={en}
            extra={costPerExtra !== null ? `ส่วนลดที่ให้ลูกค้าใหม่ ${baht(en!.discount)} ได้ลูกค้าที่กลับมาเพิ่มราว ${num(extraReturners!)} คน หรือ ${baht(costPerExtra)} ต่อคน` : undefined}
          />
          <EffectCard title="ลูกค้าเก่าที่ใช้แคมเปญนี้" who="มาครั้งถัดไปภายใน 90 วัน (เทียบในครั้งที่มาเดียวกัน)" e={er} />
        </div>
        <p className="text-xs leading-relaxed text-ink-muted">
          เป็นความสัมพันธ์ ไม่ใช่เหตุและผล คนที่เลือกใช้โปรอาจต่างจากคนอื่นตั้งแต่แรก
          ถ้าจะรู้ผลจริง ให้ทดลองส่งโปรให้ลูกค้าครึ่งหนึ่งแล้วเทียบกับอีกครึ่ง
        </p>
      </section>

      <section className="flex flex-col gap-3.5">
        <SectionHeading title="ทุกแคมเปญ" sub="ที่ใช้อย่างน้อย 30 ครั้ง กดชื่อเพื่อดูรายละเอียด" />
        <Card className="overflow-x-auto">
          <table className="w-full min-w-[900px] border-separate border-spacing-y-1 text-left text-[13.5px]">
            <thead className="text-[12.5px] text-ink-muted">
              <tr>
                <th className="px-3 font-medium">แคมเปญ</th>
                <th className="px-3 font-medium">เป้าหมาย</th>
                <th className="px-3 text-right font-medium whitespace-nowrap">ใช้ (ครั้ง)</th>
                <th className="px-3 font-medium">ช่วงที่ใช้</th>
                <th className="px-3 font-medium">ลูกค้าใหม่กลับมา</th>
                <th className="px-3 font-medium">ลูกค้าเก่ากลับมา</th>
              </tr>
            </thead>
            <tbody>
              {d.list.map((x) => {
                const vn = verdict(x.effectNew);
                const vr = verdict(x.effectReturn);
                const sel = x.id === c.id;
                return (
                  <tr key={x.id} className={sel ? "bg-peach-50" : "bg-page"}>
                    <td className="rounded-l-lg px-3 py-2.5 font-semibold">
                      <Link href={`/campaigns?c=${x.id}`} scroll={false} className="underline-offset-4 hover:underline focus-visible:outline-2 focus-visible:outline-orange-strong" aria-current={sel ? "true" : undefined}>
                        {x.name}
                      </Link>
                    </td>
                    <td className="px-3 py-2.5 whitespace-nowrap">{GOAL_TH[x.goal] ?? x.goal}</td>
                    <td className="px-3 py-2.5 text-right tabular-nums">{num(x.uses)}</td>
                    <td className="px-3 py-2.5 whitespace-nowrap text-ink-muted">
                      {thMonth(x.firstUsed)} – {thMonth(x.lastUsed)}
                    </td>
                    <td className="px-3 py-2.5 whitespace-nowrap">
                      <span className={`rounded-full px-2.5 py-0.5 text-xs font-semibold whitespace-nowrap ${vn.cls}`}>{vn.label}</span>
                      {x.effectNew && x.effectNew.n >= MIN_N && <span className="ml-2 text-[12.5px] text-ink-muted tabular-nums">{pts(x.effectNew.lift)}</span>}
                    </td>
                    <td className="rounded-r-lg px-3 py-2.5 whitespace-nowrap">
                      <span className={`rounded-full px-2.5 py-0.5 text-xs font-semibold whitespace-nowrap ${vr.cls}`}>{vr.label}</span>
                      {x.effectReturn && x.effectReturn.n >= MIN_N && <span className="ml-2 text-[12.5px] text-ink-muted tabular-nums">{pts(x.effectReturn.lift)}</span>}
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </Card>
      </section>
    </>
  );
}
