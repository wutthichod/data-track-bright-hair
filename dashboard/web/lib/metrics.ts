import "server-only";
import { withMetrics, type Row } from "./db";

export type Gender = "M" | "F";
export interface Meta { asOf: string; builtAt: string }

const n = (v: Row[string]) => (v === null || v === undefined ? null : Number(v));
const s = (v: Row[string]) => String(v);
const META_SQL = "SELECT as_of::VARCHAR AS as_of, strftime(built_at, '%Y-%m-%d %H:%M') AS built_at FROM meta";
const toMeta = (r: Row): Meta => ({ asOf: s(r.as_of), builtAt: s(r.built_at) });

export async function getMeta(): Promise<Meta> {
  return withMetrics(async (q) => toMeta((await q(META_SQL))[0]));
}

/* ---------- Current trend ---------- */

export interface Trend {
  meta: Meta;
  growth: { month: string; revenue: number; bills: number; avgBill: number }[];
  categories: { cat: string; bills: number; revenue: number }[];
  newPerDay: { year: number; month: number; perDay: number }[];
  adsVsNew: { month: string; newIdx: number; adsIdx: number | null }[];
  firstBill: { month: string; n: number; cut: number; chem: number; other: number }[];
  steps: { gender: Gender; toVisit: number; rate: number; base: number }[];
  curve: { gender: Gender; day: number; pct: number }[];
  returnWindow: { gender: Gender; p50: number }[];
  cohort90: { cohort: string; n: number; rate: number }[];
}

export type VisitStep = Trend["steps"][number];

export async function getTrend(): Promise<Trend> {
  return withMetrics(async (q) => {
    const meta = toMeta((await q(META_SQL))[0]);
    const g = await q(`SELECT month::VARCHAR AS month, revenue_chg, bills_chg, avg_bill_chg FROM trend_growth ORDER BY month`);
    const c = await q(`SELECT cat, bills_share, revenue_share FROM trend_category_share ORDER BY bills_share DESC`);
    const npd = await q(`SELECT year::INTEGER AS year, month::INTEGER AS month, per_day FROM trend_new_per_day ORDER BY year, month`);
    const av = await q(`SELECT month::VARCHAR AS month, new_idx, ads_idx FROM trend_ads_vs_new ORDER BY month`);
    const fb = await q(`
      SELECT month::VARCHAR AS month, n::INTEGER AS n, cut, chem, other FROM trend_first_bill_mix
      WHERE last_day(month) <= (SELECT as_of FROM meta) AND month > (SELECT as_of FROM meta) - INTERVAL 24 MONTH
      ORDER BY month`);
    const st = await q(`SELECT gender, to_visit::INTEGER AS to_visit, rate, base::INTEGER AS base FROM visit_steps ORDER BY gender DESC, to_visit`);
    const cu = await q(`SELECT gender, day::INTEGER AS day, pct FROM return_curve ORDER BY gender, day`);
    const rw = await q(`SELECT gender, p50 FROM return_window`);
    const co = await q(`
      SELECT cohort::VARCHAR AS cohort, n::INTEGER AS n, returned / n AS rate
      FROM cohort_curve WHERE gender = 'ALL' AND horizon = 90 AND mature AND cohort >= DATE '2023-02-01'
      ORDER BY cohort`);
    return {
      meta,
      growth: g.map((r) => ({ month: s(r.month), revenue: Number(r.revenue_chg), bills: Number(r.bills_chg), avgBill: Number(r.avg_bill_chg) })),
      categories: c.map((r) => ({ cat: s(r.cat), bills: Number(r.bills_share), revenue: Number(r.revenue_share) })),
      newPerDay: npd.map((r) => ({ year: Number(r.year), month: Number(r.month), perDay: Number(r.per_day) })),
      adsVsNew: av.map((r) => ({ month: s(r.month), newIdx: Number(r.new_idx), adsIdx: n(r.ads_idx) })),
      firstBill: fb.map((r) => ({ month: s(r.month), n: Number(r.n), cut: Number(r.cut), chem: Number(r.chem), other: Number(r.other) })),
      steps: st.map((r) => ({ gender: s(r.gender) as Gender, toVisit: Number(r.to_visit), rate: Number(r.rate), base: Number(r.base) })),
      curve: cu.map((r) => ({ gender: s(r.gender) as Gender, day: Number(r.day), pct: Number(r.pct) })),
      returnWindow: rw.map((r) => ({ gender: s(r.gender) as Gender, p50: Number(r.p50) })),
      cohort90: co.map((r) => ({ cohort: s(r.cohort), n: Number(r.n), rate: Number(r.rate) })),
    };
  });
}

/* ---------- Past campaigns ---------- */

export type Goal = "acquisition" | "retention" | "traffic" | "upsell" | "manual";

export interface Effect { n: number; rate: number; expected: number; lift: number; margin: number }

export interface CampaignRow {
  id: number;
  name: string;
  family: string;
  goal: Goal;
  firstUsed: string;
  lastUsed: string;
  uses: number;
  customers: number;
  discount: number;
  discountRate: number;
  avgBill: number;
  expectedBill: number | null;
  firstVisitUses: number;
  effectNew: (Effect & { discount: number }) | null;
  effectReturn: Effect | null;
}

