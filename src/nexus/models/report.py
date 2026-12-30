"""Report / scorecard models — the final output consumed by README screenshots,
the generated HTML/PDF reports, and the Next.js dashboard.
"""

from __future__ import annotations

from datetime import datetime, timezone

from pydantic import BaseModel, Field


class ScorecardRow(BaseModel):
    assessment: str
    result: str
    detail: str = ""


class Finding(BaseModel):
    finding_id: str
    title: str
    severity: str = Field(..., description="critical | high | medium | low | info")
    technique_id: str | None = None
    tactic: str | None = None
    description: str
    evidence: list[str] = Field(default_factory=list, description="Commands run / events observed")
    recommendation: str = ""


class IOC(BaseModel):
    ioc_type: str = Field(..., description="hash | ip | hostname | filename | registry_key | ...")
    value: str
    context: str = ""


class CampaignReport(BaseModel):
    """The top-level report artifact: everything needed to render HTML/PDF/JSON
    and everything the Next.js dashboard's Reports view displays.
    """

    report_id: str
    run_id: str
    scenario_name: str
    generated_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    disclaimer: str = (
        "Results below are illustrative output of a lab run against bundled fixtures "
        "or a disposable lab environment. They are not a claim about any production "
        "environment's actual security posture."
    )

    scorecard: list[ScorecardRow] = Field(default_factory=list)
    attack_coverage_pct: float = 0.0
    detection_coverage_pct: float = 0.0
    mean_mttd_seconds: float | None = None

    findings: list[Finding] = Field(default_factory=list)
    gap_findings: list[Finding] = Field(default_factory=list)
    iocs: list[IOC] = Field(default_factory=list)
    recommendations: list[str] = Field(default_factory=list)

    navigator_layer: dict = Field(default_factory=dict)
    timeline: list[dict] = Field(default_factory=list)
    attack_paths: list[dict] = Field(default_factory=list)
