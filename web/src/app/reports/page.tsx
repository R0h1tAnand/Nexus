import { dataSource } from "@/lib/datasource";
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from "@/components/ui/card";
import { cn, severityClasses } from "@/lib/utils";
import { Download } from "lucide-react";

export const dynamic = "force-dynamic";

export default async function ReportsPage() {
  const report = await dataSource.getLatestReport("assumed_breach");

  return (
    <div className="mx-auto max-w-6xl px-8 py-10 space-y-6">
      <div className="flex items-start justify-between">
        <div>
          <h1 className="text-2xl font-semibold tracking-tight">Reports</h1>
          <p className="mt-1 text-sm text-muted">
            Report <code className="text-xs">{report.report_id}</code> · {report.scenario_name}
          </p>
        </div>
        <div className="flex gap-2">
          <a
            href={`data:application/json,${encodeURIComponent(JSON.stringify(report, null, 2))}`}
            download={`${report.report_id}.json`}
            className="flex items-center gap-1.5 rounded-lg border border-border bg-surface-raised px-3 py-1.5 text-xs text-muted hover:text-foreground"
          >
            <Download size={13} /> JSON
          </a>
        </div>
      </div>

      <Card>
        <CardHeader>
          <CardTitle>Findings</CardTitle>
          <CardDescription>{report.findings.length} total · {report.gap_findings.length} are detection gaps.</CardDescription>
        </CardHeader>
        <CardContent className="space-y-2 pt-0">
          {report.findings.map((f) => (
            <div key={f.finding_id} className="rounded-lg border border-border bg-surface-raised p-3 text-xs">
              <div className="flex items-center gap-2">
                <span className={cn("rounded-full border px-2 py-0.5 text-[10px] font-semibold uppercase", severityClasses(f.severity))}>
                  {f.severity}
                </span>
                <span className="font-medium text-foreground">{f.title}</span>
              </div>
              <p className="mt-1.5 text-muted">{f.description}</p>
              {f.evidence.length > 0 && (
                <ul className="mt-1.5 list-inside list-disc space-y-0.5 text-[11px] text-muted/80">
                  {f.evidence.map((e, i) => (
                    <li key={i}>{e}</li>
                  ))}
                </ul>
              )}
              <p className="mt-1.5 text-accent">→ {f.recommendation}</p>
            </div>
          ))}
        </CardContent>
      </Card>

      <div className="grid grid-cols-1 gap-4 lg:grid-cols-2">
        <Card>
          <CardHeader>
            <CardTitle>Indicators of Compromise</CardTitle>
          </CardHeader>
          <CardContent className="pt-0">
            <table className="w-full text-xs">
              <thead>
                <tr className="border-b border-border text-left text-[10px] uppercase tracking-wide text-muted">
                  <th className="pb-2 font-medium">Type</th>
                  <th className="pb-2 font-medium">Value</th>
                  <th className="pb-2 font-medium">Context</th>
                </tr>
              </thead>
              <tbody>
                {report.iocs.slice(0, 15).map((ioc, i) => (
                  <tr key={i} className="border-b border-border/50 last:border-0">
                    <td className="py-1.5 pr-2 text-muted">{ioc.ioc_type}</td>
                    <td className="py-1.5 pr-2 font-mono text-[11px]">{ioc.value}</td>
                    <td className="py-1.5 text-muted">{ioc.context}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle>Security control recommendations</CardTitle>
          </CardHeader>
          <CardContent className="pt-0">
            <ul className="space-y-1.5 text-xs text-muted">
              {report.recommendations.map((rec, i) => (
                <li key={i} className="flex gap-2">
                  <span className="text-accent">•</span>
                  {rec}
                </li>
              ))}
            </ul>
          </CardContent>
        </Card>
      </div>
    </div>
  );
}
