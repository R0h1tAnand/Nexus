"""FastAPI control API — what the Next.js dashboard's `live` mode talks to.

Exposes the engine/graph/detect/report pipeline over REST with an OpenAPI
schema. Every route works against bundled fixtures by default (so the API
itself is demoable with no live lab, Caldera, or SIEM), and against live
backends once ``nexus.yml`` points at them.
"""

from __future__ import annotations

from fastapi import Depends, FastAPI, HTTPException, Security
from fastapi.middleware.cors import CORSMiddleware
from fastapi.security import APIKeyHeader

from nexus.config import get_settings
from nexus.detect.collectors.fixture import FixtureCollector
from nexus.detect.matcher import validate_campaign
from nexus.engine import list_scenario_ids, load_scenario, run_campaign
from nexus.engine.executors import list_executor_status
from nexus.graph.export import to_cytoscape_elements, to_summary_dict
from nexus.graph.pathfinder import analyze_from_fixture
from nexus.infra.lifecycle import lab_status
from nexus.report import build_report

app = FastAPI(
    title="NEXUS Control API",
    description="Control plane for the NEXUS adversary-simulation & purple-team validation platform.",
    version="0.1.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # the dashboard is a trusted first-party client; tighten for a public deployment
    allow_methods=["GET", "POST"],
    allow_headers=["*"],
)

_api_key_header = APIKeyHeader(name="Authorization", auto_error=False)


def require_auth(token: str | None = Security(_api_key_header)) -> None:
    settings = get_settings()
    if not settings.api_auth_token:
        return  # auth disabled (local dev default)
    expected = f"Bearer {settings.api_auth_token}"
    if token != expected:
        raise HTTPException(status_code=401, detail="Invalid or missing bearer token.")


@app.get("/health")
def health() -> dict:
    return {"status": "ok"}


@app.get("/scenarios", dependencies=[Depends(require_auth)])
def scenarios() -> list[dict]:
    return [
        {"scenario_id": s.scenario_id, "name": s.name, "description": s.description, "step_count": len(s.steps)}
        for s in (load_scenario(sid) for sid in list_scenario_ids())
    ]


@app.post("/campaigns/run", dependencies=[Depends(require_auth)])
def run(scenario_id: str = "assumed_breach", dry_run: bool = True) -> dict:
    scenario = load_scenario(scenario_id)
    campaign_run = run_campaign(scenario, dry_run=dry_run)
    return {
        "run_id": campaign_run.run_id,
        "scenario_id": campaign_run.scenario_id,
        "success_count": campaign_run.success_count,
        "total_count": campaign_run.total_count,
        "steps": [
            {
                "step_id": s.step_id,
                "name": s.name,
                "technique_id": s.technique_id,
                "tactic": s.tactic,
                "host": s.target_host,
                "status": s.status.value,
                "started_at": s.started_at.isoformat() if s.started_at else None,
                "finished_at": s.finished_at.isoformat() if s.finished_at else None,
                "stdout": s.stdout,
                "error": s.error,
            }
            for s in campaign_run.steps
        ],
    }


@app.get("/graph/analyze", dependencies=[Depends(require_auth)])
def graph_analyze(max_paths: int = 10) -> dict:
    report = analyze_from_fixture(max_paths=max_paths)
    return {**to_summary_dict(report), "elements": to_cytoscape_elements(report)}


@app.get("/detect/validate", dependencies=[Depends(require_auth)])
def detect_validate(scenario_id: str = "assumed_breach") -> dict:
    scenario = load_scenario(scenario_id)
    campaign_run = run_campaign(scenario, dry_run=True)
    events = FixtureCollector().fetch_events()
    summary = validate_campaign(campaign_run, events)
    return {
        "run_id": summary.run_id,
        "coverage_pct": summary.coverage_pct,
        "mean_mttd_seconds": summary.mean_mttd_seconds,
        "detections": [d.model_dump() for d in summary.detections],
        "gaps": [g.model_dump() for g in summary.gaps],
    }


@app.get("/reports/latest", dependencies=[Depends(require_auth)])
def latest_report(scenario_id: str = "assumed_breach") -> dict:
    scenario = load_scenario(scenario_id)
    campaign_run = run_campaign(scenario, dry_run=True)
    events = FixtureCollector().fetch_events()
    summary = validate_campaign(campaign_run, events)
    graph_report = analyze_from_fixture() if scenario_id == "assumed_breach" else None
    report = build_report(campaign_run, summary, graph_report)
    return report.model_dump()


@app.get("/engine/status", dependencies=[Depends(require_auth)])
def engine_status() -> dict:
    return list_executor_status()


@app.get("/lab/status", dependencies=[Depends(require_auth)])
def lab_status_route() -> dict:
    return lab_status()
