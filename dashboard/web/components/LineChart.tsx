"use client";

import { useId, useRef, useState, type KeyboardEvent, type PointerEvent } from "react";

export type LinePoint = {
  /** short label under the x axis, e.g. "ต.ค." or "18" */
  x: string;
  /** full label for the tooltip, e.g. "ต.ค. 2569" */
  tip: string;
  v: number;
  /** optional reference value (e.g. normal) drawn as a dashed line */
  ref?: number | null;
  /** extra line in the tooltip, e.g. the event on that day */
  note?: string | null;
  /** extra value line in the tooltip, e.g. "48 บิล จากปกติ 40" */
  detail?: string;
};

type Kind = "baht" | "count" | "pct";

const M = { top: 12, right: 12, bottom: 24, left: 44 };

function niceStep(range: number, ticks: number) {
  const raw = range / Math.max(1, ticks - 1);
  const mag = 10 ** Math.floor(Math.log10(raw));
  const f = raw / mag;
  return (f <= 1 ? 1 : f <= 2 ? 2 : f <= 2.5 ? 2.5 : f <= 5 ? 5 : 10) * mag;
}

function pctFmt(v: number) {
  const r = Math.round(v * 100);
  return `${r > 0 ? "+" : r < 0 ? "−" : ""}${Math.abs(r)}%`;
}

function axisFmt(v: number, kind: Kind) {
  if (kind === "pct") return pctFmt(v);
  if (kind === "baht") {
    if (Math.abs(v) >= 1e6) return `${(v / 1e6).toFixed(v % 1e6 === 0 ? 0 : 1)}M`;
    if (Math.abs(v) >= 1e3) return `${Math.round(v / 1e3)}k`;
  }
  return Math.round(v).toLocaleString("en-US");
}

function fullFmt(v: number, kind: Kind) {
  if (kind === "pct") return pctFmt(v);
  const n = Math.round(v).toLocaleString("en-US");
  return kind === "baht" ? `฿${n}` : n;
}

