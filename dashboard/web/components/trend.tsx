import type { ReactNode } from "react";
import type { Trend } from "@/lib/metrics";
import { pct, signedPct, thMonth, thMonthShort } from "@/lib/format";
import { VisitStepsChart } from "./charts";
import { GroupedBars } from "./GroupedBars";
import { MultiLineChart } from "./MultiLineChart";
import { Card, SectionHeading } from "./ui";

const INK = "var(--color-ink)";
const ORANGE = "var(--color-orange)";
const STRONG = "var(--color-orange-strong)";
const APRICOT = "var(--color-apricot)";
const PEACH = "var(--color-peach-200)";
const MUTED = "var(--color-ink-muted)";

const MONTHS = ["ม.ค.", "ก.พ.", "มี.ค.", "เม.ย.", "พ.ค.", "มิ.ย.", "ก.ค.", "ส.ค.", "ก.ย.", "ต.ค.", "พ.ย.", "ธ.ค."];
const CAT_TH: Record<string, string> = {
  "HAIR CUT": "ตัดผม", "HAIR UP": "ทำผม/เซ็ต", PROMOTION: "โปรโมชัน", PERM: "ดัด", COLOR: "ทำสี",
  BLEACHING: "ฟอกสี", KERATIN: "เคราติน", TEXTURING: "ยืด/ทำเท็กซ์เจอร์", TREATMENT: "ทรีทเมนต์",
  "PACKAGE SALE": "ขายแพ็กเกจ", CUNEX: "CUNEX", "ADS ON": "บริการเสริม", OTHER: "อื่นๆ",
};

/** A chart card: title, how to read it, the chart, and one line computed from the data. */
function ChartCard({ title, how, takeaway, children, className = "" }: { title: string; how: string; takeaway?: ReactNode; children: ReactNode; className?: string }) {
  return (
    <Card className={`gap-2 ${className}`}>
      <h3 className="text-[17px] font-semibold">{title}</h3>
      <p className="text-[13px] leading-relaxed text-ink-muted">{how}</p>
      <div className="mt-2">{children}</div>
      {takeaway && <p className="mt-1 rounded-lg bg-peach-50 px-3 py-2 text-[13.5px] leading-relaxed">{takeaway}</p>}
    </Card>
  );
}

const monthLabel = (m: string, i: number, all: string[]) => {
  const mm = m.slice(5, 7);
  const yy = String(Number(m.slice(0, 4)) + 543).slice(2);
  if (mm === "01") return `${thMonthShort(m)} ${yy}`;
  // first point gets a year label only if the next January is far enough away
  if (i === 0) return all.slice(1, 4).some((x) => x.slice(5, 7) === "01") ? "" : `${thMonthShort(m)} ${yy}`;
  return ["04", "07", "10"].includes(mm) ? thMonthShort(m) : "";
};

