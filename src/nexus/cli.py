"""NEXUS command-line interface.

Every subcommand works fully offline against bundled fixtures by default
(``--fixture`` / ``--dry-run``), and against live infrastructure when
pointed at one via ``nexus.yml`` / environment variables.
"""

from __future__ import annotations

import json
from pathlib import Path

import typer
from rich.console import Console
from rich.table import Table

app = typer.Typer(
    name="nexus",
    help="NEXUS — Enterprise Adversary Simulation & Purple-Team Validation Platform",
    no_args_is_help=True,
)
console = Console()

engine_app = typer.Typer(help="Run and inspect adversary-simulation campaigns.")
campaign_app = typer.Typer(help="Run and inspect adversary-simulation campaigns.")
graph_app = typer.Typer(help="Attack-path analysis over BloodHound-derived graphs.")
detect_app = typer.Typer(help="Detection-coverage validation against SIEM/telemetry.")
report_app = typer.Typer(help="Generate and inspect campaign reports.")
lab_app = typer.Typer(help="Lab lifecycle: provision, snapshot, restore, destroy.")

app.add_typer(campaign_app, name="campaign")
app.add_typer(graph_app, name="graph")
app.add_typer(detect_app, name="detect")
app.add_typer(report_app, name="report")
app.add_typer(lab_app, name="lab")
app.add_typer(engine_app, name="engine")


# --------------------------------------------------------------------------- campaign


@campaign_app.command("list")
def campaign_list() -> None:
    """List available scenario definitions."""
    from nexus.engine import list_scenario_ids

    table = Table(title="Available Scenarios")
    table.add_column("Scenario ID", style="cyan")
    for sid in list_scenario_ids():
        table.add_row(sid)
    console.print(table)


@campaign_app.command("run")
def campaign_run(
    scenario: str = typer.Option("assumed_breach", "--scenario", "-s", help="Scenario id to run."),
    dry_run: bool = typer.Option(True, "--dry-run/--live", help="Replay from fixtures vs. drive a live backend."),
    run_id: str | None = typer.Option(None, help="Fixed run id (useful for reproducible fixture output)."),
    save: bool = typer.Option(True, help="Save the resulting CampaignRun to fixtures/generated/."),
) -> None:
    """Execute a scenario's steps in dependency order."""
    from nexus.engine import load_scenario, run_campaign, save_run

    s = load_scenario(scenario)
    run = run_campaign(s, dry_run=dry_run, run_id=run_id)

    table = Table(title=f"Campaign: {s.name} ({'dry-run' if dry_run else 'LIVE'})")
    table.add_column("Step")
    table.add_column("Technique")
    table.add_column("Host")
    table.add_column("Status")
    for step in run.steps:
        color = {"success": "green", "failed": "red", "skipped": "yellow"}.get(step.status.value, "white")
        table.add_row(step.name, step.technique_id, step.target_host, f"[{color}]{step.status.value}[/{color}]")
    console.print(table)
    console.print(
        f"\n[bold]{run.success_count}/{run.total_count}[/bold] steps succeeded. Run ID: [cyan]{run.run_id}[/cyan]"
    )

    if save:
        path = save_run(run)
        console.print(f"Saved run to {path}")


# --------------------------------------------------------------------------- graph


@graph_app.command("analyze")
def graph_analyze(
    fixture: bool = typer.Option(True, "--fixture/--live", help="Use the bundled sample graph vs. a live Neo4j."),
    max_paths: int = typer.Option(10, help="Maximum ranked paths to display."),
) -> None:
    """Find ranked attack paths from an assumed-breach foothold to high-value targets."""
    if fixture:
        from nexus.graph.pathfinder import analyze_from_fixture

        report = analyze_from_fixture(max_paths=max_paths)
    else:
        from nexus.config import get_settings
        from nexus.graph.live import analyze_live

        console.print("[yellow]Querying live Neo4j...[/yellow]")
        report = analyze_live(get_settings().graph.neo4j, max_paths=max_paths)

    console.print(f"[bold]Foothold:[/bold] {report.foothold}")
    console.print(f"[bold]High-value targets:[/bold] {', '.join(report.high_value_targets)}\n")

    table = Table(title="Ranked Attack Paths")
    table.add_column("Cost")
    table.add_column("Path")
    table.add_column("Techniques")
    for p in report.paths:
        table.add_row(f"{p.total_cost:.2f}", " → ".join(p.nodes), ", ".join(p.techniques))
    console.print(table)

    console.print("\n[bold]Remediation recommendations:[/bold]")
    for r in report.remediations:
        console.print(f"  • {r.recommendation}")


