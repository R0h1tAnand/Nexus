# NEXUS Architecture

## Design principle: fixtures-first, live-optional

Every pipeline stage (engine → graph → detect → report) is implemented as real,
tested Python code that runs identically whether it's reading from a bundled
fixture or a live backend. The backend is selected per-stage in `nexus.yml`:

```yaml
engine:
  default_executor: caldera   # caldera | sliver | atomic | impacket | netexec
detect:
  default_siem: fixture       # fixture | wazuh | elastic
graph:
  use_fixture: true
lab:
  default_provider: none      # none | vagrant | terraform
```

This is what lets the whole platform — campaign execution, attack-path analysis,
detection validation, and report generation — run with **zero live
infrastructure**, while the exact same code drives a real Caldera server, a
real Wazuh/Elastic deployment, and a real Neo4j/BloodHound dataset once you
point it at one.

## Pipeline

```
┌─────────────┐     ┌──────────────┐     ┌──────────────┐     ┌─────────────┐
│   engine     │────▶│    detect     │────▶│    report     │     │    graph     │
│ runs a       │     │ validates    │     │ assembles the│◀────│ finds ranked │
│ Scenario's   │     │ each executed│     │ final report │     │ attack paths │
│ steps        │     │ step against │     │ (scorecard,  │     │ from an      │
│ (CampaignRun)│     │ telemetry    │     │ findings,    │     │ assumed-     │
└──────────────┘     │(DetectionSummary)   │ Navigator    │     │ breach       │
                      └──────────────┘     │ layer, IOCs) │     │ foothold     │
                                            └──────────────┘     └──────────────┘
```

- **engine** (`nexus.engine`): loads a declarative `Scenario` (YAML), orders
  steps by dependency, and executes each through a pluggable `Executor`
  (`nexus.engine.executors`) — Caldera (default), Sliver, Atomic Red Team,
  Impacket, or NetExec. `dry_run=True` replays a recorded transcript from
  `fixtures/campaigns/` instead of calling a live backend.

- **detect** (`nexus.detect`): the centerpiece. For every executed step, the
  **matcher** (`nexus.detect.matcher`) answers: was it logged, forwarded,
  matched by a Sigma rule, alerted on, and how long did detection take
  (MTTD)? Telemetry comes from a `Collector` (`nexus.detect.collectors`) —
  the bundled `FixtureCollector` by default, or live Wazuh/Elastic.

- **graph** (`nexus.graph`): BloodHound-style attack-path analysis. Starts
  from an **assumed-breach foothold** (never Domain Admin) and ranks paths
  to high-value targets using a cost function that weights both exploitation
  difficulty and detectability. Works against the bundled sample graph or a
  live Neo4j instance loaded from a real BloodHound collection.

- **report** (`nexus.report`): assembles everything into a `CampaignReport` —
  executive scorecard, ATT&CK Navigator coverage layer, execution timeline,
  attack-path diagrams, findings (including a dedicated gap list), IOCs, and
  remediation recommendations — rendered to HTML, PDF, Markdown, and JSON.

- **api** (`nexus.api`): a thin FastAPI layer over the same four modules,
  consumed by the Next.js dashboard in `live` mode.

## Models

All pipeline stages share Pydantic v2 models in `nexus.models`:

- `Scenario` / `ScenarioStep` / `CampaignRun` — the campaign definition and
  its execution record, including each step's `TelemetryExpectation` — the
  purple-team "contract" the detect stage checks against reality.
- `Detection` / `DetectionSummary` — the detect stage's verdicts.
- `GraphNode` / `GraphEdge` / `AttackPath` / `AttackGraphReport` — the graph
  stage's output.
- `CampaignReport` / `Finding` / `IOC` / `ScorecardRow` — the final report.

## Web dashboard

`web/` is a Next.js (App Router) app with a single abstraction point —
`web/lib/datasource/` — that switches between:

- **`live`**: fetches from the FastAPI control API (`NEXT_PUBLIC_NEXUS_MODE=live`).
- **`demo`**: fetches static JSON exported from the same fixtures the Python
  CLI uses (`NEXT_PUBLIC_NEXUS_MODE=demo`), enabling a fully static, free,
  always-on public deployment on Vercel with no backend at all.

Every dashboard component is written against the datasource interface, not
against either backend directly, so the UI is identical in both modes.

## Why Caldera is the default executor

Caldera's REST v2 API maps directly onto this project's `Scenario` model —
abilities and operations are already ATT&CK-native — making it the lowest-
friction default. Every executor is swappable per-step or globally; Sliver
trades that convenience for more realistic implant/C2 tradecraft, and
Atomic/Impacket/NetExec cover techniques that don't need a C2 channel at all.
