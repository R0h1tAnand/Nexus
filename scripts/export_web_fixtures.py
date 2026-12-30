#!/usr/bin/env python3
"""Export the Python fixture pipeline's output to static JSON for the
Next.js dashboard's ``demo`` mode (``web/public/fixtures/``).

Run this whenever a bundled fixture (campaign transcript, telemetry,
sample graph) changes, so the public Vercel demo stays in sync with the
CLI's ``nexus demo`` output. This calls the same FastAPI route handler
functions directly (no HTTP server needed) so the demo JSON shape is
guaranteed identical to what `live` mode receives from the real API.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "src"))

from nexus.api.app import (  # noqa: E402
    detect_validate,
    engine_status,
    graph_analyze,
    latest_report,
    run,
    scenarios,
)
from nexus.infra.lifecycle import lab_status  # noqa: E402

OUT_DIR = REPO_ROOT / "web" / "public" / "fixtures"


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)

    print("Exporting scenarios.json ...")
    (OUT_DIR / "scenarios.json").write_text(json.dumps(scenarios(), indent=2, default=str))

    print("Exporting campaign_run.json ...")
    (OUT_DIR / "campaign_run.json").write_text(
        json.dumps(run(scenario_id="assumed_breach", dry_run=True), indent=2, default=str)
    )

    print("Exporting graph_analyze.json ...")
    (OUT_DIR / "graph_analyze.json").write_text(json.dumps(graph_analyze(), indent=2, default=str))

    print("Exporting detect_validate.json ...")
    (OUT_DIR / "detect_validate.json").write_text(
        json.dumps(detect_validate(scenario_id="assumed_breach"), indent=2, default=str)
    )

    print("Exporting report_latest.json ...")
    (OUT_DIR / "report_latest.json").write_text(
        json.dumps(latest_report(scenario_id="assumed_breach"), indent=2, default=str)
    )

    print("Exporting engine_status.json ...")
    (OUT_DIR / "engine_status.json").write_text(json.dumps(engine_status(), indent=2, default=str))

    print("Exporting lab_status.json ...")
    (OUT_DIR / "lab_status.json").write_text(json.dumps(lab_status(), indent=2, default=str))

    print(f"\nDone. Wrote fixture JSON to {OUT_DIR}")


if __name__ == "__main__":
    main()
