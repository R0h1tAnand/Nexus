import { dataSource, nexusMode } from "@/lib/datasource";
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from "@/components/ui/card";
import { cn } from "@/lib/utils";
import { CheckCircle2, XCircle } from "lucide-react";

export const dynamic = "force-dynamic";

export default async function LabPage() {
  const [lab, engine] = await Promise.all([dataSource.getLabStatus(), dataSource.getEngineStatus()]);

  return (
    <div className="mx-auto max-w-6xl px-8 py-10 space-y-6">
      <div>
        <h1 className="text-2xl font-semibold tracking-tight">Lab &amp; Engine Status</h1>
        <p className="mt-1 text-sm text-muted">
          {nexusMode === "demo"
            ? "Demo mode never connects to a real lab — this reflects a fixture snapshot."
            : "Live status of the lab provisioning tooling and adversary-emulation backends."}
        </p>
      </div>

      <Card>
        <CardHeader>
          <CardTitle>Executor backends</CardTitle>
          <CardDescription>Caldera is the default; every backend is swappable per-step via scenario YAML.</CardDescription>
        </CardHeader>
        <CardContent className="grid grid-cols-2 gap-3 pt-0 sm:grid-cols-5">
          {Object.entries(engine).map(([name, available]) => (
            <StatusTile key={name} label={name} ok={available} />
          ))}
        </CardContent>
      </Card>

      <Card>
        <CardHeader>
          <CardTitle>Infrastructure-as-Code tooling</CardTitle>
          <CardDescription>Terraform (Azure) + Vagrant (local) provision the vulnerable AD lab.</CardDescription>
        </CardHeader>
        <CardContent className="grid grid-cols-2 gap-3 pt-0 sm:grid-cols-4">
          <StatusTile label="vagrant binary" ok={lab.vagrant_available} />
          <StatusTile label="terraform binary" ok={lab.terraform_available} />
          <StatusTile label="infra/vagrant/" ok={lab.vagrant_dir_exists} />
          <StatusTile label="infra/terraform/azure/" ok={lab.terraform_dir_exists} />
        </CardContent>
      </Card>

      <Card>
        <CardHeader>
          <CardTitle>Lab commands</CardTitle>
        </CardHeader>
        <CardContent className="space-y-2 pt-0 font-mono text-xs text-muted">
          <div>$ nexus lab up --provider vagrant --profile light</div>
          <div>$ nexus lab snapshot --name pre-campaign</div>
          <div>$ nexus lab restore --name pre-campaign</div>
          <div>$ nexus lab destroy --provider vagrant</div>
        </CardContent>
      </Card>
    </div>
  );
}

function StatusTile({ label, ok }: { label: string; ok: boolean }) {
  return (
    <div
      className={cn(
        "flex items-center gap-2 rounded-lg border px-3 py-2.5 text-xs",
        ok ? "border-emerald-500/30 bg-emerald-500/5 text-emerald-300" : "border-border bg-surface-raised text-muted"
      )}
    >
      {ok ? <CheckCircle2 size={14} /> : <XCircle size={14} />}
      <span className="truncate">{label}</span>
    </div>
  );
}
