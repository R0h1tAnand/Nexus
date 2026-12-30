import { dataSource } from "@/lib/datasource";
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from "@/components/ui/card";
import { AttackGraphCanvas } from "@/components/attack-graph-canvas";

export const dynamic = "force-dynamic";

export default async function GraphPage() {
  const graph = await dataSource.analyzeGraph();

  return (
    <div className="mx-auto max-w-6xl px-8 py-10 space-y-6">
      <div>
        <h1 className="text-2xl font-semibold tracking-tight">Attack-Path Analysis</h1>
        <p className="mt-1 text-sm text-muted">
          Ranked paths from an <strong className="text-foreground">assumed-breach foothold</strong> —{" "}
          <code className="text-xs">{graph.foothold}</code> — to high-value targets. Never starts from Domain Admin.
        </p>
      </div>

      <Card>
        <CardHeader>
          <CardTitle>Graph</CardTitle>
          <CardDescription>Click a node or edge for details. Gold highlight marks edges on a ranked path.</CardDescription>
        </CardHeader>
        <CardContent className="pt-0">
          <AttackGraphCanvas elements={graph.elements} />
        </CardContent>
      </Card>

      <div className="grid grid-cols-1 gap-4 lg:grid-cols-2">
        <Card>
          <CardHeader>
            <CardTitle>Ranked attack paths ({graph.path_count})</CardTitle>
            <CardDescription>Lower cost = an operator would prefer this route (cheap and quiet).</CardDescription>
          </CardHeader>
          <CardContent className="space-y-2 pt-0">
            {graph.paths.map((p) => (
              <div key={p.path_id} className="rounded-lg border border-border bg-surface-raised px-3 py-2.5 text-xs">
                <div className="flex items-center justify-between">
                  <span className="font-mono text-[11px] text-muted">cost {p.total_cost.toFixed(2)}</span>
                  <span className="font-mono text-[10px] text-accent">{p.techniques.join(", ")}</span>
                </div>
                <div className="mt-1.5 text-[13px] leading-relaxed text-foreground/90">
                  {p.nodes.join(" → ")}
                </div>
              </div>
            ))}
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle>Remediation recommendations</CardTitle>
            <CardDescription>Cutting the highest-impact edge collapses the most routes to privilege.</CardDescription>
          </CardHeader>
          <CardContent className="space-y-2 pt-0">
            {graph.remediations.map((r, i) => (
              <div key={i} className="rounded-lg border border-border bg-surface-raised px-3 py-2.5 text-xs">
                <div className="flex items-center justify-between">
                  <span className="rounded-full border border-red-500/30 bg-red-500/10 px-2 py-0.5 text-[10px] font-medium text-red-400">
                    {r.paths_removed} path(s) removed
                  </span>
                  <span className="text-[10px] text-muted">{r.relationship}</span>
                </div>
                <div className="mt-1.5 text-foreground/90">{r.recommendation}</div>
              </div>
            ))}
          </CardContent>
        </Card>
      </div>
    </div>
  );
}
