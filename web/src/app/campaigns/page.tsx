import { dataSource } from "@/lib/datasource";
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { cn, statusClasses } from "@/lib/utils";

export const dynamic = "force-dynamic";

export default async function CampaignsPage() {
  const [run, scenarios] = await Promise.all([
    dataSource.runCampaign("assumed_breach"),
    dataSource.getScenarios(),
  ]);

  const scenario = scenarios.find((s) => s.scenario_id === run.scenario_id);
  const maxOffset = Math.max(
    ...run.steps
      .filter((s) => s.started_at)
      .map((s) => new Date(s.started_at!).getTime())
  );
  const minOffset = Math.min(
    ...run.steps
      .filter((s) => s.started_at)
      .map((s) => new Date(s.started_at!).getTime())
  );
  const span = Math.max(maxOffset - minOffset, 1000);

  return (
    <div className="mx-auto max-w-6xl px-8 py-10 space-y-6">
      <div className="flex items-start justify-between">
        <div>
          <h1 className="text-2xl font-semibold tracking-tight">Campaigns</h1>
          <p className="mt-1 text-sm text-muted">
            {scenario?.name ?? run.scenario_id} · Run <code className="text-xs">{run.run_id}</code>
          </p>
        </div>
        <Badge className="border-accent/30 bg-accent/10 text-accent">
          {run.success_count}/{run.total_count} steps succeeded
        </Badge>
      </div>

      <Card>
        <CardHeader>
          <CardTitle>Available scenarios</CardTitle>
        </CardHeader>
        <CardContent className="grid grid-cols-1 gap-2 pt-0 sm:grid-cols-2">
          {scenarios.map((s) => (
            <div
              key={s.scenario_id}
              className={cn(
                "rounded-lg border px-3 py-2.5 text-xs",
                s.scenario_id === run.scenario_id
                  ? "border-accent/40 bg-accent/5"
                  : "border-border bg-surface-raised"
              )}
            >
              <div className="font-medium text-foreground">{s.name}</div>
              <div className="mt-0.5 text-muted">{s.step_count} steps</div>
            </div>
          ))}
        </CardContent>
      </Card>

      <Card>
        <CardHeader>
          <CardTitle>Execution timeline</CardTitle>
          <CardDescription>Step order follows the scenario&apos;s dependency graph, not necessarily tactic order.</CardDescription>
        </CardHeader>
        <CardContent className="pt-0">
          <div className="space-y-1.5">
            {run.steps.map((step) => {
              const start = step.started_at ? new Date(step.started_at).getTime() : minOffset;
              const end = step.finished_at ? new Date(step.finished_at).getTime() : start + 1000;
              const leftPct = ((start - minOffset) / span) * 100;
              const widthPct = Math.max(((end - start) / span) * 100, 0.8);

              return (
                <div key={step.step_id} className="flex items-center gap-3 text-xs">
                  <div className="w-44 shrink-0 truncate text-foreground/90" title={step.name}>
                    {step.name}
                  </div>
                  <div className="w-20 shrink-0 font-mono text-[10px] text-accent">{step.technique_id}</div>
                  <div className="relative h-5 flex-1 rounded bg-surface-raised">
                    <div
                      className={cn(
                        "absolute top-0.5 h-4 rounded",
                        step.status === "success" && "bg-emerald-500/60",
                        step.status === "failed" && "bg-red-500/70",
                        step.status === "skipped" && "bg-yellow-500/50"
                      )}
                      style={{ left: `${leftPct}%`, width: `${widthPct}%` }}
                      title={`${step.started_at} → ${step.finished_at}`}
                    />
                  </div>
                  <div className={cn("w-16 shrink-0 rounded-full border px-2 py-0.5 text-center text-[10px]", statusClasses(step.status))}>
                    {step.status}
                  </div>
                </div>
              );
            })}
          </div>
        </CardContent>
      </Card>

      <Card>
        <CardHeader>
          <CardTitle>Step detail</CardTitle>
        </CardHeader>
        <CardContent className="pt-0">
          <table className="w-full text-xs">
            <thead>
              <tr className="border-b border-border text-left text-[10px] uppercase tracking-wide text-muted">
                <th className="pb-2 font-medium">Step</th>
                <th className="pb-2 font-medium">Tactic</th>
                <th className="pb-2 font-medium">Host</th>
                <th className="pb-2 font-medium">Status</th>
                <th className="pb-2 font-medium">Output</th>
              </tr>
            </thead>
            <tbody>
              {run.steps.map((step) => (
                <tr key={step.step_id} className="border-b border-border/50 align-top last:border-0">
                  <td className="py-2 pr-3 font-medium">{step.name}</td>
                  <td className="py-2 pr-3 text-muted">{step.tactic}</td>
                  <td className="py-2 pr-3 font-mono text-[11px] text-muted">{step.host}</td>
                  <td className="py-2 pr-3">
                    <span className={cn("rounded-full border px-2 py-0.5 text-[10px]", statusClasses(step.status))}>
                      {step.status}
                    </span>
                  </td>
                  <td className="max-w-md py-2 font-mono text-[10px] text-muted whitespace-pre-wrap">
                    {(step.error ?? step.stdout).slice(0, 220)}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </CardContent>
      </Card>
    </div>
  );
}
