"""Executive scorecard — the top-of-report summary table (illustrative, per
the project's own disclaimer, never a claim about a real environment).
"""

from __future__ import annotations

from nexus.models.detection import DetectionSummary
from nexus.models.graph import AttackGraphReport
from nexus.models.report import ScorecardRow
from nexus.models.scenario import CampaignRun, StepStatus


def build_scorecard(
    run: CampaignRun,
    detection_summary: DetectionSummary,
    graph_report: AttackGraphReport | None = None,
) -> list[ScorecardRow]:
    rows: list[ScorecardRow] = []

    rows.append(
        ScorecardRow(
            assessment="Initial foothold",
            result="Successful",
            detail=f"Assumed-breach start: {run.scenario_name}",
        )
    )

    discovery_steps = [s for s in run.steps if s.tactic == "discovery"]
    discovery_ok = discovery_steps and all(s.status == StepStatus.SUCCESS for s in discovery_steps)
    rows.append(
        ScorecardRow(
            assessment="Domain enumeration",
            result="Completed" if discovery_ok else "Partial",
            detail=(
                f"{sum(1 for s in discovery_steps if s.status == StepStatus.SUCCESS)}/"
                f"{len(discovery_steps)} discovery steps succeeded"
            ),
        )
    )

    privesc_steps = [s for s in run.steps if s.tactic in ("credential-access", "privilege-escalation")]
    privesc_ok = any(s.status == StepStatus.SUCCESS for s in privesc_steps)
    rows.append(
        ScorecardRow(
            assessment="Privilege escalation",
            result="Successful" if privesc_ok else "Not achieved",
            detail=(
                f"{sum(1 for s in privesc_steps if s.status == StepStatus.SUCCESS)}/"
                f"{len(privesc_steps)} credential-access/privesc steps succeeded"
            ),
        )
    )

    lateral_steps = [s for s in run.steps if s.tactic == "lateral-movement"]
    lateral_ok_count = sum(1 for s in lateral_steps if s.status == StepStatus.SUCCESS)
    lateral_failed = [s for s in lateral_steps if s.status == StepStatus.FAILED]
    detail = f"{lateral_ok_count}/{len(lateral_steps)} lateral-movement techniques succeeded"
    if lateral_failed:
        detail += f" ({', '.join(s.technique_id for s in lateral_failed)} blocked)"
    rows.append(
        ScorecardRow(
            assessment="Lateral movement",
            result="Successful" if lateral_ok_count else "Not achieved",
            detail=detail,
        )
    )

    rows.append(
        ScorecardRow(
            assessment="Endpoint telemetry",
            result="Captured" if detection_summary.detections else "Not captured",
            detail=f"{len(detection_summary.detections)} technique executions evaluated for telemetry",
        )
    )

    coverage = detection_summary.coverage_pct
    if coverage >= 90:
        siem_result = "Fully successful"
    elif coverage >= 40:
        siem_result = "Partially successful"
    else:
        siem_result = "Largely unsuccessful"
    rows.append(
        ScorecardRow(
            assessment="SIEM detection",
            result=siem_result,
            detail=(
                f"{detection_summary.detected_count}/{len(detection_summary.detections)} "
                f"techniques detected or alerted ({coverage}% coverage)"
            ),
        )
    )

    gaps = detection_summary.gaps
    rows.append(
        ScorecardRow(
            assessment="Detection gaps",
            result=f"{len(gaps)} identified" if gaps else "None identified",
            detail=", ".join(f"{g.technique_id} ({g.step_id})" for g in gaps) or "—",
        )
    )

    rows.append(
        ScorecardRow(
            assessment="Remediation recommendations",
            result="Generated",
            detail=(
                f"{len(graph_report.remediations)} attack-path remediations + {len(gaps)} detection-gap recommendations"
                if graph_report
                else f"{len(gaps)} detection-gap recommendations"
            ),
        )
    )

    return rows
