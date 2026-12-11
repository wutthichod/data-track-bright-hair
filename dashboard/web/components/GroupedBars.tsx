/** Vertical grouped bars (server-rendered). Values in 0..1 shown as %, others as numbers. */
export function GroupedBars({
  categories,
  series,
  kind = "pct",
  width = 600,
  height = 220,
  ariaLabel,
}: {
  categories: string[];
  series: { name: string; color: string; values: (number | null)[] }[];
  kind?: "pct" | "count";
  width?: number;
  height?: number;
  ariaLabel: string;
}) {
  const M = { top: 22, right: 8, bottom: 26, left: 8 };
  const iw = width - M.left - M.right;
  const ih = height - M.top - M.bottom;
  const all = series.flatMap((s) => s.values.filter((v): v is number => v !== null));
  const max = Math.max(...all, 0.0001) * 1.08;
  const gw = iw / categories.length;
  const bw = Math.min(26, (gw - 8) / series.length);
  const fmt = (v: number) => (kind === "pct" ? `${Math.round(v * 100)}` : Math.round(v).toLocaleString("en-US"));

  return (
    <div className="flex flex-col gap-2">
      <svg viewBox={`0 0 ${width} ${height}`} className="w-full" role="img" aria-label={ariaLabel}>
        {categories.map((c, i) => {
          const x0 = M.left + i * gw + (gw - bw * series.length) / 2;
          return (
            <g key={c}>
              {series.map((s, j) => {
                const v = s.values[i];
                if (v === null || v === undefined) return null;
                const h = (v / max) * ih;
                const x = x0 + j * bw;
                return (
                  <g key={s.name}>
                    <title>{`${s.name} ${c}: ${kind === "pct" ? `${(v * 100).toFixed(1)}%` : fmt(v)}`}</title>
                    <rect x={x + 1} y={M.top + ih - h} width={bw - 2} height={h} rx={3} fill={s.color} />
                    <text x={x + bw / 2} y={M.top + ih - h - 5} textAnchor="middle" fontSize={10.5} fill="var(--color-ink)">
                      {fmt(v)}
                    </text>
                  </g>
                );
              })}
              <text x={M.left + i * gw + gw / 2} y={height - 7} textAnchor="middle" fontSize={11.5} fill="var(--color-ink-muted)">
                {c}
              </text>
            </g>
          );
        })}
      </svg>
      <div className="flex flex-wrap gap-x-4 gap-y-1 text-xs text-ink-muted">
        {series.map((s) => (
          <span key={s.name} className="flex items-center gap-1.5">
            <span className="size-3 rounded-[3px]" style={{ background: s.color }} />
            {s.name}
          </span>
        ))}
        {kind === "pct" && <span>ตัวเลขบนแท่ง = %</span>}
      </div>
    </div>
  );
}
