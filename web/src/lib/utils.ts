import { type ClassValue, clsx } from "clsx";
import { twMerge } from "tailwind-merge";

export function cn(...inputs: ClassValue[]) {
  return twMerge(clsx(inputs));
}

const VERDICT_COLORS: Record<string, string> = {
  missed: "text-red-400 bg-red-500/10 border-red-500/30",
  logged_only: "text-orange-400 bg-orange-500/10 border-orange-500/30",
  forwarded: "text-yellow-400 bg-yellow-500/10 border-yellow-500/30",
  detected: "text-emerald-400 bg-emerald-500/10 border-emerald-500/30",
  alerted: "text-emerald-300 bg-emerald-500/20 border-emerald-500/40",
};

export function verdictClasses(verdict: string): string {
  return VERDICT_COLORS[verdict] ?? "text-slate-400 bg-slate-500/10 border-slate-500/30";
}

const STATUS_COLORS: Record<string, string> = {
  success: "text-emerald-400 bg-emerald-500/10 border-emerald-500/30",
  failed: "text-red-400 bg-red-500/10 border-red-500/30",
  skipped: "text-yellow-400 bg-yellow-500/10 border-yellow-500/30",
  running: "text-blue-400 bg-blue-500/10 border-blue-500/30",
  pending: "text-slate-400 bg-slate-500/10 border-slate-500/30",
};

export function statusClasses(status: string): string {
  return STATUS_COLORS[status] ?? "text-slate-400 bg-slate-500/10 border-slate-500/30";
}

const SEVERITY_COLORS: Record<string, string> = {
  critical: "text-red-400 bg-red-500/10 border-red-500/30",
  high: "text-orange-400 bg-orange-500/10 border-orange-500/30",
  medium: "text-yellow-400 bg-yellow-500/10 border-yellow-500/30",
  low: "text-blue-400 bg-blue-500/10 border-blue-500/30",
  info: "text-emerald-400 bg-emerald-500/10 border-emerald-500/30",
};

export function severityClasses(severity: string): string {
  return SEVERITY_COLORS[severity] ?? "text-slate-400 bg-slate-500/10 border-slate-500/30";
}

export function formatPct(value: number | null | undefined): string {
  if (value === null || value === undefined) return "—";
  return `${value.toFixed(1)}%`;
}

export function formatSeconds(value: number | null | undefined): string {
  if (value === null || value === undefined) return "—";
  return `${value.toFixed(1)}s`;
}