# --------------------------------------------------------------------------- detect


@detect_app.command("validate")
def detect_validate(
    run_id: str | None = typer.Option(None, help="Validate a specific saved run; defaults to replaying fresh."),
    scenario: str = typer.Option("assumed_breach", help="Scenario to replay if --run-id is not given."),
    fixture: bool = typer.Option(True, "--fixture/--live", help="Use recorded telemetry vs. a live SIEM collector."),
) -> None:
    """Validate detection coverage for a campaign run against telemetry."""
    from nexus.config import FIXTURES_DIR, get_settings
    from nexus.detect.collectors.base import Collector
    from nexus.detect.matcher import validate_campaign
    from nexus.engine import load_scenario, run_campaign
    from nexus.models.scenario import CampaignRun

    if run_id:
        run_path = FIXTURES_DIR / "generated" / f"{run_id}.json"
        run = CampaignRun(**json.loads(run_path.read_text()))
    else:
        run = run_campaign(load_scenario(scenario), dry_run=fixture)

    collector: Collector
    if fixture:
        from nexus.detect.collectors.fixture import FixtureCollector

        collector = FixtureCollector()
    else:
        settings = get_settings()
        backend = settings.detect.default_siem
        console.print(f"[yellow]Querying live {backend} collector...[/yellow]")
        if backend == "elastic":
            from nexus.detect.collectors.elastic import ElasticCollector

            collector = ElasticCollector(settings.detect.elastic)
        else:
            from nexus.detect.collectors.wazuh import WazuhCollector

            collector = WazuhCollector(settings.detect.wazuh)
    events = collector.fetch_events()
    summary = validate_campaign(run, events)

    table = Table(title=f"Detection Validation — {run.scenario_name}")
    table.add_column("Technique")
    table.add_column("Step")
    table.add_column("Verdict")
    table.add_column("MTTD (s)")
    verdict_colors = {
        "missed": "red",
        "logged_only": "red",
        "forwarded": "yellow",
        "detected": "green",
        "alerted": "bold green",
    }
    for d in summary.detections:
        color = verdict_colors.get(d.verdict.value, "white")
        table.add_row(d.technique_id, d.step_id, f"[{color}]{d.verdict.value}[/{color}]", str(d.mttd_seconds or "—"))
    console.print(table)

    console.print(
        f"\n[bold]Coverage: {summary.coverage_pct}%[/bold] "
        f"({summary.detected_count}/{len(summary.detections)} detected or alerted) · "
        f"Mean MTTD: {summary.mean_mttd_seconds}s"
    )
    if summary.gaps:
        console.print("\n[bold red]Detection gaps:[/bold red]")
        for g in summary.gaps:
            console.print(f"  • {g.technique_id} ({g.step_id}): {g.notes}")


# --------------------------------------------------------------------------- report


@report_app.command("build")
def report_build(
    scenario: str = typer.Option("assumed_breach", help="Scenario to run and report on."),
    last: bool = typer.Option(False, "--last", help="Alias for running the default scenario fresh."),
    formats: str = typer.Option("html,json", help="Comma-separated: html,json,markdown,pdf"),
    out_dir: Path | None = typer.Option(None, help="Output directory; defaults to fixtures/reports/."),
) -> None:
    """Run the full pipeline (engine → graph → detect) and generate a report."""
    from nexus.detect.collectors.fixture import FixtureCollector
    from nexus.detect.matcher import validate_campaign
    from nexus.engine import load_scenario, run_campaign
    from nexus.graph.pathfinder import analyze_from_fixture
    from nexus.report import build_report, save_report

    s = load_scenario(scenario)
    run = run_campaign(s, dry_run=True)
    events = FixtureCollector().fetch_events()
    summary = validate_campaign(run, events)
    graph_report = analyze_from_fixture() if s.scenario_id == "assumed_breach" else None

    report = build_report(run, summary, graph_report)
    fmt_tuple = tuple(f.strip() for f in formats.split(","))
    paths = save_report(report, formats=fmt_tuple, out_dir=out_dir)

    console.print(f"[bold green]Report generated:[/bold green] {report.report_id}")
    for fmt, path in paths.items():
        console.print(f"  {fmt:10s} {path}")
    console.print(
        f"\nAttack coverage: {report.attack_coverage_pct}% · "
        f"Detection coverage: {report.detection_coverage_pct}% · "
        f"Gaps: {len(report.gap_findings)}"
    )


