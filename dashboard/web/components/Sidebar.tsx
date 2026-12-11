"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { Icon, Stripe, type IconName } from "./icons";

const NAV: { group: string; items: { href: string; label: string; icon: IconName }[] }[] = [
  {
    group: "insight",
    items: [
      { href: "/", label: "ภาพรวมร้าน", icon: "insight" },
      { href: "/campaigns", label: "ผลของแคมเปญ", icon: "campaigns" },
    ],
  },
  {
    group: "system",
    items: [{ href: "/import", label: "นำเข้าข้อมูล", icon: "upload" }],
  },
];

function Logo() {
  return (
    <Link href="/" className="flex flex-col items-center gap-1.5 rounded-lg focus-visible:outline-2 focus-visible:outline-orange-strong" aria-label="Bright Hair Studio หน้าแรก">
      <span className="flex items-center gap-[3px] text-[30px] leading-none font-medium tracking-[0.06em] text-logo-ink">
        BR
        <Stripe className="h-[21px] w-[5.5px]" />
        GHT
      </span>
      <span className="h-[3.5px] w-[150px] rounded-full bg-logo-orange" />
      <span className="text-[10px] font-medium tracking-[0.32em] text-logo-ink">HAIR STUDIO</span>
    </Link>
  );
}

export function Sidebar({ asOf, builtAt }: { asOf?: string; builtAt?: string }) {
  const pathname = usePathname();
  return (
    <aside className="flex flex-col gap-6 bg-surface px-5 py-6 lg:sticky lg:top-0 lg:h-screen lg:gap-9 lg:py-8">
      <Logo />
      <nav aria-label="เมนูหลัก" className="flex gap-1 overflow-x-auto lg:flex-col lg:gap-9 lg:overflow-visible">
        {NAV.map((g) => (
          <ul key={g.group} className="flex gap-1 lg:flex-col">
            {g.items.map((it) => {
              const active = it.href === "/" ? pathname === "/" : pathname.startsWith(it.href);
              return (
                <li key={it.href}>
                  <Link
                    href={it.href}
                    aria-current={active ? "page" : undefined}
                    className={`relative flex items-center gap-3 rounded-[10px] py-[11px] pr-3 pl-[18px] text-[15px] whitespace-nowrap transition-colors duration-150 focus-visible:outline-2 focus-visible:outline-orange-strong ${
                      active ? "bg-peach-50 font-semibold text-ink" : "font-medium text-ink-muted hover:bg-page hover:text-ink"
                    }`}
                  >
                    {active && <Stripe className="absolute top-3 left-1.5 h-5 w-[5px]" />}
                    <Icon name={it.icon} />
                    {it.label}
                  </Link>
                </li>
              );
            })}
          </ul>
        ))}
      </nav>
      {asOf && (
        <div className="mt-auto hidden pl-[18px] lg:block">
          <p className="text-[12.5px] text-ink-muted">ข้อมูลถึงวันที่</p>
          <p className="text-[13.5px] font-semibold">{asOf}</p>
          {builtAt && <p className="mt-1 text-[12px] text-ink-muted">คำนวณเมื่อ {builtAt}</p>}
        </div>
      )}
    </aside>
  );
}
