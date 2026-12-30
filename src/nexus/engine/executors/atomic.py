"""Atomic Red Team executor adapter.

Invokes `Invoke-AtomicRedTeam`'s PowerShell module on a target host (locally
or via an existing remote session established by another step/backend) to
run a specific Atomic test for a technique. Useful for techniques with no
Caldera ability authored yet, or as a fast, well-documented reference
implementation for a given technique_id.
"""

from __future__ import annotations

import shutil
import subprocess

from nexus.engine.executors.base import ExecutionResult, Executor


class AtomicExecutor(Executor):
    name = "atomic"

    def __init__(self, timeout_s: float = 90.0):
        self.timeout_s = timeout_s

    def is_available(self) -> bool:
        return shutil.which("pwsh") is not None or shutil.which("powershell") is not None

    def execute(self, step) -> ExecutionResult:
        shell = shutil.which("pwsh") or shutil.which("powershell")
        if not shell:
            return ExecutionResult(
                success=False,
                error="PowerShell (pwsh) not found on PATH — required to run Invoke-AtomicRedTeam.",
            )

        test_guid = step.inputs.get("atomic_test_guid")
        ps_command = (
            f"Import-Module Invoke-AtomicRedTeam; "
            f"Invoke-AtomicTest {step.technique_id} "
            + (f"-TestGuids {test_guid} " if test_guid else "")
            + "-Confirm:$false"
        )

        try:
            proc = subprocess.run(
                [shell, "-NoProfile", "-NonInteractive", "-Command", ps_command],
                capture_output=True,
                text=True,
                timeout=self.timeout_s,
                check=False,
            )
            return ExecutionResult(
                success=proc.returncode == 0,
                stdout=proc.stdout,
                stderr=proc.stderr,
                error=None if proc.returncode == 0 else f"Exit code {proc.returncode}",
            )
        except subprocess.TimeoutExpired:
            return ExecutionResult(success=False, error=f"Atomic test timed out after {self.timeout_s}s")
