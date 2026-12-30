"""Sliver executor adapter.

Drives a Sliver C2 server via its gRPC client API (the `sliver-py` client
library) to task an active implant session with a command. Sliver is
offered as an alternative C2 backend to Caldera — more realistic
implant/beacon tradecraft, at the cost of more operator plumbing (sessions
must already be established on target hosts, typically via another step's
initial-access ability).
"""

from __future__ import annotations

from nexus.config import SliverSettings
from nexus.engine.executors.base import ExecutionResult, Executor


class SliverExecutor(Executor):
    name = "sliver"

    def __init__(self, settings: SliverSettings):
        self.settings = settings
        self._client = None

    def _connect(self):
        """Lazily connect via sliver_py.SliverClientConfig — optional dependency."""
        if self._client is not None:
            return self._client
        try:
            from sliver import SliverClient, SliverClientConfig  # type: ignore
        except ImportError as exc:
            raise RuntimeError(
                "sliver-py is not installed. Install with `pip install sliver-py` "
                "to use the Sliver executor backend."
            ) from exc
        config = SliverClientConfig.parse_config_file(self.settings.config_path)
        self._client = SliverClient(config)
        return self._client

    def is_available(self) -> bool:
        try:
            self._connect()
            return True
        except Exception:
            return False

    def _find_session_for_host(self, client, target_host: str):
        sessions = client.sessions()  # type: ignore[attr-defined]
        for session in sessions:
            if target_host.lower() in getattr(session, "Hostname", "").lower():
                return session
        return None

    def execute(self, step) -> ExecutionResult:
        try:
            client = self._connect()
        except RuntimeError as exc:
            return ExecutionResult(success=False, error=str(exc))

        session = self._find_session_for_host(client, step.target_host)
        if session is None:
            return ExecutionResult(
                success=False,
                error=f"No active Sliver session found for host '{step.target_host}'.",
            )

        command = step.command or step.inputs.get("sliver_command", "")
        if not command:
            return ExecutionResult(success=False, error="Step has no command for Sliver executor.")

        try:
            interactive = client.interact_session(session.ID)  # type: ignore[attr-defined]
            result = interactive.execute(command, [])
            output = result.Stdout.decode(errors="replace") if result.Stdout else ""
            return ExecutionResult(success=True, stdout=output, raw_response={"status": result.Status})
        except Exception as exc:  # noqa: BLE001 - surface any backend error as a failed step
            return ExecutionResult(success=False, error=f"Sliver task execution failed: {exc}")
