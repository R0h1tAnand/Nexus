"""NEXUS — Enterprise Adversary Simulation & Purple-Team Validation Platform.

NEXUS orchestrates ATT&CK-mapped adversary campaigns against a (real or
fixture-backed) enterprise Active Directory lab, then measures whether the
defensive stack actually detected what happened: was it logged, forwarded,
matched by a detection rule, alerted on, and how long did that take.

The package is organized by pipeline stage:

- ``nexus.infra``   — lab lifecycle (Terraform/Vagrant wrappers, snapshot/restore)
- ``nexus.graph``   — BloodHound ingestion + attack-path analysis (assumed breach)
- ``nexus.engine``  — scenario execution against pluggable C2/executor backends
- ``nexus.detect``  — SIEM/telemetry collection, Sigma matching, MTTD scoring
- ``nexus.report``  — report generation (HTML/PDF/JSON), ATT&CK coverage, scorecards
- ``nexus.api``     — FastAPI control API consumed by the Next.js dashboard
"""

__version__ = "0.1.0"
