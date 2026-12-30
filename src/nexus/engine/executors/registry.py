"""Executor factory: resolves a scenario step's ``executor`` field (or the
configured default) to a concrete adapter instance, honoring the pluggable
backend design — Caldera is the default, but every backend is swappable via
``nexus.yml``.
"""

from __future__ import annotations

from functools import lru_cache

from nexus.config import get_settings
from nexus.engine.executors.atomic import AtomicExecutor
from nexus.engine.executors.base import Executor
from nexus.engine.executors.caldera import CalderaExecutor
from nexus.engine.executors.impacket import ImpacketExecutor
from nexus.engine.executors.netexec import NetExecExecutor
from nexus.engine.executors.sliver import SliverExecutor
from nexus.models.scenario import ExecutorKind


@lru_cache
def _build_registry() -> dict[str, Executor]:
    settings = get_settings()
    return {
        ExecutorKind.CALDERA.value: CalderaExecutor(settings.engine.caldera),
        ExecutorKind.SLIVER.value: SliverExecutor(settings.engine.sliver),
        ExecutorKind.ATOMIC.value: AtomicExecutor(),
        ExecutorKind.IMPACKET.value: ImpacketExecutor(),
        ExecutorKind.NETEXEC.value: NetExecExecutor(),
    }


def get_executor(kind: ExecutorKind | str | None = None) -> Executor:
    """Resolve an executor by name, falling back to ``engine.default_executor``."""
    settings = get_settings()
    registry = _build_registry()
    name = (kind.value if isinstance(kind, ExecutorKind) else kind) or settings.engine.default_executor
    if name not in registry:
        raise ValueError(f"Unknown executor backend '{name}'. Available: {', '.join(registry)}")
    return registry[name]


def list_executor_status() -> dict[str, bool]:
    """Used by `nexus engine status` to show which backends are reachable."""
    registry = _build_registry()
    return {name: executor.is_available() for name, executor in registry.items()}
