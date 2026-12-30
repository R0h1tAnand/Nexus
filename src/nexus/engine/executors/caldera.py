"""Caldera executor adapter — the default C2/adversary-emulation backend.

Talks to a running MITRE/Apache Caldera server's REST v2 API
(https://caldera.readthedocs.io/) to launch abilities against agents and
poll for link completion. Abilities are referenced by the scenario step's
``ability_ref`` (a Caldera ability GUID or, for abilities authored by this
project, a stockpile-style name resolved via ``_resolve_ability_id``).
"""

from __future__ import annotations

import time

import httpx

from nexus.config import CalderaSettings
from nexus.engine.executors.base import ExecutionResult, Executor


class CalderaExecutor(Executor):
    name = "caldera"

    def __init__(self, settings: CalderaSettings, poll_timeout_s: float = 60.0, poll_interval_s: float = 2.0):
        self.settings = settings
        self.poll_timeout_s = poll_timeout_s
        self.poll_interval_s = poll_interval_s
        self._client = httpx.Client(
            base_url=settings.url,
            headers={"KEY": settings.api_key_red},
            timeout=10.0,
        )

    def is_available(self) -> bool:
        try:
            resp = self._client.get("/api/v2/health")
            return resp.status_code == 200
        except httpx.HTTPError:
            return False

    def _resolve_agent_paw(self, target_host: str) -> str | None:
        """Map a logical lab hostname to a live Caldera agent 'paw'."""
        try:
            resp = self._client.get("/api/v2/agents")
            resp.raise_for_status()
            for agent in resp.json():
                if agent.get("host", "").lower() in target_host.lower():
                    return agent.get("paw")
        except httpx.HTTPError:
            return None
        return None

    def execute(self, step) -> ExecutionResult:
        if not step.ability_ref:
            return ExecutionResult(success=False, error="Step has no ability_ref for Caldera executor.")

        paw = self._resolve_agent_paw(step.target_host)
        if not paw:
            return ExecutionResult(
                success=False,
                error=f"No live Caldera agent found for host '{step.target_host}'. "
                "Is the agent (sandcat) deployed and checked in?",
            )

        try:
            op_resp = self._client.post(
                "/api/v2/operations",
                json={
                    "name": f"nexus-{step.step_id}",
                    "adversary": {"adversary_id": step.ability_ref},
                    "group": "",
                    "autonomous": 1,
                    "state": "running",
                    "auto_close": True,
                },
            )
            op_resp.raise_for_status()
            operation = op_resp.json()
            operation_id = operation.get("id")
        except httpx.HTTPError as exc:
            return ExecutionResult(success=False, error=f"Caldera operation launch failed: {exc}")

        elapsed = 0.0
        final_state = "unknown"
        while elapsed < self.poll_timeout_s:
            try:
                status_resp = self._client.get(f"/api/v2/operations/{operation_id}")
                status_resp.raise_for_status()
                op_status = status_resp.json()
                final_state = op_status.get("state", "unknown")
                if final_state in ("finished", "cleanup"):
                    return ExecutionResult(
                        success=True,
                        stdout=f"Caldera operation {operation_id} finished (state={final_state})",
                        raw_response=op_status,
                    )
            except httpx.HTTPError:
                pass
            time.sleep(self.poll_interval_s)
            elapsed += self.poll_interval_s

        return ExecutionResult(
            success=False,
            error=f"Caldera operation {operation_id} did not finish within {self.poll_timeout_s}s "
            f"(last state={final_state})",
        )
