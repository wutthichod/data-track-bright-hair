import type { VisitStep } from "@/lib/metrics";

/** Grouped bars: share who make visit k from those who made visit k-1, men vs women. */
export function VisitStepsChart({ steps, maxStep = 6 }: { steps: VisitStep[]; maxStep?: number }) {
  const visits = Array.from(new Set(steps.map((s) => s.toVisit))).filter((v) => v <= maxStep).sort((a, b) => a - b);
  const W = 400;
  const H = 214;
  const base = 168;
  const maxH = 132;
  const gw = W / visits.length;
  const bw = Math.min(28, (gw - 12) / 2);
  const get = (g: "M" | "F", v: number) => steps.find((s) => s.gender === g && s.toVisit === v);

  return (
    <svg viewBox={`0 0 ${W} ${H}`} className="w-full" role="img" aria-label="อัตราที่ลูกค้ามาครั้งถัดไป แยกตามครั้งที่และเพศ">
      <rect x={2} y={0} width={gw - 4} height={H} rx={10} fill="var(--color-peach-50)" />
      {visits.map((v, i) => {
        const x0 = i * gw + (gw - (bw * 2 + 4)) / 2;
        return (
          <g key={v}>
            {(["M", "F"] as const).map((g, j) => {
              const s = get(g, v);
              if (!s) return null;
              const h = s.rate * maxH;
              const x = x0 + j * (bw + 4);
              return (
                <g key={g}>
                  <title>{`${g === "M" ? "ผู้ชาย" : "ผู้หญิง"} ครั้งที่ ${v}: ${Math.round(s.rate * 100)}% จาก ${s.base.toLocaleString()} คน`}</title>
                  <path
                    d={`M${x} ${base} V${base - h + 5} q0 -5 5 -5 h${bw - 10} q5 0 5 5 V${base} Z`}
                    fill={g === "M" ? "var(--color-ink)" : "var(--color-orange)"}
                  />
                  <text x={x + bw / 2} y={base - h - 7} textAnchor="middle" fontSize={12.5} fontWeight={600} fill="var(--color-ink)">
                    {Math.round(s.rate * 100)}
                  </text>
                </g>
              );
            })}
            <text
              x={i * gw + gw / 2}
              y={base + 24}
              textAnchor="middle"
              fontSize={12.5}
              fontWeight={i === 0 ? 600 : 400}
              fill={i === 0 ? "var(--color-ink)" : "var(--color-ink-muted)"}
            >
              ครั้งที่ {v}
            </text>
          </g>
        );
      })}
    </svg>
  );
}
