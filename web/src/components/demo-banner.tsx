"use client";

import { nexusMode } from "@/lib/datasource";
import { Info } from "lucide-react";

export function DemoBanner() {
  if (nexusMode !== "demo") return null;

  return (
    <div className="flex items-center gap-2 border-b border-yellow-500/20 bg-yellow-500/5 px-6 py-2 text-xs text-yellow-300/90">
      <Info size={14} className="shrink-0" />
      <span>
        <strong className="font-semibold">Demo mode</strong> — this dashboard is reading a static, recorded sample
        run from bundled fixtures. No live lab, C2, or SIEM is connected. Clone the repo and run{" "}
        <code className="rounded bg-black/30 px-1 py-0.5">docker compose up</code> for the live-mode dashboard.
      </span>
    </div>
  );
}
