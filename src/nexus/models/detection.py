"""Detection-validation models — the output of nexus.detect: did the defensive
stack see what the adversary-simulation engine did?
"""

from __future__ import annotations

from enum import Enum

from pydantic import BaseModel, Field


class DetectionVerdict(str, Enum):
    """Per-technique outcome, ordered worst → best."""

    MISSED = "missed"              # Not logged anywhere
    LOGGED_ONLY = "logged_only"    # Raw event exists but was not forwarded
    FORWARDED = "forwarded"        # Reached the SIEM but no rule matched
    DETECTED = "detected"          # A Sigma rule matched the forwarded event
    ALERTED = "alerted"            # Detection escalated to an actual alert


class TelemetryEvent(BaseModel):
    """A single normalized event pulled from a collector (Wazuh/Elastic/etc.)."""

    source: str = Field(..., description="e.g. sysmon, security, zeek, suricata")
    event_id: str
    host: str
    timestamp: str
    raw: dict = Field(default_factory=dict)
    forwarded: bool = False
    sigma_matches: list[str] = Field(default_factory=list)
    alert_ids: list[str] = Field(default_factory=list)
    offset_seconds: float | None = Field(
        None,
        description=(
            "Fixture-replay only: seconds since campaign start, used instead of the "
            "absolute `timestamp` so MTTD math stays sane when a dry-run replays at "
            "'now' against fixture telemetry recorded on a fixed historical date. "
            "Live collectors leave this unset and rely on `timestamp`."
        ),
    )


class Detection(BaseModel):
    """Detection-validation result for a single executed scenario step."""

    step_id: str
    technique_id: str
    technique_name: str
    tactic: str
    host: str
    executed_at: str

    verdict: DetectionVerdict = DetectionVerdict.MISSED
    matched_events: list[TelemetryEvent] = Field(default_factory=list)
    matched_sigma_rules: list[str] = Field(default_factory=list)
    alert_ids: list[str] = Field(default_factory=list)

    detected_at: str | None = None
    mttd_seconds: float | None = Field(
        None, description="Mean-time-to-detect: detected_at - executed_at, if detected"
    )

    expected_sources: list[str] = Field(default_factory=list)
    missing_sources: list[str] = Field(
        default_factory=list, description="Expected event sources that produced nothing"
    )
    notes: str = ""

    @property
    def score(self) -> int:
        """0-100 score feeding the ATT&CK Navigator coverage heatmap."""
        return {
            DetectionVerdict.MISSED: 0,
            DetectionVerdict.LOGGED_ONLY: 25,
            DetectionVerdict.FORWARDED: 50,
            DetectionVerdict.DETECTED: 80,
            DetectionVerdict.ALERTED: 100,
        }[self.verdict]


class DetectionSummary(BaseModel):
    """Aggregate detection-coverage summary for a full campaign run."""

    run_id: str
    detections: list[Detection] = Field(default_factory=list)

    @property
    def total_techniques(self) -> int:
        return len({d.technique_id for d in self.detections})

    @property
    def detected_count(self) -> int:
        return sum(
            1
            for d in self.detections
            if d.verdict in (DetectionVerdict.DETECTED, DetectionVerdict.ALERTED)
        )

    @property
    def coverage_pct(self) -> float:
        if not self.detections:
            return 0.0
        return round(100 * self.detected_count / len(self.detections), 1)

    @property
    def mean_mttd_seconds(self) -> float | None:
        values = [d.mttd_seconds for d in self.detections if d.mttd_seconds is not None]
        if not values:
            return None
        return round(sum(values) / len(values), 1)

    @property
    def gaps(self) -> list[Detection]:
        """Techniques that executed but produced no detection (the headline finding)."""
        return [
            d
            for d in self.detections
            if d.verdict in (DetectionVerdict.MISSED, DetectionVerdict.LOGGED_ONLY)
        ]
