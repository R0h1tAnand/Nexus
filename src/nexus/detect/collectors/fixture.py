"""Fixture collector: reads bundled, recorded telemetry (``fixtures/telemetry``)
instead of a live SIEM — what powers ``--fixture`` / ``--dry-run`` detection
validation and the public demo.
"""

from __future__ import annotations

import json
from datetime import datetime
from functools import lru_cache

from nexus.config import FIXTURES_DIR
from nexus.detect.collectors.base import Collector
from nexus.models.detection import TelemetryEvent

EVENTS_FIXTURE_PATH = FIXTURES_DIR / "telemetry" / "events.json"


@lru_cache
def _load_events() -> list[TelemetryEvent]:
    if not EVENTS_FIXTURE_PATH.exists():
        return []
    data = json.loads(EVENTS_FIXTURE_PATH.read_text())
    return [TelemetryEvent(**item) for item in data]


class FixtureCollector(Collector):
    name = "fixture"

    def is_available(self) -> bool:
        return EVENTS_FIXTURE_PATH.exists()

    def fetch_events(
        self,
        hosts: list[str] | None = None,
        start: datetime | None = None,
        end: datetime | None = None,
    ) -> list[TelemetryEvent]:
        events = _load_events()
        if hosts:
            host_set = {h.lower() for h in hosts}
            events = [e for e in events if e.host.lower() in host_set]
        return events
