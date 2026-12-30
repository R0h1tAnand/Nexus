"""MITRE ATT&CK Enterprise technique loader.

Primary path: load the full STIX bundle via ``mitreattack-python`` (cached
locally). Fallback path (used by default so the repo works fully offline /
in CI without a network fetch): a small bundled JSON of the techniques this
project's scenarios actually reference, in ``fixtures/attack/techniques.json``.
"""

from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path

from nexus.config import FIXTURES_DIR
from nexus.models.attack import Technique

_BUNDLED_TECHNIQUES_PATH = FIXTURES_DIR / "attack" / "techniques.json"


@lru_cache
def load_bundled_techniques() -> dict[str, Technique]:
    """Load the small, offline-friendly technique set bundled with this repo.

    This covers exactly the techniques used by the shipped scenarios (see
    ``nexus/engine/scenarios/*.yml``) plus their tactics, so campaign/report
    generation never needs network access or the full multi-MB ATT&CK STIX
    bundle to run in CI or in the public demo.
    """
    if not _BUNDLED_TECHNIQUES_PATH.exists():
        return {}
    data = json.loads(_BUNDLED_TECHNIQUES_PATH.read_text())
    return {t["technique_id"]: Technique(**t) for t in data}


def get_technique(technique_id: str) -> Technique:
    techniques = load_bundled_techniques()
    if technique_id in techniques:
        return techniques[technique_id]
    base_id = technique_id.split(".")[0]
    if base_id in techniques:
        parent = techniques[base_id]
        return Technique(
            technique_id=technique_id,
            name=f"{parent.name} (sub-technique)",
            tactic=parent.tactic,
            tactics=parent.tactics,
            platforms=parent.platforms,
            is_sub_technique=True,
            parent_technique_id=base_id,
        )
    # Last resort: synthesize a minimal stub so the pipeline never crashes on
    # an unrecognized id (e.g. a user-authored scenario references a new one).
    return Technique(technique_id=technique_id, name=technique_id, tactic="unknown")


def load_full_attack_bundle(cache_dir: Path | None = None) -> list[Technique]:
    """Optional: fetch the full Enterprise ATT&CK STIX bundle via
    ``mitreattack-python``'s MitreAttackData, for users who want complete
    technique metadata rather than the bundled subset. Requires network
    access and the ``mitreattack-python`` dependency; not required for the
    core pipeline to run.
    """
    try:
        from mitreattack.stix20 import MitreAttackData
    except ImportError as exc:  # pragma: no cover
        raise RuntimeError(
            "mitreattack-python is required for load_full_attack_bundle(); "
            "install with `pip install nexus-ptv[all]`"
        ) from exc

    cache_dir = cache_dir or (FIXTURES_DIR / "attack" / ".cache")
    cache_dir.mkdir(parents=True, exist_ok=True)
    bundle_path = cache_dir / "enterprise-attack.json"
    if not bundle_path.exists():
        raise FileNotFoundError(
            f"Expected a downloaded STIX bundle at {bundle_path}. "
            "Download enterprise-attack.json from the MITRE/CTI repo first."
        )
    attack_data = MitreAttackData(str(bundle_path))
    techniques: list[Technique] = []
    for t in attack_data.get_techniques(remove_revoked_deprecated=True):
        technique_id = next(
            (ref.external_id for ref in t.external_references if ref.source_name == "mitre-attack"),
            t.id,
        )
        tactics = [phase.phase_name for phase in getattr(t, "kill_chain_phases", [])]
        techniques.append(
            Technique(
                technique_id=technique_id,
                name=t.name,
                tactic=tactics[0] if tactics else "unknown",
                tactics=tactics,
                platforms=getattr(t, "x_mitre_platforms", []) or [],
                is_sub_technique=getattr(t, "x_mitre_is_subtechnique", False),
            )
        )
    return techniques
