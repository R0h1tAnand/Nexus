# Security & Responsible Use

## ⚠️ This repository is intentionally offensive and intentionally vulnerable

NEXUS deploys **deliberately misconfigured Active Directory infrastructure** (Kerberoastable
accounts, abusable ACLs, exploitable delegation, vulnerable ADCS templates, weak GPOs) and
orchestrates **real adversary tradecraft** (credential theft, lateral movement, persistence,
C2) against that infrastructure using real tooling (Caldera, Sliver, Impacket, NetExec, Atomic
Red Team).

This is by design: the entire point of the platform is to generate authentic attacker
telemetry so that defensive detections can be validated against it. That design makes the
lab **actively dangerous** if misused.

### Rules

1. **Lab-only, isolated networks only.** Never deploy any part of the `infra/` IaC on a
   network segment that is routable to the internet or to any production system. The
   Terraform and Vagrant configs default to private/NAT networking and should stay that way.
2. **No production credentials, ever.** Do not point `nexus.yml` at a real corporate domain,
   real SIEM tenant, or real C2 infrastructure. Every default in this repo targets the
   disposable lab it ships with.
3. **Authorized use only.** Only run the adversary-simulation engine against infrastructure
   you own or are explicitly authorized to test (your own lab, or a written-authorization
   engagement). This project does not authorize testing of any third-party system.
4. **Treat lab credentials as compromised.** Seed/default credentials in `infra/ansible` and
   `fixtures/` are intentionally weak and published in this repo. Rotate or discard them;
   never reuse them anywhere else.
5. **The public demo (Vercel) is read-only and fixture-backed.** It contains no live
   credentials, no live C2 session, and cannot reach any lab. It exists purely to showcase
   the reporting/graph/detection UI from recorded sample data.

### Reporting a vulnerability in NEXUS itself (the software, not the intentionally-vulnerable lab)

If you find a security issue in the NEXUS *codebase* (e.g., the FastAPI control API, the Next.js
dashboard, secrets handling, or supply-chain issues in dependencies) — as opposed to the
intentionally vulnerable lab it provisions — please open a private security advisory on GitHub
rather than a public issue.

### Data handling

- Credentials/API tokens are read from environment variables or an untracked `.env` file only.
  `.env*` is gitignored; `*.example` files contain placeholders only.
- No telemetry, PCAP, or event data collected from a real engagement should ever be committed.
  Only synthetic/sample fixtures belong in `fixtures/`.
