# NEXUS

### Enterprise Adversary Simulation & Purple-Team Validation Platform

[![CI](https://github.com/OWNER/nexus/actions/workflows/ci.yml/badge.svg)](https://github.com/OWNER/nexus/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
[![Python 3.11+](https://img.shields.io/badge/python-3.11%2B-blue)](pyproject.toml)
[![Next.js](https://img.shields.io/badge/Next.js-16-black)](web/package.json)
*(badges use an `OWNER/nexus` placeholder — update once pushed to your own GitHub repo)*

**NEXUS measures whether your defensive stack actually caught the attack — not just whether the attack worked.**

Most red-team labs stop at "we got Domain Admin." NEXUS goes further: it runs a full
MITRE ATT&CK-mapped adversary campaign against a (real or disposable) enterprise Active
Directory lab, then answers the question that actually matters to a security program —
*was each technique logged, forwarded to the SIEM, matched by a detection rule, and
alerted on — and how long did that take?*

> ⚠️ **This project deploys intentionally vulnerable infrastructure and runs real
> offensive tooling.** Read [SECURITY.md](SECURITY.md) before deploying anything beyond
> the fixture-backed demo. Lab-only. Authorized use only.

---

## What it does

| Stage | What NEXUS does |
|---|---|
| **A. Infrastructure** | Terraform (Azure) + Vagrant (local) + Ansible provision a vulnerable enterprise AD lab — DC, workstations, file server, Linux host, intentional misconfigurations (Kerberoastable SPNs, abusable ACLs, delegation, ADCS ESC1) — with snapshot/restore. |
| **B. Attack-Path Analysis** | Ingests BloodHound data into Neo4j and ranks attack paths from an **assumed-breach foothold** (never starting at Domain Admin) to high-value targets, with remediation suggestions ("cut this one edge → N paths removed"). |
| **C. Adversary Simulation** | Runs ATT&CK-mapped campaigns through pluggable executor backends — **Caldera** (default), Sliver, Atomic Red Team, Impacket, NetExec — covering discovery, Kerberoasting/AS-REP Roasting, PtH/PtT, DCSync assessment, RBCD abuse, lateral movement (SMB/WinRM/WMI/RDP/DCOM), persistence, collection, and exfiltration. |
| **D. Detection Validation** | Correlates executed techniques against Sysmon/WEF/Zeek/Suricata telemetry forwarded to Wazuh/Elastic, matched via Sigma rules — scoring each technique **Missed / Logged-only / Forwarded / Detected / Alerted**, with mean-time-to-detect (MTTD). |
| **E. Reporting** | Generates an executive scorecard, ATT&CK Navigator coverage heatmap, attack-path diagrams, execution timeline, detection-gap report, IOC report, and remediation recommendations — as HTML, PDF, and JSON. |
| **F. Web Dashboard** | A Next.js dashboard renders all of the above. Run it locally against the live FastAPI control API, or try the **[public demo](#live-demo)** — seeded entirely from bundled fixtures, no backend required. |

## Why this is different

This is not another "I got DA in my home lab" writeup. The headline artifact is a
**detection-coverage scorecard**, because the point of adversary simulation is to measure
*defensive* effectiveness:

| Assessment | Result |
|---|---|
| Initial foothold | Successful |
| Domain enumeration | Completed |
| Privilege escalation | Successful |
| Lateral movement | Successful (SMB, WinRM, WMI, DCOM — RDP blocked by policy) |
| Endpoint telemetry | Captured |
| SIEM detection | Partially successful (10/16 techniques detected, 59% ATT&CK coverage) |
| Detection gaps | 4 identified: domain-trust enum, WMI lateral movement, DCOM lateral movement, RBCD abuse |
| Remediation recommendations | Generated |

*(Illustrative sample output from the bundled fixture campaign — see the live demo.)*

## Live demo

**[→ nexus-ptv.vercel.app](#)** *(placeholder — deploy `web/` to Vercel and update this link)*

The public demo is a static, read-only, fixture-backed build of the dashboard. It
contains no live credentials, no live C2 session, and cannot reach any lab — it's a
tour of the Attack Graph, Campaign Timeline, Detection Coverage heatmap, and generated
Report, built from the same recorded sample run shipped in `fixtures/`.

## Quickstart (fixtures only — no lab required)

```bash
pip install -e ".[all]"
nexus demo
```

This runs the full `assumed_breach` campaign in `--dry-run` against bundled fixtures,
validates detection coverage against recorded telemetry, and writes a complete HTML/PDF
report — all with zero live infrastructure.

```bash
nexus campaign run --scenario assumed_breach --dry-run   # replay the campaign
nexus graph analyze --fixture                             # ranked attack paths to DA
nexus detect validate --fixture                           # per-technique detection verdicts
nexus report build --last                                 # HTML + PDF + JSON report
```

### Web dashboard (demo mode — no backend)

```bash
cd web && pnpm install
NEXT_PUBLIC_NEXUS_MODE=demo pnpm dev
```

### Full stack locally (live mode)

```bash
docker compose up
```

Brings up the FastAPI control API, Next.js dashboard (`live` mode), and Neo4j. Point
`nexus.yml` at a running Caldera server and Wazuh/Elastic deployment to drive real
operations against your own lab.

### Deploying the lab (optional, for real engagements)

```bash
# Local — Vagrant, "light" profile (DC + 1 workstation + Linux; fits 16-32GB RAM)
cd infra/vagrant && vagrant up

# Cloud — Terraform on Azure
cd infra/terraform/azure && terraform init && terraform apply
```

See [docs/LAB_SETUP.md](docs/LAB_SETUP.md).

## Architecture

```
src/nexus/
  engine/    — scenario runner + pluggable executors (Caldera, Sliver, Atomic, Impacket, NetExec)
  graph/     — BloodHound ingestion + assumed-breach attack-path analysis (Neo4j)
  detect/    — SIEM collectors + Sigma matching + MTTD scoring
  report/    — HTML/PDF/JSON report + ATT&CK Navigator layer generation
  api/       — FastAPI control API
infra/       — Terraform (Azure) + Vagrant (local) + Ansible (vulnerable AD + defensive stack)
web/         — Next.js dashboard (live + fixture-backed demo modes)
fixtures/    — sample BloodHound graph, recorded telemetry, sample campaign + report
```

See [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) for the full design, and
[docs/ATTACK_COVERAGE.md](docs/ATTACK_COVERAGE.md) for the ATT&CK technique matrix this
project covers.

## Documentation

- [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) — module map, data flow, design rationale
- [docs/LAB_SETUP.md](docs/LAB_SETUP.md) — deploying the vulnerable AD lab (Vagrant / Azure)
- [docs/SCENARIO_AUTHORING.md](docs/SCENARIO_AUTHORING.md) — writing a new ATT&CK-mapped campaign
- [docs/DETECTION_AUTHORING.md](docs/DETECTION_AUTHORING.md) — writing Sigma rules + detection fixtures
- [docs/ATTACK_COVERAGE.md](docs/ATTACK_COVERAGE.md) — full technique coverage matrix
- [CONTRIBUTING.md](CONTRIBUTING.md) — dev setup, conventions, PR checklist
- [SECURITY.md](SECURITY.md) — safety/legal ground rules for this intentionally vulnerable lab

## Built on

[Caldera](https://github.com/mitre/caldera) · [Sliver](https://github.com/BishopFox/sliver) ·
[Atomic Red Team](https://github.com/redcanaryco/atomic-red-team) ·
[Impacket](https://github.com/fortra/impacket) · [NetExec](https://github.com/Pennyw0rth/NetExec) ·
[BloodHound](https://github.com/SpecterOps/BloodHound) · [Sigma](https://github.com/SigmaHQ/sigma) ·
[Zeek](https://zeek.org) · [Suricata](https://suricata.io) ·
[mitreattack-python](https://github.com/mitre-attack/mitreattack-python)

## License

MIT — see [LICENSE](LICENSE).
