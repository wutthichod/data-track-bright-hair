import type { Metadata } from "next";
import "@fontsource/anuphan/400.css";
import "@fontsource/anuphan/500.css";
import "@fontsource/anuphan/600.css";
import "@fontsource/anuphan/700.css";
import "./globals.css";
import { Sidebar } from "@/components/Sidebar";
import { getMeta } from "@/lib/metrics";
import { thDate } from "@/lib/format";

export const metadata: Metadata = {
  title: "Bright Hair Studio | ภาพรวมร้าน",
  description: "ภาพรวมร้านและผลของแคมเปญ Bright Hair Studio",
};

export const dynamic = "force-dynamic";

export default async function RootLayout({ children }: { children: React.ReactNode }) {
  let asOf: string | undefined;
  let builtAt: string | undefined;
  try {
    const meta = await getMeta();
    asOf = thDate(meta.asOf, true);
    builtAt = `${thDate(meta.builtAt.slice(0, 10))} ${meta.builtAt.slice(11, 16)} น.`;
  } catch {
    // page.tsx shows the setup message
  }
  return (
    <html lang="th">
      <body className="min-h-screen bg-page lg:grid lg:grid-cols-[248px_1fr]">
        <Sidebar asOf={asOf} builtAt={builtAt} />
        <div className="min-w-0">{children}</div>
      </body>
    </html>
  );
}
