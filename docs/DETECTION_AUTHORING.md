# Authoring Detection Content

This covers the two things that determine whether `nexus detect validate`
reports a step as `missed`, `logged_only`, `forwarded`, `detected`, or
`alerted`: Sigma rules, and the telemetry (fixture or live) they're matched
against.

## How the verdict is actually computed

`detect/matcher.py::match_step()` never looks at a scenario's
`telemetry_expectation` to decide the verdict — that block is documentation
of intent (see [SCENARIO_AUTHORING.md](SCENARIO_AUTHORING.md)). The real
inputs are the `TelemetryEvent`s a `Collector` returns:

```
TelemetryEvent(
    source="security", event_id="4769", host="ws01.corp.nexuslab.local",
    timestamp="2026-11-02T14:03:20Z",
    raw={"technique_id": "T1558.003", ...},   # technique_id is required here
    forwarded=True,
    sigma_matches=["win_kerberoasting_rc4_tgs"],
    alert_ids=["alert-4471"],
    offset_seconds=42.0,   # fixture-replay only, see below
)
```

Correlation key is `(host, technique_id)` — `host` must equal the
scenario step's `target_host` exactly (case-insensitive) and
`raw["technique_id"]` must equal the step's `technique_id`. There is no
timestamp-window matching; this is deliberate, since fixture-replayed
campaigns run at "now + offset" while real telemetry has its own clock.

Verdict ladder, cheapest explanation first:

| Verdict | Condition |
|---|---|
| `missed` | No event at all for `(host, technique_id)`. |
| `logged_only` | An event exists but none has `forwarded=True`. |
| `forwarded` | At least one forwarded event, but none has `sigma_matches`. |
| `detected` | A forwarded event has `sigma_matches` but no `alert_ids`. |
| `alerted` | A forwarded event has both `sigma_matches` and `alert_ids`. |

MTTD (`mttd_seconds`) is computed only from events that actually have
`sigma_matches` — a forwarded-but-unmatched event was never "detected", so
it can't anchor a detection time. In fixture mode it's
`earliest_matching_event.offset_seconds - step.started_at_offset`; in live
mode (no `offset_seconds` on the event) it falls back to diffing real
ISO timestamps.

## Writing a Sigma rule

Rules live in `fixtures/sigma_rules/*.yml` as **multi-document** YAML
(`---`-separated), loaded by `detect/sigma.py::load_rules()`. Standard
Sigma shape:

```yaml
title: Kerberoasting - RC4 TGS Request for Service Account
id: win_kerberoasting_rc4_tgs          # this is the rule_id used everywhere else
status: stable
description: One sentence on what this catches and why it matters.
references:
    - https://attack.mitre.org/techniques/T1558/003/
author: NEXUS
date: 2026/01/15
tags:
    - attack.credential-access
    - attack.t1558.003                  # <-- this is how the rule maps to a technique
logsource:
    product: windows
    service: security
detection:
    selection:
        EventID: 4769
        TicketEncryptionType: '0x17'
        ServiceName|endswith: 'Svc'
    filter:
        ServiceName|endswith: '$'
    condition: selection and not filter
level: high
```

The `attack.tNNNN` / `attack.tNNNN.NNN` tag is parsed by
`sigma.py::_tag_to_technique_id()` (regex `attack\.t(\d{4})(?:\.(\d{3}))?`)
and indexed by `technique_to_rule_ids()`. A rule with no `attack.*` tag is
loaded but never surfaces in technique-coverage lookups — always tag one.

`id` is the `rule_id` referenced by `TelemetryEvent.sigma_matches`,
`Detection.matched_sigma_rules`, and a scenario step's
`telemetry_expectation.sigma_rule_ids`. Keep it unique across every file in
`fixtures/sigma_rules/`.

If the optional `[sigma]` extra (`pySigma` + backends) is installed,
`sigma.py::convert_rule_to_query()` can convert the rule to a real backend
query (Elasticsearch Lucene / OpenSearch) for actually deploying it — the
loader itself only needs PyYAML, so the detection pipeline works without
that extra.

## Producing matching telemetry (fixture mode)

For a rule to actually fire in the bundled demo, add or edit an entry in
`fixtures/telemetry/events.json` so that:

1. `host` matches the scenario step's `target_host` exactly.
2. `raw.technique_id` matches the step's `technique_id`.
3. `forwarded: true`.
4. `sigma_matches` includes the rule's `id`.
5. `offset_seconds` is close to (ideally slightly after) the step's
   recorded `offset_seconds` in `fixtures/campaigns/<scenario_id>.json`, so
   the MTTD math produces a small, plausible number.
6. Add `alert_ids: ["..."]` only if this should show as `alerted` rather
   than `detected` — i.e. only if your lab's alerting thresholds would
   actually escalate this rule.

To deliberately model a **detection gap** (the most interesting part of the
report), do one of:
- Emit no event at all for that `(host, technique_id)` → `missed`.
- Emit an event with `forwarded: false` → `logged_only` (a log-forwarding
  pipeline gap — e.g. Sysmon fires locally but WEF/the SIEM agent doesn't
  ship it).
- Emit a `forwarded: true` event with `sigma_matches: []` → `forwarded`
  (a detection-content gap — the SIEM has the data, nobody wrote the rule).

Use `raw._logged_on` (a free-form note, not read by the matcher) when the
event is genuinely generated on a different host than `target_host` — e.g.
Kerberos events are generated on the DC, but a SIEM pipeline that enriches
with the requesting workstation's address is what the step's `target_host`
represents; document that enrichment assumption there rather than silently
mismatching hosts.

## Live mode

`WazuhCollector` / `ElasticCollector` (`detect/collectors/{wazuh,elastic}.py`)
query a real deployment and normalize its alerts/events into the same
`TelemetryEvent` shape — no `offset_seconds`, real `timestamp`s instead.
Point `nexus detect validate --live` at one by setting
`detect.default_siem: wazuh|elastic` in `nexus.yml` and the corresponding
`detect.wazuh.*` / `detect.elastic.*` endpoint + credentials (via env vars,
never committed). The matcher logic is identical in both modes — only the
collector and the MTTD time-source differ.

## Checklist for a new detection

1. Write the Sigma rule in `fixtures/sigma_rules/` with a unique `id` and
   an `attack.tNNNN[.NNN]` tag.
2. Add/update the scenario step's `telemetry_expectation.sigma_rule_ids`
   to document the intent.
3. Add a matching (or deliberately non-matching) event to
   `fixtures/telemetry/events.json`.
4. `nexus detect validate --scenario <id>` and confirm the verdict matches
   what you intended.
5. Add an assertion to `tests/test_detect.py` pinning that verdict so a
   future fixture edit can't silently regress it.
6. `python scripts/export_web_fixtures.py` to refresh the dashboard's demo
   data if the change affects `detect_validate.json` / `report_latest.json`.
