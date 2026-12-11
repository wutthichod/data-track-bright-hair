"use client";

import { useRouter } from "next/navigation";
import { useTransition } from "react";

export type CampaignOption = { id: number; name: string; goal: string; uses: number };

export function CampaignSelect({ options, value, goalLabels }: { options: CampaignOption[]; value: number; goalLabels: Record<string, string> }) {
  const router = useRouter();
  const [pending, start] = useTransition();
  const goals = Array.from(new Set(options.map((o) => o.goal)));
  return (
    <label className="flex flex-col gap-1.5">
      <span className="text-[13.5px] font-medium text-ink-muted">เลือกแคมเปญ</span>
      <span className="flex items-center gap-3">
        <select
          value={value}
          onChange={(e) => start(() => router.push(`/campaigns?c=${e.target.value}`, { scroll: false }))}
          className="w-full max-w-xl rounded-xl bg-surface px-4 py-3 text-[15px] font-semibold text-ink outline-none focus-visible:ring-2 focus-visible:ring-orange-strong"
        >
          {goals.map((g) => (
            <optgroup key={g} label={goalLabels[g] ?? g}>
              {options
                .filter((o) => o.goal === g)
                .map((o) => (
                  <option key={o.id} value={o.id}>
                    {o.name} ({o.uses.toLocaleString("en-US")} ครั้ง)
                  </option>
                ))}
            </optgroup>
          ))}
        </select>
        {pending && <span className="text-[13px] text-ink-muted" role="status">กำลังโหลด…</span>}
      </span>
    </label>
  );
}
