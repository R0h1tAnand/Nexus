"""The Executor adapter interface.

Every adversary-emulation backend (Caldera, Sliver, Atomic Red Team,
Impacket, NetExec) implements this interface so ``engine.runner`` can drive
a campaign without caring which backend a given step uses. A step declares
its executor in the scenario YAML (``executor: caldera``); ``nexus.yml``
sets the default for backends that have no per-step override.
"""

from __future__ import annotations

import abc
from dataclasses import dataclass, field
from datetime import datetime, timezone


@dataclass
class ExecutionResult:
    success: bool
    stdout: str = ""
    stderr: str = ""
    started_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    finished_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    raw_response: dict | None = None
    error: str | None = None


class Executor(abc.ABC):
    """Base class for all adversary-emulation backend adapters."""

    name: str = "base"

    @abc.abstractmethod
    def is_available(self) -> bool:
        """Cheap connectivity/config check — used by `nexus engine status`."""

    @abc.abstractmethod
    def execute(self, step) -> ExecutionResult:  # step: nexus.models.scenario.ScenarioStep
        """Execute one scenario step against this backend and return the result.

        Implementations MUST NOT raise on expected failures (unreachable host,
        auth failure, ability missing) — they should return
        ``ExecutionResult(success=False, error=...)`` so the runner can mark
        the step failed and continue the campaign.
        """

    def dry_run(self, step) -> ExecutionResult:
        """Default dry-run behaviour: pretend the step ran successfully.

        Backends may override this to replay a recorded fixture transcript
        instead (see ``engine.runner`` for how fixtures are looked up).
        """
        now = datetime.now(timezone.utc)
        return ExecutionResult(
            success=True,
            stdout=f"[dry-run] {self.name} would execute step '{step.step_id}' "
            f"({step.technique_id}) against {step.target_host}",
            started_at=now,
            finished_at=now,
        )
