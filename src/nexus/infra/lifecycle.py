"""Provider-agnostic lab lifecycle: wraps the Terraform and Vagrant IaC in
``infra/`` so the CLI (and the FastAPI control API's Lab view) can
provision, snapshot, restore, and destroy the lab without the caller
needing to know which backend is configured.

This module shells out to the real `terraform` / `vagrant` binaries — it is
gated on the user actually having compute and the IaC tooling installed,
per the project's design: the rest of NEXUS runs fully on fixtures without
this module ever being invoked.
"""

from __future__ import annotations

import shutil
import subprocess
from pathlib import Path

from nexus.config import REPO_ROOT

INFRA_DIR = REPO_ROOT / "infra"
VAGRANT_DIR = INFRA_DIR / "vagrant"
TERRAFORM_DIR = INFRA_DIR / "terraform" / "azure"


class LabToolMissing(RuntimeError):
    pass


def _require_binary(name: str) -> str:
    path = shutil.which(name)
    if not path:
        raise LabToolMissing(
            f"'{name}' was not found on PATH. Install it to manage the live lab, "
            "or stick to `--fixture`/`--dry-run` commands which need no lab at all."
        )
    return path


def _run(cmd: list[str], cwd: Path) -> str:
    proc = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, check=False)
    if proc.returncode != 0:
        return f"[FAILED] {' '.join(cmd)}\n{proc.stderr or proc.stdout}"
    return proc.stdout or f"[OK] {' '.join(cmd)}"


def lab_up(provider: str = "vagrant", profile: str = "light") -> str:
    if provider == "vagrant":
        _require_binary("vagrant")
        import os

        env = os.environ.copy()
        env["NEXUS_LAB_PROFILE"] = profile  # read by the Vagrantfile to pick light vs full topology
        proc = subprocess.run(["vagrant", "up"], cwd=VAGRANT_DIR, env=env, capture_output=True, text=True, check=False)
        return proc.stdout if proc.returncode == 0 else f"[FAILED] vagrant up\n{proc.stderr or proc.stdout}"
    if provider == "terraform":
        _require_binary("terraform")
        _run(["terraform", "init", "-input=false"], cwd=TERRAFORM_DIR)
        return _run(
            ["terraform", "apply", "-auto-approve", f"-var=lab_profile={profile}"],
            cwd=TERRAFORM_DIR,
        )
    raise ValueError(f"Unknown provider '{provider}'. Use 'vagrant' or 'terraform'.")


def lab_destroy(provider: str = "vagrant") -> str:
    if provider == "vagrant":
        _require_binary("vagrant")
        return _run(["vagrant", "destroy", "-f"], cwd=VAGRANT_DIR)
    if provider == "terraform":
        _require_binary("terraform")
        return _run(["terraform", "destroy", "-auto-approve"], cwd=TERRAFORM_DIR)
    raise ValueError(f"Unknown provider '{provider}'. Use 'vagrant' or 'terraform'.")


def lab_snapshot(name: str) -> str:
    """Vagrant snapshot (VirtualBox/libvirt) — fast reset point between scenario runs."""
    _require_binary("vagrant")
    return _run(["vagrant", "snapshot", "save", name], cwd=VAGRANT_DIR)


def lab_restore(name: str) -> str:
    _require_binary("vagrant")
    return _run(["vagrant", "snapshot", "restore", name], cwd=VAGRANT_DIR)


def lab_status() -> dict:
    """Best-effort status check, used by the FastAPI Lab endpoint / CLI."""
    status: dict[str, object] = {
        "vagrant_available": shutil.which("vagrant") is not None,
        "terraform_available": shutil.which("terraform") is not None,
        "vagrant_dir_exists": VAGRANT_DIR.exists(),
        "terraform_dir_exists": TERRAFORM_DIR.exists(),
    }
    if status["vagrant_available"] and VAGRANT_DIR.exists():
        proc = subprocess.run(["vagrant", "status"], cwd=VAGRANT_DIR, capture_output=True, text=True, check=False)
        status["vagrant_status"] = proc.stdout
    return status