export interface CampaignDetail {
  monthly: { month: string; uses: number; discount: number; revenue: number }[];
  /** plain facts, no comparison */
  money: { bills: number; revenue: number; discount: number; newCustomers: number; newReturned: number } | null;
  /** share of uses (campaign) vs share of all bills in the last 2 years (all) per level */
  who: { dim: string; level: string; campaign: number; all: number }[];
}

export interface Campaigns {
  meta: Meta;
  list: CampaignRow[];
  selected: CampaignRow | null;
  detail: CampaignDetail | null;
}

const effect = (r: Row, p: string): Effect | null =>
  r[`${p}_n`] === null || r[`${p}_n`] === undefined
    ? null
    : {
        n: Number(r[`${p}_n`]),
        rate: Number(r[`${p}_rate`]),
        expected: Number(r[`${p}_expected`]),
        lift: Number(r[`${p}_lift`]),
        margin: Number(r[`${p}_margin`]),
      };

export async function getCampaigns(selectedId: number | null): Promise<Campaigns> {
  return withMetrics(async (q) => {
    const meta = toMeta((await q(META_SQL))[0]);
    const rows = await q(`
      SELECT c.campaign_id::INTEGER AS id, c.name, c.family, c.goal,
             c.first_used::VARCHAR AS first_used, c.last_used::VARCHAR AS last_used,
             c.uses::INTEGER AS uses, c.customers::INTEGER AS customers, c.discount_thb, c.discount_rate,
             s.avg_bill, s.expected_bill, c.first_visit_uses::INTEGER AS first_visit_uses,
             en.n::INTEGER AS new_n, en.rate AS new_rate, en.expected AS new_expected, en.lift AS new_lift,
             en.margin AS new_margin, en.discount_thb AS new_discount,
             er.n::INTEGER AS ret_n, er.rate AS ret_rate, er.expected AS ret_expected, er.lift AS ret_lift, er.margin AS ret_margin
      FROM campaign_catalog c
      LEFT JOIN campaign_effect_new en USING (campaign_id)
      LEFT JOIN campaign_effect_return er USING (campaign_id)
      LEFT JOIN campaign_effect_spend s USING (campaign_id)
      ORDER BY c.uses DESC`);
    const list: CampaignRow[] = rows.map((r) => {
      const en = effect(r, "new");
      return {
        id: Number(r.id), name: s(r.name), family: s(r.family), goal: s(r.goal) as Goal,
        firstUsed: s(r.first_used), lastUsed: s(r.last_used), uses: Number(r.uses), customers: Number(r.customers),
        discount: Number(r.discount_thb), discountRate: Number(r.discount_rate),
        avgBill: Number(r.avg_bill), expectedBill: n(r.expected_bill), firstVisitUses: Number(r.first_visit_uses),
        effectNew: en ? { ...en, discount: Number(r.new_discount ?? 0) } : null,
        effectReturn: effect(r, "ret"),
      };
    });
    const selected = list.find((c) => c.id === selectedId) ?? list[0] ?? null;
    if (!selected) return { meta, list, selected: null, detail: null };
    const id = Math.trunc(selected.id); // integer from our own table, safe to inline
    const mo = await q(`
      SELECT m.month::VARCHAR AS month, m.uses::INTEGER AS uses, m.discount_thb, coalesce(r.revenue_thb, 0) AS revenue_thb
      FROM campaign_monthly m
      LEFT JOIN campaign_revenue_monthly r USING (campaign_id, month)
      WHERE m.campaign_id = ${id} ORDER BY m.month`);
    const money = await q(`
      SELECT bills::INTEGER AS bills, revenue_thb, discount_thb,
             new_customers::INTEGER AS new_customers, new_returned::INTEGER AS new_returned
      FROM campaign_revenue WHERE campaign_id = ${id}`);
    const who = await q(`
      WITH w AS (
        SELECT campaign_id, dim, level, n / sum(n) OVER (PARTITION BY campaign_id, dim) AS share
        FROM campaign_who WHERE campaign_id IN (0, ${id}) AND level <> 'unknown'
      )
      SELECT coalesce(c.dim, a.dim) AS dim, coalesce(c.level, a.level) AS level,
             coalesce(c.share, 0) AS campaign, coalesce(a.share, 0) AS all_share
      FROM (SELECT * FROM w WHERE campaign_id = ${id}) c
      FULL JOIN (SELECT * FROM w WHERE campaign_id = 0) a ON a.dim = c.dim AND a.level = c.level`);
    return {
      meta,
      list,
      selected,
      detail: {
        monthly: mo.map((r) => ({ month: s(r.month), uses: Number(r.uses), discount: Number(r.discount_thb), revenue: Number(r.revenue_thb) })),
        money: money[0]
          ? {
              bills: Number(money[0].bills), revenue: Number(money[0].revenue_thb), discount: Number(money[0].discount_thb),
              newCustomers: Number(money[0].new_customers), newReturned: Number(money[0].new_returned),
            }
          : null,
        who: who.map((r) => ({ dim: s(r.dim), level: s(r.level), campaign: Number(r.campaign), all: Number(r.all_share) })),
      },
    };
  });
}