export function TrendView({ t }: { t: Trend }) {
  /* revenue & bills */
  const g = t.growth;
  const gl = g.at(-1);

  /* new customers per day by month */
  const years = Array.from(new Set(t.newPerDay.map((r) => r.year))).sort();
  const yearColors = [PEACH, APRICOT, STRONG, INK];
  const perDay = (y: number) => MONTHS.map((_, m) => t.newPerDay.find((r) => r.year === y && r.month === m + 1)?.perDay ?? null);
  const avg = MONTHS.map((_, m) => {
    const xs = t.newPerDay.filter((r) => r.month === m + 1).map((r) => r.perDay);
    return xs.length ? xs.reduce((a, b) => a + b, 0) / xs.length : null;
  });
  const lastYear = years.at(-1);
  const prevYear = years.at(-2);
  const below = lastYear && prevYear
    ? MONTHS.filter((_, m) => {
        const a = perDay(lastYear)[m];
        const b = perDay(prevYear)[m];
        return a !== null && b !== null && a < b;
      }).length
    : 0;
  const compared = lastYear && prevYear ? perDay(lastYear).filter((v, m) => v !== null && perDay(prevYear)[m] !== null).length : 0;

  /* ads vs new */
  const av = t.adsVsNew;
  const lastAds = [...av].reverse().find((r) => r.adsIdx !== null);
  const lastNew = av.at(-1);

  /* first bill mix */
  const fb = t.firstBill;
  const fbFirst = fb[0];
  const fbLast = fb.at(-1);

  /* return curve */
  const days = Array.from(new Set(t.curve.map((c) => c.day))).sort((a, b) => a - b);
  const curve = (gd: "M" | "F") => days.map((d) => t.curve.find((c) => c.gender === gd && c.day === d)?.pct ?? null);
  const p50 = (gd: "M" | "F") => t.returnWindow.find((r) => r.gender === gd)?.p50;
  const endM = curve("M").at(-1);
  const endF = curve("F").at(-1);

  /* cohort 90 days, this year vs last year */
  const cyears = Array.from(new Set(t.cohort90.map((c) => Number(c.cohort.slice(0, 4))))).sort();
  const cy = cyears.at(-1);
  const py = cyears.at(-2);
  const cohortOf = (y: number | undefined) =>
    MONTHS.map((_, m) => (y ? t.cohort90.find((c) => c.cohort === `${y}-${String(m + 1).padStart(2, "0")}-01`)?.rate ?? null : null));
  const cyVals = cohortOf(cy);
  const pyVals = cohortOf(py);
  const lastIdx = cyVals.map((v, i) => (v !== null ? i : -1)).filter((i) => i >= 0);
  const cats = lastIdx.length ? MONTHS.slice(0, Math.max(...lastIdx) + 1) : MONTHS;
  const worse = cats.filter((_, i) => cyVals[i] !== null && pyVals[i] !== null && (cyVals[i] as number) < (pyVals[i] as number)).length;
  const both = cats.filter((_, i) => cyVals[i] !== null && pyVals[i] !== null).length;

  const cats7 = t.categories.slice(0, 7);
  const catMax = Math.max(...cats7.flatMap((c) => [c.bills, c.revenue]));

  return (
    <>
      <section className="flex flex-col gap-3.5">
        <SectionHeading title="รายได้และจำนวนบิล" />
        <div className="grid gap-4 xl:grid-cols-[1fr_400px]">
          <ChartCard
            title="รายได้โตเพราะบิลใหญ่ขึ้น ไม่ใช่บิลมากขึ้น"
            how="ยอดรวม 12 เดือนย้อนหลัง ณ แต่ละเดือน เทียบกับทั้งปี 2566 (0% = เท่าปี 2566)"
            takeaway={gl && <>12 เดือนล่าสุด รายได้ {signedPct(gl.revenue)} จำนวนบิล {signedPct(gl.bills)} ยอดเฉลี่ยต่อบิล {signedPct(gl.avgBill)} เทียบกับปี 2566</>}
          >
            <MultiLineChart
              labels={g.map((r, i, a) => monthLabel(r.month, i, a.map((x) => x.month)))}
              tips={g.map((r) => `12 เดือนถึง ${thMonth(r.month)}`)}
              series={[
                { name: "รายได้", color: ORANGE, values: g.map((r) => r.revenue) },
                { name: "จำนวนบิล", color: INK, values: g.map((r) => r.bills) },
                { name: "ยอดเฉลี่ยต่อบิล", color: APRICOT, values: g.map((r) => r.avgBill), dashed: true },
              ]}
              kind="pct"
              zeroLine
              ariaLabel="การเปลี่ยนแปลงของรายได้ จำนวนบิล และยอดเฉลี่ยต่อบิล เทียบปี 2566"
            />
          </ChartCard>
          <ChartCard
            title="ตัดผมพาคนมา งานเคมีทำรายได้"
            how="สัดส่วนจำนวนบิลเทียบสัดส่วนรายได้ แยกตามบริการหลักของบิล 12 เดือนล่าสุด"
            takeaway={cats7[0] && <>ตัดผมเป็น {pct(cats7[0].bills)} ของบิล แต่ได้ {pct(cats7[0].revenue)} ของรายได้</>}
          >
            <ul className="flex flex-col gap-2.5">
              {cats7.map((c) => (
                <li key={c.cat} className="grid grid-cols-[6.5rem_1fr] items-center gap-2 text-[12.5px]">
                  <span className="truncate">{CAT_TH[c.cat] ?? c.cat}</span>
                  <span className="flex flex-col gap-0.5">
                    <span className="flex items-center gap-1.5">
                      <span className="h-2.5 rounded-sm bg-ink" style={{ width: `${(c.bills / catMax) * 85}%` }} />
                      <span className="tabular-nums text-ink-muted">{pct(c.bills)}</span>
                    </span>
                    <span className="flex items-center gap-1.5">
                      <span className="h-2.5 rounded-sm bg-orange" style={{ width: `${(c.revenue / catMax) * 85}%` }} />
                      <span className="tabular-nums text-ink-muted">{pct(c.revenue)}</span>
                    </span>
                  </span>
                </li>
              ))}
            </ul>
            <div className="mt-3 flex gap-4 text-xs text-ink-muted">
              <span className="flex items-center gap-1.5"><span className="size-3 rounded-[3px] bg-ink" />% ของบิล</span>
              <span className="flex items-center gap-1.5"><span className="size-3 rounded-[3px] bg-orange" />% ของรายได้</span>
            </div>
          </ChartCard>
        </div>
      </section>

      <section className="flex flex-col gap-3.5">
        <SectionHeading title="ลูกค้าใหม่" />
        <div className="grid gap-4 xl:grid-cols-[1fr_1fr]">
          <ChartCard
            title="ลูกค้าใหม่ต่อวัน แยกตามเดือน"
            how="ลูกค้าใหม่เฉลี่ยต่อวันที่ร้านเปิด แต่ละเส้นคือหนึ่งปี เส้นประคือค่าเฉลี่ยทุกปี ช่วงเปิดเทอม (ก.พ., ส.ค.–ก.ย.) สูงตามปกติ"
            takeaway={lastYear && prevYear && <>ปี {lastYear + 543} ต่ำกว่าปี {prevYear + 543} ใน {below} จาก {compared} เดือนที่เทียบได้</>}
          >
            <MultiLineChart
              labels={MONTHS}
              tips={MONTHS}
              series={[
                ...years.map((y, i) => ({ name: String(y + 543), color: yearColors[Math.max(0, yearColors.length - years.length + i)], values: perDay(y) })),
                { name: "ค่าเฉลี่ย", color: MUTED, values: avg, dashed: true },
              ]}
              kind="count"
              digits={1}
              ariaLabel="ลูกค้าใหม่ต่อวัน แยกเดือน แต่ละปี"
            />
          </ChartCard>
          <ChartCard
            title="งบโฆษณาเพิ่ม แต่ลูกค้าใหม่ไม่เพิ่ม"
            how="ค่าเฉลี่ย 3 เดือน เทียบกับค่าเฉลี่ยปี 2567 (100 = เท่าปี 2567)"
            takeaway={lastAds?.adsIdx != null && lastNew && <>งบโฆษณาอยู่ที่ {(lastAds.adsIdx / 100).toFixed(1)} เท่าของปี 2567 ขณะที่ลูกค้าใหม่อยู่ที่ {(lastNew.newIdx / 100).toFixed(1)} เท่า</>}
          >
            <MultiLineChart
              labels={av.map((r, i, a) => monthLabel(r.month, i, a.map((x) => x.month)))}
              tips={av.map((r) => thMonth(r.month))}
              series={[
                { name: "งบโฆษณา", color: ORANGE, values: av.map((r) => r.adsIdx) },
                { name: "ลูกค้าใหม่", color: INK, values: av.map((r) => r.newIdx) },
              ]}
              kind="count"
              ariaLabel="ดัชนีงบโฆษณาเทียบลูกค้าใหม่"
            />
          </ChartCard>
        </div>
        <ChartCard
          title="ลูกค้าใหม่ทำอะไรในครั้งแรก"
          how="สัดส่วนบริการหลักในบิลแรกของลูกค้าใหม่ รายเดือน 24 เดือนล่าสุด งานเคมี = สี ดัด ยืด ฟอก เคราติน"
          takeaway={fbFirst && fbLast && <>งานเคมีในบิลแรก {pct(fbFirst.chem)} ({thMonth(fbFirst.month)}) → {pct(fbLast.chem)} ({thMonth(fbLast.month)})</>}
        >
          <MultiLineChart
            labels={fb.map((r, i, a) => monthLabel(r.month, i, a.map((x) => x.month)))}
            tips={fb.map((r) => `${thMonth(r.month)} (${r.n} คน)`)}
            series={[
              { name: "ตัดผม", color: INK, values: fb.map((r) => r.cut) },
              { name: "งานเคมี", color: ORANGE, values: fb.map((r) => r.chem) },
              { name: "อื่นๆ", color: APRICOT, values: fb.map((r) => r.other), dashed: true },
            ]}
            kind="pct"
            width={1000}
            height={220}
            ariaLabel="สัดส่วนบริการในบิลแรกของลูกค้าใหม่"
          />
        </ChartCard>
      </section>

      <section className="flex flex-col gap-3.5">
        <SectionHeading title="การกลับมาใช้บริการ" />
        <div className="grid gap-4 xl:grid-cols-[440px_1fr]">
          <ChartCard
            title="ครั้งที่ 2 คือจุดที่เสียลูกค้ามากที่สุด"
            how="% ที่มาครั้งนี้ จากคนที่มาครั้งก่อนหน้า (ลูกค้าที่มาครั้งแรกอย่างน้อย 1 ปีก่อน)"
            takeaway={(() => {
              const m = t.steps.find((s) => s.gender === "M" && s.toVisit === 2);
              const f = t.steps.find((s) => s.gender === "F" && s.toVisit === 2);
              return m && f ? <>ครั้งที่ 2: ชาย {pct(m.rate)} หญิง {pct(f.rate)} หลังจากนั้นส่วนใหญ่อยู่ต่อ</> : undefined;
            })()}
          >
            <div className="flex gap-4 text-[13px] font-medium">
              <span className="flex items-center gap-1.5"><span className="size-3 rounded-[3px] bg-ink" />ผู้ชาย</span>
              <span className="flex items-center gap-1.5"><span className="size-3 rounded-[3px] bg-orange" />ผู้หญิง</span>
            </div>
            <VisitStepsChart steps={t.steps} maxStep={9} />
          </ChartCard>
          <ChartCard
            title="ลูกค้ากลับมาเมื่อไหร่"
            how="% ที่กลับมาครั้งที่ 2 แล้ว นับจากวันที่มาครั้งแรก เส้นประแนวตั้ง = วันที่คนที่กลับมาครึ่งหนึ่งกลับแล้ว"
            takeaway={endM != null && endF != null && <>ภายใน 1 ปี ผู้ชายกลับมา {pct(endM)} ผู้หญิง {pct(endF)} ผู้หญิงกลับช้ากว่ามาก</>}
          >
            <MultiLineChart
              labels={days.map((x) => ([0, 91, 182, 273, 364].includes(x) ? (x === 0 ? "วันแรก" : `${x} วัน`) : ""))}
              tips={days.map((x) => `วันที่ ${x} หลังมาครั้งแรก`)}
              series={[
                { name: "ผู้ชาย", color: INK, values: curve("M") },
                { name: "ผู้หญิง", color: ORANGE, values: curve("F") },
              ]}
              kind="pct"
              ariaLabel="สัดส่วนที่กลับมาครั้งที่ 2 ตามจำนวนวันหลังมาครั้งแรก"
              markers={[
                ...(p50("M") ? [{ at: Math.round((p50("M") as number) / 7), label: `ชาย ${Math.round(p50("M") as number)} วัน`, color: INK }] : []),
                ...(p50("F") ? [{ at: Math.round((p50("F") as number) / 7), label: `หญิง ${Math.round(p50("F") as number)} วัน`, color: STRONG }] : []),
              ]}
            />
          </ChartCard>
        </div>
        {cy && py && (
          <ChartCard
            title={`กลับมาภายใน 90 วัน แยกตามเดือนที่มาครั้งแรก ปี ${py + 543} เทียบ ${cy + 543}`}
            how="% ของลูกค้าใหม่แต่ละเดือนที่กลับมาครั้งที่ 2 ภายใน 90 วัน แสดงเฉพาะเดือนที่ครบ 90 วันแล้ว"
            takeaway={both > 0 && <>ปี {cy + 543} ต่ำกว่าปีก่อนใน {worse} จาก {both} เดือนที่เทียบได้</>}
          >
            <GroupedBars
              categories={cats}
              series={[
                { name: `ปี ${py + 543}`, color: APRICOT, values: pyVals.slice(0, cats.length) },
                { name: `ปี ${cy + 543}`, color: INK, values: cyVals.slice(0, cats.length) },
              ]}
              width={1000}
              height={190}
              ariaLabel="อัตรากลับมาภายใน 90 วัน แยกตามเดือนที่มาครั้งแรก เทียบสองปี"
            />
          </ChartCard>
        )}
      </section>
    </>
  );
}