export function LineChart({
  points,
  kind,
  unit = "",
  height = 150,
  valueLabel,
  refLabel,
  refTip,
  ariaLabel,
  dots = true,
  width = 320,
}: {
  dots?: boolean;
  /** viewBox width; set close to the rendered width so text stays ~1:1 */
  width?: number;
  points: LinePoint[];
  kind: Kind;
  unit?: string;
  height?: number;
  valueLabel: string;
  refLabel?: string;
  /** shorter name for the reference line inside the tooltip */
  refTip?: string;
  ariaLabel: string;
}) {
  const [active, setActive] = useState<number | null>(null);
  const svgRef = useRef<SVGSVGElement>(null);
  const tipId = useId();
  if (points.length < 2) return null;

  const W = width;
  const H = height;
  const iw = W - M.left - M.right;
  const ih = H - M.top - M.bottom;
  const vals = points.flatMap((p) => [p.v, ...(p.ref != null ? [p.ref] : [])]);
  const lo = Math.min(...vals);
  const hi = Math.max(...vals);
  const step = niceStep(hi - lo || Math.abs(hi) || 1, 4);
  const yMin = Math.floor(lo / step) * step;
  const yMax = Math.ceil(hi / step) * step;
  const ticks: number[] = [];
  for (let t = yMin; t <= yMax + step / 2; t += step) ticks.push(t);

  const x = (i: number) => M.left + (i / (points.length - 1)) * iw;
  const y = (v: number) => M.top + ih - ((v - yMin) / (yMax - yMin || 1)) * ih;
  const path = (get: (p: LinePoint) => number | null | undefined) =>
    points.reduce((d, p, i) => {
      const v = get(p);
      if (v == null) return d;
      const prev = i > 0 ? get(points[i - 1]) : null;
      return d + `${d === "" || prev == null ? "M" : "L"}${x(i).toFixed(1)} ${y(v).toFixed(1)} `;
    }, "");
  const hasRef = points.some((p) => p.ref != null);
  const labelEvery = Math.ceil(points.length / 6);
  const sparse = points.some((p) => p.x === "");
  const showLabel = (i: number) =>
    sparse ? points[i].x !== "" : i === last || (i % labelEvery === 0 && last - i >= labelEvery);
  const last = points.length - 1;

  const pick = (e: PointerEvent<SVGSVGElement>) => {
    const r = svgRef.current?.getBoundingClientRect();
    if (!r) return;
    const sx = ((e.clientX - r.left) / r.width) * W;
    const i = Math.round(((sx - M.left) / iw) * (points.length - 1));
    setActive(Math.max(0, Math.min(last, i)));
  };
  const onKey = (e: KeyboardEvent<SVGSVGElement>) => {
    if (e.key === "ArrowRight") setActive((a) => Math.min(last, (a ?? -1) + 1));
    else if (e.key === "ArrowLeft") setActive((a) => Math.max(0, (a ?? last + 1) - 1));
    else if (e.key === "Escape") setActive(null);
    else return;
    e.preventDefault();
  };

  const a = active === null ? null : points[active];

  return (
    <div className="flex flex-col gap-1.5">
      <div className="relative">
        <svg
          ref={svgRef}
          viewBox={`0 0 ${W} ${H}`}
          className="w-full cursor-crosshair touch-none overflow-visible rounded-md outline-none focus-visible:ring-2 focus-visible:ring-orange-strong"
          role="img"
          aria-label={ariaLabel}
          aria-describedby={a ? tipId : undefined}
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
              <text x={M.left - 6} y={y(t) + 3.5} textAnchor="end" fontSize={10.5} fill="var(--color-ink-muted)">
                {axisFmt(t, kind)}
              </text>
            </g>
          ))}
          {points.map((p, i) =>
            showLabel(i) ? (
              <text
                key={i}
                x={x(i)}
                y={H - 6}
                textAnchor={sparse ? "start" : i === 0 ? "start" : i === last ? "end" : "middle"}
                fontSize={10.5}
                fontWeight={i === last ? 600 : 400}
                fill={i === last ? "var(--color-ink)" : "var(--color-ink-muted)"}
              >
                {p.x}
              </text>
            ) : null,
          )}
          {kind === "pct" && yMin < 0 && yMax > 0 && (
            <line x1={M.left} x2={W - M.right} y1={y(0)} y2={y(0)} stroke="var(--color-ink-muted)" strokeWidth={1} />
          )}
          {hasRef && (
            <path d={path((p) => p.ref)} fill="none" stroke="var(--color-apricot)" strokeWidth={2} strokeDasharray="4 4" />
          )}
          <path d={path((p) => p.v)} fill="none" stroke="var(--color-ink)" strokeWidth={2} strokeLinejoin="round" strokeLinecap="round" />
          {points.map((p, i) => (!dots && i !== last && i !== active ? null :
            <circle
              key={i}
              cx={x(i)}
              cy={y(p.v)}
              r={i === last || i === active ? 4 : 2.5}
              fill={i === last ? "var(--color-orange)" : "var(--color-ink)"}
              stroke="var(--color-surface)"
              strokeWidth={i === last || i === active ? 1.5 : 0}
            />
          ))}
          {a && active !== null && (
            <line x1={x(active)} x2={x(active)} y1={M.top} y2={M.top + ih} stroke="var(--color-orange-strong)" strokeWidth={1} />
          )}
        </svg>
        {a && active !== null && (
          <div
            id={tipId}
            role="status"
            className="pointer-events-none absolute top-0 z-10 rounded-lg bg-ink px-2.5 py-1.5 text-xs whitespace-nowrap text-white shadow-lg"
            style={
              active > (points.length - 1) / 2
                ? { right: `${100 - (x(active) / W) * 100 + 2}%` }
                : { left: `${(x(active) / W) * 100 + 2}%` }
            }
          >
            <p className="font-semibold">{a.tip}</p>
            <p>
              {valueLabel} {fullFmt(a.v, kind)} {unit}
            </p>
            {a.detail && <p>{a.detail}</p>}
            {a.note && <p className="text-peach-100">{a.note}</p>}
            {a.ref != null && refLabel && (
              <p className="text-peach-100">
                {refTip ?? refLabel} {fullFmt(a.ref, kind)} {unit}
              </p>
            )}
          </div>
        )}
      </div>
      <div className="flex flex-wrap items-center gap-x-4 gap-y-1 text-xs text-ink-muted">
        <span className="flex items-center gap-1.5">
          <span className="h-0.5 w-4 rounded bg-ink" />
          {valueLabel}
        </span>
        {hasRef && refLabel && (
          <span className="flex items-center gap-1.5">
            <svg width="16" height="2" aria-hidden="true">
              <line x1="0" y1="1" x2="16" y2="1" stroke="var(--color-apricot)" strokeWidth="2" strokeDasharray="4 3" />
            </svg>
            {refLabel}
          </span>
        )}
      </div>
    </div>
  );
}
