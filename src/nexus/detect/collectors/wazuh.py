"""Wazuh collector: queries the Wazuh Indexer/API for alerts and raw events
in a host/time window, normalizing them into ``TelemetryEvent`` records so
``detect.matcher`` can treat them identically to fixture or Elastic data.
"""

from __future__ import annotations

from datetime import datetime

import httpx

from nexus.config import WazuhSettings
from nexus.detect.collectors.base import Collector
from nexus.models.detection import TelemetryEvent


class WazuhCollector(Collector):
    name = "wazuh"

    def __init__(self, settings: WazuhSettings):
        self.settings = settings
        self._token: str | None = None
        self._client = httpx.Client(base_url=settings.api_url, verify=settings.verify_tls, timeout=10.0)

    def _authenticate(self) -> str | None:
        try:
            resp = self._client.post(
                "/security/user/authenticate",
                auth=(self.settings.username, self.settings.password),
            )
            resp.raise_for_status()
            return resp.json()["data"]["token"]
        except httpx.HTTPError:
            return None

    def is_available(self) -> bool:
        self._token = self._authenticate()
        return self._token is not None

    def fetch_events(
        self,
        hosts: list[str] | None = None,
        start: datetime | None = None,
        end: datetime | None = None,
    ) -> list[TelemetryEvent]:
        if not self._token:
            self._token = self._authenticate()
        if not self._token:
            return []

        headers = {"Authorization": f"Bearer {self._token}"}
        query: dict = {"limit": 500}
        if start:
            query["q"] = f"timestamp>{start.isoformat()}"

        try:
            resp = self._client.get("/alerts", params=query, headers=headers)
            resp.raise_for_status()
            raw_alerts = resp.json().get("data", {}).get("affected_items", [])
        except httpx.HTTPError:
            return []

        events: list[TelemetryEvent] = []
        for alert in raw_alerts:
            agent = alert.get("agent", {})
            host = agent.get("name", "unknown")
            if hosts and host.lower() not in {h.lower() for h in hosts}:
                continue
            rule = alert.get("rule", {})
            events.append(
                TelemetryEvent(
                    source=alert.get("decoder", {}).get("name", "wazuh"),
                    event_id=str(rule.get("id", "")),
                    host=host,
                    timestamp=alert.get("timestamp", ""),
                    raw=alert,
                    forwarded=True,
                    sigma_matches=[rule.get("description", "")] if rule.get("id") else [],
                )
            )
        return events