# --------------------------------------------------------------------------- lab


@lab_app.command("up")
def lab_up(
    provider: str = typer.Option("vagrant", help="vagrant | terraform"),
    profile: str = typer.Option("light", help="light | full"),
) -> None:
    """Provision the vulnerable AD lab (requires the user's own compute)."""
    from nexus.infra.lifecycle import lab_up as _lab_up

    console.print(f"[bold]Provisioning lab[/bold] (provider={provider}, profile={profile})...")
    result = _lab_up(provider=provider, profile=profile)
    console.print(result)


@lab_app.command("snapshot")
def lab_snapshot(name: str = typer.Option(..., help="Snapshot name.")) -> None:
    from nexus.infra.lifecycle import lab_snapshot as _snapshot

    console.print(_snapshot(name))


@lab_app.command("restore")
def lab_restore(name: str = typer.Option(..., help="Snapshot name to restore.")) -> None:
    from nexus.infra.lifecycle import lab_restore as _restore

    console.print(_restore(name))


@lab_app.command("destroy")
def lab_destroy(provider: str = typer.Option("vagrant", help="vagrant | terraform")) -> None:
    from nexus.infra.lifecycle import lab_destroy as _destroy

    console.print(_destroy(provider=provider))


# --------------------------------------------------------------------------- engine


@engine_app.command("status")
def engine_status() -> None:
    """Show reachability of every configured adversary-emulation backend."""
    from nexus.engine.executors import list_executor_status

    table = Table(title="Executor Backend Status")
    table.add_column("Backend")
    table.add_column("Available")
    for name, available in list_executor_status().items():
        color = "green" if available else "red"
        table.add_row(name, f"[{color}]{'yes' if available else 'no'}[/{color}]")
    console.print(table)


# --------------------------------------------------------------------------- demo


@app.command("demo")
def demo() -> None:
    """One-shot: run the full fixture-backed pipeline end-to-end and print a summary.

    This is the single command that proves the whole platform works with no
    live infrastructure at all — the same pipeline behind `nexus campaign run
    --dry-run`, `nexus graph analyze --fixture`, `nexus detect validate
    --fixture`, and `nexus report build` chained together.
    """
    from nexus.detect.collectors.fixture import FixtureCollector
    from nexus.detect.matcher import validate_campaign
    from nexus.engine import load_scenario, run_campaign
    from nexus.graph.pathfinder import analyze_from_fixture
    from nexus.report import build_report, save_report

    console.rule("[bold]NEXUS — Fixture-Backed Demo Run[/bold]")

    s = load_scenario("assumed_breach")
    run = run_campaign(s, dry_run=True)
    console.print(f"[green]✓[/green] Ran campaign '{s.name}': {run.success_count}/{run.total_count} steps succeeded")

    graph_report = analyze_from_fixture()
    console.print(
        f"[green]✓[/green] Attack-path analysis: {len(graph_report.paths)} paths found, "
        f"{len(graph_report.remediations)} remediations suggested"
    )

    events = FixtureCollector().fetch_events()
    summary = validate_campaign(run, events)
    console.print(
        f"[green]✓[/green] Detection validation: {summary.coverage_pct}% coverage, "
        f"{len(summary.gaps)} gaps found, mean MTTD {summary.mean_mttd_seconds}s"
    )

    report = build_report(run, summary, graph_report)
    paths = save_report(report, formats=("html", "json"))
    console.print(f"[green]✓[/green] Report generated: {report.report_id}")
    for fmt, path in paths.items():
        console.print(f"    {fmt}: {path}")

    console.rule("[bold green]Done[/bold green]")
    console.print(f"Open the HTML report: [cyan]{paths.get('html')}[/cyan]")


if __name__ == "__main__":
    app()
