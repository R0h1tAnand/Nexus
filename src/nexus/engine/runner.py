"""Campaign runner: executes a Scenario's steps in dependency order against
either a live backend (via ``engine.executors``) or, with ``dry_run=True``,
a recorded fixture transcript — so a full campaign can "run" with no lab,
no Caldera server, and no network access at all. This is what backs
``nexus demo`` and the public Vercel dashboard's replay feature.
"""

from __future__ import annotations

import json
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path

from nexus.config import FIXTURES_DIR
from nexus.engine.executors import get_executor
from nexus.engine.executors.base import ExecutionResult
from nexus.models.scenario import CampaignRun, Scenario, StepStatus

CAMPAIGN_FIXTURES_DIR = FIXTURES_DIR / "campaigns"


def _load_fixture_transcript(scenario_id: str) -> dict | None:
    path = CAMPAIGN_FIXTURES_DIR / f"{scenario_id}.json"
    if not path.exists():
        return None
    return json.loads(path.read_text())


def _replay_step_from_fixture(step_id: str, fixture: dict, base_time: datetime) -> ExecutionResult | None:
    record = next((s for s in fixture.get("steps", []) if s["step_id"] == step_id), None)
    if record is None:
        return None
    offset = timedelta(seconds=record.get("offset_seconds", 0))
    duration = timedelta(seconds=record.get("duration_seconds", 1))
    started = base_time + offset
    return ExecutionResult(
        success=record.get("success", True),
        stdout=record.get("stdout", ""),
        stderr=record.get("stderr", ""),
        started_at=started,
        finished_at=started + duration,
        error=record.get("error"),
    )


def run_campaign(
    scenario: Scenario,
    dry_run: bool = True,
    run_id: str | None = None,
    inputs: dict[str, str] | None = None,
) -> CampaignRun:
    """Execute every step of ``scenario`` in dependency order.

    When ``dry_run`` is True (the default, and the only mode that requires
    no live infrastructure), each step is replayed from
    ``fixtures/campaigns/<scenario_id>.json`` if present, falling back to a
    synthetic per-executor dry_run() otherwise.
    """
    run = CampaignRun(
        run_id=run_id or f"run-{uuid.uuid4().hex[:10]}",
        scenario_id=scenario.scenario_id,
        scenario_name=scenario.name,
        dry_run=dry_run,
    )

    fixture = _load_fixture_transcript(scenario.scenario_id) if dry_run else None
    base_time = datetime.now(timezone.utc)
    global_inputs = inputs or {}

    for step in scenario.ordered_steps():
        step.inputs = {**global_inputs, **step.inputs}

        # A step whose dependency failed is skipped, not silently run.
        if any(
            dep_step.status != StepStatus.SUCCESS
            for dep_step in run.steps
            if dep_step.step_id in step.depends_on
        ):
            step.status = StepStatus.SKIPPED
            run.steps.append(step)
            continue

        step.status = StepStatus.RUNNING
        step.started_at = datetime.now(timezone.utc)

        if dry_run:
            result = (
                _replay_step_from_fixture(step.step_id, fixture, base_time)
                if fixture
                else get_executor(step.executor).dry_run(step)
            )
        else:
            result = get_executor(step.executor).execute(step)

        step.started_at = result.started_at
        step.finished_at = result.finished_at
        step.stdout = result.stdout
        step.error = result.error
        step.status = StepStatus.SUCCESS if result.success else StepStatus.FAILED
        run.steps.append(step)

    run.finished_at = datetime.now(timezone.utc)
    return run


def save_run(run: CampaignRun, out_dir: Path | None = None) -> Path:
    out_dir = out_dir or (FIXTURES_DIR / "generated")
    out_dir.mkdir(parents=True, exist_ok=True)
    path = out_dir / f"{run.run_id}.json"
    path.write_text(run.model_dump_json(indent=2, by_alias=True))
    return path
