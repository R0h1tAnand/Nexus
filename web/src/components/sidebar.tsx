"use client";

import { cn } from "@/lib/utils";
import { nexusMode } from "@/lib/datasource";
import {
  LayoutDashboard,
  Network,
  Swords,
  ShieldAlert,
  FileText,
  Server,
  ExternalLink,
} from "lucide-react";
import Link from "next/link";
import { usePathname } from "next/navigation";

const NAV_ITEMS = [
  { href: "/", label: "Overview", icon: LayoutDashboard },
  { href: "/graph", label: "Attack Graph", icon: Network },
  { href: "/campaigns", label: "Campaigns", icon: Swords },
  { href: "/detection", label: "Detection Coverage", icon: ShieldAlert },
  { href: "/reports", label: "Reports", icon: FileText },
  { href: "/lab", label: "Lab", icon: Server },
];

export function Sidebar() {
  const pathname = usePathname();

  return (
    <aside className="flex h-screen w-60 shrink-0 flex-col border-r border-border bg-surface">
      <div className="flex items-center gap-2 px-5 py-5">
        <div className="flex h-8 w-8 items-center justify-center rounded-lg bg-accent/15 text-accent font-bold text-sm">
          N
        </div>
        <div>
          <div className="text-sm font-semibold leading-tight">NEXUS</div>
          <div className="text-[11px] text-muted leading-tight">Purple-Team Platform</div>
        </div>
      </div>

      <nav className="flex-1 px-3 space-y-0.5">
        {NAV_ITEMS.map((item) => {
          const active = pathname === item.href;
          const Icon = item.icon;
          return (
            <Link
              key={item.href}
              href={item.href}
              className={cn(
                "flex items-center gap-2.5 rounded-lg px-3 py-2 text-sm transition-colors",
                active
                  ? "bg-accent/10 text-accent font-medium"
                  : "text-muted hover:bg-surface-raised hover:text-foreground"
              )}
            >
              <Icon size={16} strokeWidth={2} />
              {item.label}
            </Link>
          );
        })}
      </nav>

      <div className="border-t border-border p-4 space-y-3">
        <div className="flex items-center justify-between text-[11px]">
          <span className="text-muted">Mode</span>
          <span
            className={cn(
              "rounded-full border px-2 py-0.5 font-mono uppercase",
              nexusMode === "demo"
                ? "border-yellow-500/30 bg-yellow-500/10 text-yellow-400"
                : "border-emerald-500/30 bg-emerald-500/10 text-emerald-400"
            )}
          >
            {nexusMode}
          </span>
        </div>
        <a
          href="https://github.com"
          target="_blank"
          rel="noreferrer"
          className="flex items-center gap-2 text-[12px] text-muted hover:text-foreground transition-colors"
        >
          <ExternalLink size={14} /> View source
        </a>
      </div>
    </aside>
  );
}
