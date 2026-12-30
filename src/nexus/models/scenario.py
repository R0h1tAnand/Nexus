"""Campaign/scenario definitions — the declarative contract between the
adversary-simulation engine (what to run) and the detection engine (what we
expect telemetry to show when it runs).
"""

from __future__ import annotations

from datetime import UTC, datetime
from enum import StrEnum

from pydantic import BaseModel, Field


class ExecutorKind(StrEnum):
    CALDERA = "caldera"
    SLIVER = "sliver"
    ATOMIC = "atomic"
    IMPACKET = "impacket"
    NETEXEC = "netexec"
    MANUAL = "manual"


class StepStatus(StrEnum):
    PENDING = "pending"
    RUNNING = "running"
    SUCCESS = "success"
    FAILED = "failed"
    SKIPPED = "skipped"


class TelemetryExpectation(BaseModel):
    """What we expect the defensive stack to produce when a step runs.

    This is the purple-team "contract": each scenario step declares which
    log sources *should* capture it and which Sigma rule(s) *should* fire.
    detect.matcher compares this against what actually showed up.
    """

    event_sources: list[str] = Field(
        default_factory=list,
        description="e.g. ['sysmon:1', 'security:4768', 'zeek:kerberos']",
    )
    sigma_rule_ids: list[str] = Field(default_factory=list)
    expected_log_fields: dict[str, str] = Field(default_factory=dict)
    notes: str = ""


class ScenarioStep(BaseModel):
    """One ATT&CK-mapped action within a campaign."""

    step_id: str
    name: str
    technique_id: str = Field(..., description="MITRE ATT&CK technique, e.g. T1558.003")
    tactic: str
    executor: ExecutorKind = ExecutorKind.CALDERA
    target_host: str = Field(..., description="Logical host alias within the lab topology")
    ability_ref: str | None = Field(
        default=None, description="Backend-specific reference: Caldera ability GUID, Atomic test id, etc."
    )
    command: str | None = Field(default=None, description="Raw command/module for impacket/netexec executors")
    inputs: dict[str, str] = Field(default_factory=dict)
    depends_on: list[str] = Field(default_factory=list, description="step_ids that must succeed first")
    telemetry_expectation: TelemetryExpectation = Field(default_factory=TelemetryExpectation)
    description: str = ""

    status: StepStatus = StepStatus.PENDING
    started_at: datetime | None = None
    finished_at: datetime | None = None
    stdout: str = ""
    error: str | None = None


class Scenario(BaseModel):
    """A declarative, ATT&CK-mapped adversary campaign definition."""

    scenario_id: str
    name: str
    description: str = ""
    assumed_breach_host: str = Field(
        ..., description="Logical host where the simulated foothold begins (never Domain Admin)"
    )
    steps: list[ScenarioStep]
    tags: list[str] = Field(default_factory=list)

    def ordered_steps(self) -> list[ScenarioStep]:
        """Topologically order steps by depends_on (stable for acyclic dependency DAGs)."""
        resolved: list[ScenarioStep] = []
        resolved_ids: set[str] = set()
        remaining = list(self.steps)
        while remaining:
            progressed = False
            for step in list(remaining):
                if all(dep in resolved_ids for dep in step.depends_on):
                    resolved.append(step)
                    resolved_ids.add(step.step_id)
                    remaining.remove(step)
                    progressed = True
            if not progressed:
                # Cyclic or missing dependency — append remainder in original order rather than hang.
                resolved.extend(remaining)
                break
        return resolved


class CampaignRun(BaseModel):
    """A concrete execution of a Scenario (either live or --dry-run from fixtures)."""

    run_id: str
    scenario_id: str
    scenario_name: str
    dry_run: bool = True
    started_at: datetime = Field(default_factory=lambda: datetime.now(UTC))
    finished_at: datetime | None = None
    steps: list[ScenarioStep] = Field(default_factory=list)

    @property
    def success_count(self) -> int:
        return sum(1 for s in self.steps if s.status == StepStatus.SUCCESS)

    @property
    def total_count(self) -> int:
        return len(self.steps)
