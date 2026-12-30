"""Report generation: assembles a CampaignReport from a CampaignRun +
DetectionSummary (+ optional AttackGraphReport), then renders it to
HTML/PDF/Markdown/JSON.
"""

from __future__ import annotations

import uuid
from pathlib import Path

from jinja2 import Environment, FileSystemLoader, select_autoescape

from nexus.attack import get_technique
from nexus.config import FIXTURES_DIR
from nexus.graph.export import to_summary_dict
from nexus.models.attack import CoverageEntry, NavigatorLayer
from nexus.models.detection import DetectionSummary
from nexus.models.graph import AttackGraphReport
from nexus.models.report import IOC, CampaignReport, Finding
from nexus.models.scenario import CampaignRun, StepStatus
from nexus.report.scorecard import build_scorecard

TEMPLATES_DIR = Path(__file__).resolve().parent / "templates"
GENERATED_REPORTS_DIR = FIXTURES_DIR / "reports"

_SEVERITY_BY_VERDICT = {
    "missed": "high",
    "logged_only": "medium",
    "forwarded": "low",
    "detected": "info",
    "alerted": "info",
}


def _build_navigator_layer(name: str, detection_summary: DetectionSummary) -> NavigatorLayer:
    entries = [
        CoverageEntry(
            technique_id=d.technique_id,
            technique_name=d.technique_name,
            tactic=d.tactic,
            executed=True,
            detected=d.verdict.value in ("detected", "alerted"),
            score=d.score,
            comment=d.notes,
        )
        for d in detection_summary.detections
    ]
    return NavigatorLayer.from_coverage(name, entries)


def _build_findings(detection_summary: DetectionSummary) -> tuple[list[Finding], list[Finding]]:
    findings: list[Finding] = []
    gap_findings: list[Finding] = []
    for d in detection_summary.detections:
        finding = Finding(
            finding_id=f"finding-{d.step_id}",
            title=f"{d.technique_name} ({d.technique_id}) — {d.verdict.value.replace('_', ' ').title()}",
            severity=_SEVERITY_BY_VERDICT.get(d.verdict.value, "info"),
            technique_id=d.technique_id,
            tactic=d.tactic,
            description=d.notes or f"Technique executed against {d.host}.",
            evidence=[f"Host: {d.host}", f"Executed at: {d.executed_at}"]
            + ([f"Detected at: {d.detected_at} (MTTD {d.mttd_seconds}s)"] if d.detected_at else [])
            + ([f"Matched Sigma rules: {', '.join(d.matched_sigma_rules)}"] if d.matched_sigma_rules else [])
            + ([f"Alert IDs: {', '.join(d.alert_ids)}"] if d.alert_ids else []),
            recommendation=(
                "No action required — technique was detected within acceptable MTTD."
                if d.verdict.value in ("detected", "alerted")
                else f"Close this detection gap: ensure {', '.join(d.missing_sources or d.expected_sources)} "
                "is collected, forwarded, and covered by a tuned detection rule."
            ),
        )
        findings.append(finding)
        if d.verdict.value in ("missed", "logged_only"):
            gap_findings.append(finding)
    return findings, gap_findings


def _build_iocs(run: CampaignRun) -> list[IOC]:
    iocs: list[IOC] = []
    for step in run.steps:
        if step.status != StepStatus.SUCCESS:
            continue
        iocs.append(IOC(ioc_type="hostname", value=step.target_host, context=f"Target of {step.step_id}"))
        if "exe" in (step.stdout or "").lower():
            for token in step.stdout.split():
                if token.lower().endswith(".exe"):
                    iocs.append(IOC(ioc_type="filename", value=token.strip(), context=step.step_id))
    # De-duplicate while preserving order.
    seen: set[tuple[str, str]] = set()
    deduped = []
    for ioc in iocs:
        key = (ioc.ioc_type, ioc.value)
        if key not in seen:
            seen.add(key)
            deduped.append(ioc)
    return deduped


