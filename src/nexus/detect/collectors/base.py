"""Collector interface: pulls normalized TelemetryEvent records from a SIEM/
log backend for a given time window and set of hosts. ``detect.matcher``
consumes whatever a collector returns, so switching from the bundled fixture
collector to a live Wazuh/Elastic deployment requires no change to matching
logic.
"""

from __future__ import annotations

import abc
from datetime import datetime

from nexus.models.detection import TelemetryEvent


class Collector(abc.ABC):
    name: str = "base"

    @abc.abstractmethod
    def is_available(self) -> bool: ...

    @abc.abstractmethod
    def fetch_events(
        self,
        hosts: list[str] | None = None,
        start: datetime | None = None,
        end: datetime | None = None,
    ) -> list[TelemetryEvent]:
        """Return normalized events, optionally filtered by host and time window."""
