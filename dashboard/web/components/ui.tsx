import type { ReactNode } from "react";

export function Card({ children, className = "" }: { children: ReactNode; className?: string }) {
  return <div className={`flex min-w-0 flex-col gap-1.5 rounded-2xl bg-surface p-5 ${className}`}>{children}</div>;
}

export function SectionHeading({ title, sub }: { title: string; sub?: string }) {
  return (
    <div className="flex flex-wrap items-baseline gap-x-3 gap-y-1">
      <h2 className="text-xl font-semibold">{title}</h2>
      {sub && <p className="text-sm text-ink-muted">{sub}</p>}
    </div>
  );
}

/** "+6%" chip: rises on apricot, falls on light peach. The sign carries the meaning, not only the colour. */
export function Delta({ value, context }: { value: string; context?: string }) {
  const up = value.startsWith("+");
  return (
    <div className="flex flex-wrap items-center gap-2">
      <span className={`rounded-md px-2 py-0.5 text-[13px] font-semibold ${up ? "bg-apricot" : "bg-peach-100"}`}>{value}</span>
      {context && <span className="text-[13px] text-ink-muted">{context}</span>}
    </div>
  );
}

export function BigValue({ value, unit, size = "text-4xl" }: { value: string; unit?: string; size?: string }) {
  return (
    <div className="flex items-baseline gap-1.5">
      <span className={`${size} font-bold tracking-tight tabular-nums`}>{value}</span>
      {unit && <span className="text-base font-medium text-ink-muted">{unit}</span>}
    </div>
  );
}

export function PageHeader({ title, sub }: { title: string; sub?: string }) {
  return (
    <header className="flex flex-col gap-2">
      <h1 className="text-[34px] leading-tight font-bold tracking-tight">{title}</h1>
      <span className="h-1 w-14 rounded-full bg-orange-strong" aria-hidden="true" />
      {sub && <p className="max-w-3xl text-[15px] leading-relaxed text-ink-muted">{sub}</p>}
    </header>
  );
}

export function SetupMessage({ file }: { file: string }) {
  return (
    <main className="mx-auto flex max-w-2xl flex-col gap-4 px-6 py-16">
      <h1 className="text-2xl font-bold">ยังไม่มีข้อมูลสำหรับ dashboard</h1>
      <p className="text-ink-muted">
        ไม่พบไฟล์ <code className="rounded bg-peach-50 px-1.5 py-0.5">{file}</code>
      </p>
      <p>ไปที่หน้า &quot;นำเข้าข้อมูล&quot; หรือรันคำสั่งนี้จาก root ของ repo แล้วรีเฟรช</p>
      <pre className="rounded-xl bg-surface p-4 text-sm">python dashboard/pipeline/build_metrics.py</pre>
    </main>
  );
}
