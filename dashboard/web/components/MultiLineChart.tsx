"use client";

import { useId, useRef, useState, type KeyboardEvent, type PointerEvent } from "react";

export type Series = { name: string; color: string; values: (number | null)[]; dashed?: boolean };
type Kind = "pct" | "count";

const M = { top: 12, right: 14, bottom: 26, left: 44 };

const fmt = (v: number, kind: Kind, digits = 0) => {
  if (kind === "pct") {
    const r = Math.round(v * 100);
    return `${r < 0 ? "−" : ""}${Math.abs(r)}%`;
  }
  return v.toLocaleString("en-US", { minimumFractionDigits: digits, maximumFractionDigits: digits });
};

/** Several lines on one shared axis, with a hover/keyboard tooltip listing every series. */
export function MultiLineChart({
  labels,
  tips,
  series,
  kind,
  yMax,
  width = 560,
  height = 230,
  ariaLabel,
  markers = [],
  digits = 0,
  zeroLine = false,
}: {
  /** decimals in tooltip values (count only) */
  digits?: number;
  /** draw a darker line at 0 (for % change charts) */
  zeroLine?: boolean;
  /** x-axis labels; "" = no label at that point */
  labels: string[];
  /** tooltip heading per point */
  tips: string[];
  series: Series[];
  kind: Kind;
  yMax?: number;
  width?: number;
  height?: number;
  ariaLabel: string;
  /** vertical reference marks, e.g. follow-up windows */
  markers?: { at: number; label: string; color: string }[];
}) {
  const [active, setActive] = useState<number | null>(null);
  const ref = useRef<SVGSVGElement>(null);
  const tipId = useId();
  const n = labels.length;
  const W = width;
  const H = height;
  const iw = W - M.left - M.right;
  const ih = H - M.top - M.bottom;
  const all = series.flatMap((s) => s.values.filter((v): v is number => v !== null));
  const top = yMax ?? Math.max(...all, 0);
  const bottom = Math.min(...all, 0);
  const span = top - bottom || 1;
  const raw = span / 4;
  const mag = Math.pow(10, Math.floor(Math.log10(raw)));
  const f = raw / mag;
  const step = (f <= 1 ? 1 : f <= 2 ? 2 : f <= 2.5 ? 2.5 : f <= 5 ? 5 : 10) * mag;
  const max = Math.ceil(top / step) * step || step;
  const min = Math.floor(bottom / step) * step;
  const ticks = Array.from({ length: Math.round((max - min) / step) + 1 }, (_, i) => min + i * step);
  const x = (i: number) => M.left + (i / Math.max(1, n - 1)) * iw;
  const y = (v: number) => M.top + ih - ((v - min) / (max - min || 1)) * ih;
  const path = (vals: (number | null)[]) =>
    vals.reduce((d, v, i) => (v === null ? d : d + `${d === "" || vals[i - 1] == null ? "M" : "L"}${x(i).toFixed(1)} ${y(v).toFixed(1)} `), "");

  const pick = (e: PointerEvent<SVGSVGElement>) => {
    const r = ref.current?.getBoundingClientRect();
    if (!r) return;
    const sx = ((e.clientX - r.left) / r.width) * W;
    setActive(Math.max(0, Math.min(n - 1, Math.round(((sx - M.left) / iw) * (n - 1)))));
  };
  const onKey = (e: KeyboardEvent<SVGSVGElement>) => {
    if (e.key === "ArrowRight") setActive((a) => Math.min(n - 1, (a ?? -1) + 1));
    else if (e.key === "ArrowLeft") setActive((a) => Math.max(0, (a ?? n) - 1));
    else if (e.key === "Escape") setActive(null);
    else return;
    e.preventDefault();
  };

  return (
    <div className="flex flex-col gap-2">
      <div className="relative">
        <svg
          ref={ref}
          viewBox={`0 0 ${W} ${H}`}
          className="w-full cursor-crosshair touch-none overflow-visible rounded-md outline-none focus-visible:ring-2 focus-visible:ring-orange-strong"
          role="img"
          aria-label={ariaLabel}
          aria-describedby={active !== null ? tipId : undefined}
          tabIndex={0}
          onPointerMove={pick}
          onPointerDown={pick}
          onPointerLeave={() => setActive(null)}
          onKeyDown={onKey}
          onBlur={() => setActive(null)}
        >
          {ticks.map((t) => (
            <g key={t}>
              <line x1={M.left} x2={W - M.right} y1={y(t)} y2={y(t)} stroke="var(--color-peach-100)" strokeWidth={1} />
              <text x={M.left - 6} y={y(t) + 3.5} textAnchor="end" fontSize={11} fill="var(--color-ink-muted)">
                {fmt(t, kind)}
              </text>
            </g>
          ))}
          {zeroLine && min < 0 && (
            <line x1={M.left} x2={W - M.right} y1={y(0)} y2={y(0)} stroke="var(--color-ink-muted)" strokeWidth={1} />
          )}
          {markers.map((m) => (
            <g key={m.label}>
              <line x1={x(m.at)} x2={x(m.at)} y1={M.top} y2={M.top + ih} stroke={m.color} strokeWidth={1.5} strokeDasharray="3 3" />
              <text x={x(m.at) + 4} y={M.top + 10} fontSize={10.5} fill={m.color} fontWeight={600}>
                {m.label}
              </text>
            </g>
          ))}
          {labels.map((l, i) =>
            l ? (
              <text key={i} x={x(i)} y={H - 7} textAnchor="middle" fontSize={11} fill="var(--color-ink-muted)">
                {l}
              </text>
            ) : null,
          )}
          {series.map((s) => (
            <path
              key={s.name}
              d={path(s.values)}
              fill="none"
              stroke={s.color}
              strokeWidth={2.5}
              strokeDasharray={s.dashed ? "5 4" : undefined}
              strokeLinejoin="round"
              strokeLinecap="round"
            />
          ))}
          {active !== null && (
            <>
              <line x1={x(active)} x2={x(active)} y1={M.top} y2={M.top + ih} stroke="var(--color-orange-strong)" strokeWidth={1} />
              {series.map((s) => {
                const v = s.values[active];
                return v === null ? null : <circle key={s.name} cx={x(active)} cy={y(v)} r={4} fill={s.color} stroke="white" strokeWidth={1.5} />;
              })}
            </>
          )}
        </svg>
        {active !== null && (
          <div
            id={tipId}
            role="status"
            className="pointer-events-none absolute top-0 z-10 rounded-lg bg-ink px-2.5 py-1.5 text-xs whitespace-nowrap text-white shadow-lg"
            style={active > (n - 1) / 2 ? { right: `${100 - (x(active) / W) * 100 + 2}%` } : { left: `${(x(active) / W) * 100 + 2}%` }}
          >
            <p className="font-semibold">{tips[active]}</p>
            {series.map((s) => {
              const v = s.values[active];
              return v === null ? null : (
                <p key={s.name}>
                  {s.name} {fmt(v, kind, digits)}
                </p>
              );
            })}
          </div>
        )}
      </div>
      <div className="flex flex-wrap gap-x-4 gap-y-1 text-xs text-ink-muted">
        {series.map((s) => (
          <span key={s.name} className="flex items-center gap-1.5">
            <svg width="18" height="4" aria-hidden="true">
              <line x1="0" y1="2" x2="18" y2="2" stroke={s.color} strokeWidth="3" strokeDasharray={s.dashed ? "5 3" : undefined} />
            </svg>
            {s.name}
          </span>
        ))}
      </div>
    </div>
  );
}
