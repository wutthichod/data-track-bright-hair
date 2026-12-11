"use client";

import { useRouter } from "next/navigation";
import { useCallback, useEffect, useRef, useState } from "react";
import type { Backup, JobStatus, Validation } from "@/lib/importer";

type State = { status: JobStatus; inbox: Validation[]; backups: Backup[] };

const fmtStamp = (id: string) => `${id.slice(6, 8)}/${id.slice(4, 6)}/${Number(id.slice(0, 4)) + 543} ${id.slice(9, 11)}:${id.slice(11, 13)} น.`;

export function ImportPanel({ initial }: { initial: State }) {
  const router = useRouter();
  const [st, setSt] = useState<State>(initial);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [rejected, setRejected] = useState<Validation[]>([]);
  const [drag, setDrag] = useState(false);
  const input = useRef<HTMLInputElement>(null);
  const running = st.status.state === "running";
  const wasRunning = useRef(running);

  const refresh = useCallback(async () => {
    const r = await fetch("/api/import/status", { cache: "no-store" });
    if (r.ok) setSt(await r.json());
  }, []);

  useEffect(() => {
    if (!running) return;
    const t = setInterval(refresh, 1200);
    return () => clearInterval(t);
  }, [running, refresh]);

  useEffect(() => {
    // when a run finishes, reload the server data (sidebar date, file table)
    if (wasRunning.current && !running) router.refresh();
    wasRunning.current = running;
  }, [running, router]);

  async function upload(files: FileList | File[]) {
    setError(null);
    setBusy(true);
    const fd = new FormData();
    Array.from(files).forEach((f) => fd.append("files", f));
    const r = await fetch("/api/import/upload", { method: "POST", body: fd });
    const j = await r.json();
    setBusy(false);
    if (!r.ok) return setError(j.error);
    setRejected((j.results as Validation[]).filter((x) => !x.ok));
    setSt((s) => ({ ...s, inbox: j.inbox }));
  }

  async function remove(name: string) {
    const r = await fetch(`/api/import/upload?name=${encodeURIComponent(name)}`, { method: "DELETE" });
    const j = await r.json();
    if (r.ok) setSt((s) => ({ ...s, inbox: j.inbox }));
  }

  async function post(url: string, body?: object) {
    setError(null);
    const r = await fetch(url, { method: "POST", headers: { "content-type": "application/json" }, body: body ? JSON.stringify(body) : undefined });
    const j = await r.json();
    if (!r.ok) return setError(j.error);
    setSt((s) => ({ ...s, status: { ...s.status, state: "running", steps: [], log: [], error: null } }));
    setTimeout(refresh, 400);
  }

  const s = st.status;
  const steps = s.steps ?? [];

  return (
    <div className="grid gap-4 lg:grid-cols-[1fr_380px]">
      <section className="flex flex-col gap-4 rounded-2xl bg-surface p-6" aria-labelledby="upload-h">
        <h2 id="upload-h" className="text-[19px] font-semibold">อัปโหลดไฟล์</h2>
        <label
          onDragOver={(e) => { e.preventDefault(); setDrag(true); }}
          onDragLeave={() => setDrag(false)}
          onDrop={(e) => { e.preventDefault(); setDrag(false); if (!running) upload(e.dataTransfer.files); }}
          className={`flex cursor-pointer flex-col items-center gap-2 rounded-xl border-2 border-dashed px-6 py-9 text-center transition-colors ${
            drag ? "border-orange-strong bg-peach-50" : "border-peach-200 bg-page hover:bg-peach-50"
          } ${running ? "pointer-events-none opacity-50" : ""}`}
        >
          <span className="text-[15px] font-semibold">ลากไฟล์ .csv มาวาง หรือกดเพื่อเลือกไฟล์</span>
          <span className="text-[13px] text-ink-muted">เลือกได้หลายไฟล์ เช่น bills.csv, bill_items.csv, customers.csv, promotions.csv</span>
          <input ref={input} type="file" accept=".csv,text/csv" multiple className="sr-only" disabled={running}
            onChange={(e) => { if (e.target.files?.length) upload(e.target.files); e.target.value = ""; }} />
        </label>
        {busy && <p className="text-[13.5px] text-ink-muted" role="status">กำลังตรวจไฟล์…</p>}
        {rejected.map((v) => (
          <div key={v.name} className="rounded-lg bg-brown-700/10 px-4 py-3 text-[13.5px]" role="alert">
            <p className="font-semibold">{v.name} ใช้ไม่ได้</p>
            <ul className="list-disc pl-5">{v.errors.map((e) => <li key={e}>{e}</li>)}</ul>
          </div>
        ))}
        {st.inbox.length > 0 && (
          <ul className="flex flex-col gap-2">
            {st.inbox.map((f) => (
              <li key={f.name} className="flex items-center justify-between gap-3 rounded-lg bg-page px-4 py-3 text-[13.5px]">
                <span>
                  <span className="font-semibold">{f.name}</span>
                  <span className="text-ink-muted"> · {f.rows.toLocaleString("en-US")} แถว{f.dateMin && f.dateMax ? ` · ${f.dateMin} ถึง ${f.dateMax}` : ""}</span>
                  {!f.ok && <span className="block text-brown-700">{f.errors.join(" / ")}</span>}
                </span>
                <button type="button" onClick={() => remove(f.name)} disabled={running}
                  className="shrink-0 rounded-lg px-3 py-1.5 font-medium text-ink-muted hover:bg-peach-100 hover:text-ink focus-visible:outline-2 focus-visible:outline-orange-strong disabled:opacity-40">
                  เอาออก
                </button>
              </li>
            ))}
          </ul>
        )}
        <div className="flex flex-wrap items-center gap-3 border-t border-page pt-4">
          
          <button type="button" onClick={() => post("/api/import/run")}
            disabled={running || !st.inbox.length || st.inbox.some((f) => !f.ok)}
            className="rounded-xl bg-orange px-5 py-3 text-[15px] font-semibold text-ink transition-colors hover:bg-orange-strong focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-ink disabled:cursor-not-allowed disabled:bg-peach-100 disabled:text-ink-muted">
            {running ? "กำลังนำเข้า…" : `นำเข้าและคำนวณใหม่${st.inbox.length ? ` (${st.inbox.length} ไฟล์)` : ""}`}
          </button>
          <span className="text-[13px] text-ink-muted">ใช้เวลาประมาณ 1 นาที ระหว่างนี้ dashboard ยังแสดงข้อมูลเดิม</span>
        </div>
        {error && <p className="rounded-lg bg-brown-700/10 px-4 py-3 text-[13.5px]" role="alert">{error}</p>}
      </section>

      <section className="flex flex-col gap-4 rounded-2xl bg-surface p-6" aria-labelledby="status-h" aria-live="polite">
        <h2 id="status-h" className="text-[19px] font-semibold">สถานะ</h2>
        {s.state === "idle" && <p className="text-[13.5px] text-ink-muted">ยังไม่เคยนำเข้าข้อมูลจากหน้านี้</p>}
        {steps.length > 0 && (
          <ol className="flex flex-col gap-2">
            {steps.map((x) => (
              <li key={x.id} className="flex items-center gap-2.5 text-[13.5px]">
                <span aria-hidden="true" className={`grid size-5 shrink-0 place-items-center rounded-full text-[11px] font-bold ${
                  x.state === "done" ? "bg-orange text-ink" : x.state === "running" ? "animate-pulse bg-peach-200" : x.state === "failed" ? "bg-brown-700 text-white" : "bg-page"
                }`}>{x.state === "done" ? "✓" : x.state === "failed" ? "!" : ""}</span>
                <span className={x.state === "pending" ? "text-ink-muted" : ""}>{x.label}</span>
              </li>
            ))}
          </ol>
        )}
        {s.state === "done" && (
          <p className="rounded-lg bg-peach-50 px-4 py-3 text-[13.5px]">
            {s.mode === "restore" ? "ย้อนกลับเรียบร้อย" : "นำเข้าเรียบร้อย"} ข้อมูลถึง {s.as_of_before ?? "–"} → {s.as_of_after ?? "–"}
          </p>
        )}
        {s.state === "failed" && (
          <p className="rounded-lg bg-brown-700/10 px-4 py-3 text-[13.5px]" role="alert">
            {s.error ?? "ไม่สำเร็จ"} ข้อมูลที่ dashboard ใช้อยู่ยังเป็นชุดเดิม
          </p>
        )}
        {!!s.log?.length && (
          <details className="text-[12.5px]">
            <summary className="cursor-pointer text-ink-muted">ดู log</summary>
            <pre className="mt-2 max-h-56 overflow-auto rounded-lg bg-page p-3 whitespace-pre-wrap">{s.log.join("\n")}</pre>
          </details>
        )}
        {st.backups.length > 0 && (
          <div className="flex flex-col gap-2 border-t border-page pt-4">
            <h3 className="text-[15px] font-semibold">ย้อนกลับไปข้อมูลชุดก่อน</h3>
            <ul className="flex flex-col gap-1.5">
              {st.backups.map((b) => (
                <li key={b.id} className="flex items-center justify-between gap-2 text-[13px]">
                  <span>
                    {fmtStamp(b.id)}
                    <span className="text-ink-muted"> · {b.label}{b.asOf ? ` · ข้อมูลถึง ${b.asOf}` : ""}</span>
                  </span>
                  <button type="button" disabled={running}
                    onClick={() => { if (window.confirm(`ย้อนกลับไปใช้ข้อมูลชุด ${fmtStamp(b.id)}? ข้อมูลปัจจุบันจะถูกสำรองไว้ก่อน`)) post("/api/import/restore", { id: b.id }); }}
                    className="shrink-0 rounded-lg px-2.5 py-1 font-medium text-ink-muted hover:bg-peach-100 hover:text-ink focus-visible:outline-2 focus-visible:outline-orange-strong disabled:opacity-40">
                    ใช้ชุดนี้
                  </button>
                </li>
              ))}
            </ul>
          </div>
        )}
      </section>
    </div>
  );
}