def _build_recommendations(detection_summary: DetectionSummary, graph_report: AttackGraphReport | None) -> list[str]:
    recs = [
        f"Close the detection gap for {g.technique_id} ({get_technique(g.technique_id).name}) on {g.host}: {g.notes}"
        for g in detection_summary.gaps
    ]
    if graph_report:
        recs += [r.recommendation for r in graph_report.remediations]
    return recs


def build_report(
    run: CampaignRun,
    detection_summary: DetectionSummary,
    graph_report: AttackGraphReport | None = None,
    report_id: str | None = None,
) -> CampaignReport:
    """Assemble the full CampaignReport artifact from pipeline outputs."""
    scorecard = build_scorecard(run, detection_summary, graph_report)
    findings, gap_findings = _build_findings(detection_summary)
    navigator_layer = _build_navigator_layer(f"NEXUS — {run.scenario_name}", detection_summary)

    attack_steps = sum(1 for s in run.steps if s.status == StepStatus.SUCCESS)
    attack_coverage_pct = round(100 * attack_steps / run.total_count, 1) if run.total_count else 0.0

    timeline = [
        {
            "step_id": s.step_id,
            "name": s.name,
            "technique_id": s.technique_id,
            "tactic": s.tactic,
            "host": s.target_host,
            "status": s.status.value,
            "started_at": s.started_at.isoformat() if s.started_at else None,
            "finished_at": s.finished_at.isoformat() if s.finished_at else None,
        }
        for s in run.steps
    ]

    return CampaignReport(
        report_id=report_id or f"report-{uuid.uuid4().hex[:10]}",
        run_id=run.run_id,
        scenario_name=run.scenario_name,
        scorecard=scorecard,
        attack_coverage_pct=attack_coverage_pct,
        detection_coverage_pct=detection_summary.coverage_pct,
        mean_mttd_seconds=detection_summary.mean_mttd_seconds,
        findings=findings,
        gap_findings=gap_findings,
        iocs=_build_iocs(run),
        recommendations=_build_recommendations(detection_summary, graph_report),
        navigator_layer=navigator_layer.model_dump(),
        timeline=timeline,
        attack_paths=[to_summary_dict(graph_report)] if graph_report else [],
    )


def _jinja_env() -> Environment:
    return Environment(
        loader=FileSystemLoader(str(TEMPLATES_DIR)),
        autoescape=select_autoescape(["html"]),
    )


def render_html(report: CampaignReport) -> str:
    env = _jinja_env()
    template = env.get_template("report.html.j2")
    return template.render(report=report)


def render_markdown(report: CampaignReport) -> str:
    env = _jinja_env()
    template = env.get_template("report.md.j2")
    return template.render(report=report)


def render_pdf(report: CampaignReport) -> bytes:
    """Requires the optional `[report]` extra (WeasyPrint)."""
    try:
        from weasyprint import HTML
    except ImportError as exc:
        raise RuntimeError(
            "WeasyPrint is required for PDF rendering; install with `pip install nexus-ptv[report]`"
        ) from exc
    html = render_html(report)
    return HTML(string=html).write_pdf()


def save_report(
    report: CampaignReport,
    formats: tuple[str, ...] = ("json", "html"),
    out_dir: Path | None = None,
) -> dict[str, Path]:
    out_dir = out_dir or GENERATED_REPORTS_DIR
    out_dir.mkdir(parents=True, exist_ok=True)
    paths: dict[str, Path] = {}

    if "json" in formats:
        path = out_dir / f"{report.report_id}.json"
        path.write_text(report.model_dump_json(indent=2))
        paths["json"] = path
    if "html" in formats:
        path = out_dir / f"{report.report_id}.html"
        path.write_text(render_html(report))
        paths["html"] = path
    if "markdown" in formats:
        path = out_dir / f"{report.report_id}.md"
        path.write_text(render_markdown(report))
        paths["markdown"] = path
    if "pdf" in formats:
        path = out_dir / f"{report.report_id}.pdf"
        path.write_bytes(render_pdf(report))
        paths["pdf"] = path

    return paths
