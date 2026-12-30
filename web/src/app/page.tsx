import { dataSource } from "@/lib/datasource";
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from "@/components/ui/card";
import { formatPct, formatSeconds } from "@/lib/utils";
import { AlertTriangle, ShieldCheck, Target, Timer } from "lucide-react";
import Link from "next/link";

export const dynamic = "force-dynamic";

export default async function OverviewPage() {
  const report = await dataSource.getLatestReport("assumed_breach");

  const kpis = [
    { label: "Attack steps executed", value: formatPct(report.attack_coverage_pct), icon: Target, tone: "text-blue-400" },
    { label: "Detection coverage", value: formatPct(report.detection_coverage_pct), icon: ShieldCheck, tone: "text-emerald-400" },
    { label: "Mean time to detect", value: formatSeconds(report.mean_mttd_seconds), icon: Timer, tone: "text-yellow-400" },
    { label: "Detection gaps", value: String(report.gap_findings.length), icon: AlertTriangle, tone: "text-red-400" },
  ];

  return (
    <div className="mx-auto max-w-6xl px-8 py-10 space-y-8">
      <div>
        <h1 className="text-2xl font-semibold tracking-tight">Executive Overview</h1>
        <p className="mt-1 text-sm text-muted">
          {report.scenario_name} · Run <code className="text-xs">{report.run_id}</code> · Generated{" "}
          {new Date(report.generated_at).toLocaleString()}
        </p>
      </div>

      <div className="rounded-lg border border-yellow-500/20 bg-yellow-500/5 px-4 py-3 text-xs text-yellow-200/80">
        ⚠️ {report.disclaimer}
      </div>

      <div className="grid grid-cols-2 gap-4 lg:grid-cols-4">
        {kpis.map((kpi) => {
          const Icon = kpi.icon;
          return (
            <Card key={kpi.label}>
              <CardContent className="pt-5">
                <div className="flex items-center justify-between">
                  <span className="text-xs text-muted">{kpi.label}</span>
                  <Icon size={16} className={kpi.tone} />
                </div>
                <div className="mt-2 text-3xl font-semibold tabular-nums">{kpi.value}</div>
              </CardContent>
            </Card>
          );
        })}
      </div>

      <Card>
        <CardHeader>
          <CardTitle>Executive Scorecard</CardTitle>
          <CardDescription>Stage-by-stage outcome of the most recent campaign run.</CardDescription>
        </CardHeader>
        <CardContent className="pt-0">
          <table className="w-full text-sm">
            <thead>
              <tr className="border-b border-border text-left text-[11px] uppercase tracking-wide text-muted">
                <th className="pb-2 font-medium">Assessment</th>
                <th className="pb-2 font-medium">Result</th>
                <th className="pb-2 font-medium">Detail</th>
              </tr>
            </thead>
            <tbody>
              {report.scorecard.map((row) => (
                <tr key={row.assessment} className="border-b border-border/60 last:border-0">
                  <td className="py-3 pr-4 font-medium">{row.assessment}</td>
                  <td className="py-3 pr-4 whitespace-nowrap font-medium text-accent">{row.result}</td>
                  <td className="py-3 text-muted">{row.detail}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </CardContent>
      </Card>

      <div className="grid grid-cols-1 gap-4 lg:grid-cols-2">
        <Card>
          <CardHeader>
            <CardTitle>Explore further</CardTitle>
          </CardHeader>
          <CardContent className="flex flex-col gap-2 pt-0 text-sm">
            <Link href="/graph" className="text-accent hover:underline">
              → View ranked attack paths from the assumed-breach foothold
            </Link>
            <Link href="/campaigns" className="text-accent hover:underline">
              → Inspect the campaign&apos;s step-by-step execution timeline
            </Link>
            <Link href="/detection" className="text-accent hover:underline">
              → See the full ATT&amp;CK detection-coverage heatmap
            </Link>
            <Link href="/reports" className="text-accent hover:underline">
              → Read the complete generated report
            </Link>
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle>Top detection gaps</CardTitle>
            <CardDescription>Techniques that executed but produced no actionable detection.</CardDescription>
          </CardHeader>
          <CardContent className="pt-0 space-y-2">
            {report.gap_findings.slice(0, 5).map((f) => (
              <div key={f.finding_id} className="rounded-lg border border-border bg-surface-raised px-3 py-2 text-xs">
                <div className="font-medium text-foreground">{f.title}</div>
                <div className="mt-0.5 text-muted">{f.recommendation}</div>
              </div>
            ))}
          </CardContent>
        </Card>
      </div>
    </div>
  );
}
