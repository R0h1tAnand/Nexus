"""NetExec (nxc) executor adapter.

NetExec is the actively-maintained successor to CrackMapExec, used here for
SMB/WinRM sweep, credential validation, and remote command execution steps.
Shares the subprocess + command-template pattern with the Impacket adapter.
"""

from __future__ import annotations

import shlex
import shutil
import subprocess

from nexus.engine.executors.base import ExecutionResult, Executor


class NetExecExecutor(Executor):
    name = "netexec"

    def __init__(self, timeout_s: float = 60.0):
        self.timeout_s = timeout_s

    def is_available(self) -> bool:
        return shutil.which("nxc") is not None or shutil.which("netexec") is not None

    def _render_command(self, step) -> str:
        command = step.command or ""
        for key, value in step.inputs.items():
            command = command.replace(f"{{{{{key}}}}}", str(value))
        return command

    def execute(self, step) -> ExecutionResult:
        if not step.command:
            return ExecutionResult(success=False, error="Step has no command for NetExec executor.")

        rendered = self._render_command(step)
        if "{{" in rendered:
            return ExecutionResult(
                success=False,
                error=f"Unresolved template placeholder(s) in command: {rendered}",
            )

        binary = "nxc" if shutil.which("nxc") else "netexec"
        parts = shlex.split(rendered)
        if parts and parts[0] in ("nxc", "netexec"):
            parts[0] = binary

        try:
            proc = subprocess.run(
                parts,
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
            return ExecutionResult(success=False, error="NetExec (nxc) not found on PATH.")
        except subprocess.TimeoutExpired:
            return ExecutionResult(success=False, error=f"Command timed out after {self.timeout_s}s")
