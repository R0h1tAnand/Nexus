"""Elastic collector: queries an Elasticsearch/Kibana Security index for
events and detection-rule alerts, normalizing them into ``TelemetryEvent``
records.
"""

from __future__ import annotations

from datetime import datetime

import httpx

from nexus.config import ElasticSettings
from nexus.detect.collectors.base import Collector
from nexus.models.detection import TelemetryEvent


class ElasticCollector(Collector):
    name = "elastic"

    def __init__(self, settings: ElasticSettings):
        self.settings = settings
        headers = {"Authorization": f"ApiKey {settings.api_key}"} if settings.api_key else {}
        self._client = httpx.Client(
            base_url=settings.url, verify=settings.verify_tls, headers=headers, timeout=10.0
        )

    def is_available(self) -> bool:
        try:
            resp = self._client.get("/_cluster/health")
            return resp.status_code == 200
        except httpx.HTTPError:
            return False

    def fetch_events(
        self,
        hosts: list[str] | None = None,
        start: datetime | None = None,
        end: datetime | None = None,
    ) -> list[TelemetryEvent]:
        must: list[dict] = []
        if hosts:
            must.append({"terms": {"host.name": hosts}})
        if start or end:
            rng: dict = {}
            if start:
                rng["gte"] = start.isoformat()
            if end:
                rng["lte"] = end.isoformat()
            must.append({"range": {"@timestamp": rng}})

        query = {"query": {"bool": {"must": must or [{"match_all": {}}]}}, "size": 500}

        try:
            resp = self._client.post("/winlogbeat-*,logs-*/_search", json=query)
            resp.raise_for_status()
            hits = resp.json().get("hits", {}).get("hits", [])
        except httpx.HTTPError:
            return []

        events: list[TelemetryEvent] = []
        for hit in hits:
            src = hit.get("_source", {})
            events.append(
                TelemetryEvent(
                    source=src.get("event", {}).get("module", "elastic"),
                    event_id=str(src.get("event", {}).get("code", "")),
                    host=src.get("host", {}).get("name", "unknown"),
                    timestamp=src.get("@timestamp", ""),
                    raw=src,
                    forwarded=True,
                    sigma_matches=src.get("kibana", {}).get("alert", {}).get("rule", {}).get("name", []),
                )
            )
        return events
