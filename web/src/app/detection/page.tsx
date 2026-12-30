import { dataSource } from "@/lib/datasource";
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from "@/components/ui/card";
import { cn, formatPct, formatSeconds, verdictClasses } from "@/lib/utils";
import { MttdChart } from "@/components/mttd-chart";

export const dynamic = "force-dynamic";

const VERDICT_LABELS: Record<string, string> = {
  missed: "Missed",
  logged_only: "Logged only",
  forwarded: "Forwarded",
  detected: "Detected",
  alerted: "Alerted",
};

export default async function DetectionPage() {
  const result = await dataSource.validateDetections("assumed_breach");

  const byTactic = result.detections.reduce<Record<string, typeof result.detections>>((acc, d) => {
    (acc[d.tactic] ??= []).push(d);
    return acc;
  }, {});

  return (
    <div className="mx-auto max-w-6xl px-8 py-10 space-y-6">
      <div className="flex items-start justify-between">
        <div>
          <h1 className="text-2xl font-semibold tracking-tight">Detection Coverage</h1>
          <p className="mt-1 text-sm text-muted">
            For every executed technique: was it logged, forwarded, matched by a rule, and alerted on?
          </p>
        </div>
        <div className="text-right">
          <div className="text-3xl font-semibold text-emerald-400">{formatPct(result.coverage_pct)}</div>
          <div className="text-xs text-muted">coverage · mean MTTD {formatSeconds(result.mean_mttd_seconds)}</div>
        </div>
      </div>

      <Card>
        <CardHeader>
          <CardTitle>Mean time to detect, by technique</CardTitle>
          <CardDescription>Only techniques that were actually detected or alerted on have a measured MTTD.</CardDescription>
        </CardHeader>
        <CardContent className="pt-0">
          <MttdChart detections={result.detections} />
        </CardContent>
      </Card>

      <Card>
        <CardHeader>
          <CardTitle>ATT&amp;CK coverage heatmap</CardTitle>
          <CardDescription>Grouped by tactic — the same shape as an exported Navigator layer.</CardDescription>
        </CardHeader>
        <CardContent className="space-y-4 pt-0">
          {Object.entries(byTactic).map(([tactic, items]) => (
            <div key={tactic}>
              <div className="mb-2 text-[11px] font-medium uppercase tracking-wide text-muted">{tactic}</div>
              <div className="flex flex-wrap gap-2">
                {items.map((d) => (
                  <div
                    key={d.step_id}
                    className={cn(
                      "min-w-[140px] rounded-lg border px-3 py-2 text-xs",
                      verdictClasses(d.verdict)
                    )}
                    title={d.notes}
                  >
                    <div className="font-mono text-[11px] font-semibold">{d.technique_id}</div>
                    <div className="mt-0.5 truncate text-[10px] opacity-80">{d.technique_name}</div>
                    <div className="mt-1 text-[10px] font-medium uppercase tracking-wide">
                      {VERDICT_LABELS[d.verdict] ?? d.verdict}
                    </div>
                  </div>
                ))}
              </div>
            </div>
          ))}
        </CardContent>
      </Card>

      <Card>
        <CardHeader>
          <CardTitle>Detection gaps ({result.gaps.length})</CardTitle>
          <CardDescription>The headline finding — techniques that executed but produced no actionable detection.</CardDescription>
        </CardHeader>
        <CardContent className="space-y-2 pt-0">
          {result.gaps.map((g) => (
            <div key={g.step_id} className={cn("rounded-lg border px-3 py-2.5 text-xs", verdictClasses(g.verdict))}>
              <div className="flex items-center justify-between">
                <span className="font-mono text-[11px] font-semibold">{g.technique_id}</span>
                <span className="text-[10px] uppercase tracking-wide opacity-80">{VERDICT_LABELS[g.verdict]}</span>
              </div>
              <div className="mt-1 opacity-90">{g.notes}</div>
              <div className="mt-1 text-[10px] opacity-60">Host: {g.host} · Expected: {g.expected_sources.join(", ")}</div>
            </div>
          ))}
        </CardContent>
      </Card>
    </div>
  );
}
