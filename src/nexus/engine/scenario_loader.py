"""Loads declarative Scenario definitions from the bundled YAML files."""

from __future__ import annotations

from pathlib import Path

import yaml

from nexus.models.scenario import Scenario

SCENARIOS_DIR = Path(__file__).resolve().parent / "scenarios"


def list_scenario_ids() -> list[str]:
    return sorted(p.stem for p in SCENARIOS_DIR.glob("*.yml"))


def load_scenario(scenario_id: str) -> Scenario:
    path = SCENARIOS_DIR / f"{scenario_id}.yml"
    if not path.exists():
        available = ", ".join(list_scenario_ids())
        raise FileNotFoundError(f"Unknown scenario '{scenario_id}'. Available: {available}")
    data = yaml.safe_load(path.read_text())
    return Scenario(**data)


def load_all_scenarios() -> list[Scenario]:
    return [load_scenario(sid) for sid in list_scenario_ids()]
