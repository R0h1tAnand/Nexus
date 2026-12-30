"""Impacket executor adapter.

Runs Impacket example scripts (GetUserSPNs.py, GetNPUsers.py, psexec.py,
wmiexec.py, dcomexec.py, rbcd.py, ...) as subprocesses against a scenario
step's target host. Each step's ``command`` template (from the scenario
YAML) has its ``{{placeholders}}`` filled from ``inputs`` / the engine's
credential context before being run.
"""

from __future__ import annotations

import shlex
import subprocess

from nexus.engine.executors.base import ExecutionResult, Executor


class ImpacketExecutor(Executor):
    name = "impacket"

    def __init__(self, timeout_s: float = 60.0):
        self.timeout_s = timeout_s

    def is_available(self) -> bool:
        """True if at least one representative Impacket script is on PATH."""
        import shutil

        return shutil.which("GetUserSPNs.py") is not None or shutil.which("impacket-GetUserSPNs") is not None

    def _render_command(self, step) -> str:
        command = step.command or ""
        for key, value in step.inputs.items():
            command = command.replace(f"{{{{{key}}}}}", str(value))
        return command

    def execute(self, step) -> ExecutionResult:
        if not step.command:
            return ExecutionResult(success=False, error="Step has no command for Impacket executor.")

        rendered = self._render_command(step)
        if "{{" in rendered:
            return ExecutionResult(
                success=False,
                error=f"Unresolved template placeholder(s) in command: {rendered}",
            )

        try:
            proc = subprocess.run(
                shlex.split(rendered),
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
        except FileNotFoundError:
            return ExecutionResult(
                success=False,
                error=f"Impacket script not found on PATH for command: {rendered.split()[0]!r}",
            )
        except subprocess.TimeoutExpired:
            return ExecutionResult(success=False, error=f"Command timed out after {self.timeout_s}s")
