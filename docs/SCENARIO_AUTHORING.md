# Authoring a Scenario

A scenario is a declarative YAML file under `src/nexus/engine/scenarios/`. It
describes an ATT&CK-mapped campaign as an ordered (dependency-graphed) set of
steps, each naming the executor that will run it and — critically — the
telemetry a well-instrumented environment *should* produce. That expectation
is what `nexus detect validate` checks the real/fixture telemetry against; a
scenario with no `telemetry_expectation` fields is a red-team script, not a
purple-team one.

## File shape

```yaml
scenario_id: my_scenario          # matches the filename (my_scenario.yml)
name: My Scenario
description: One or two sentences on the narrative.
assumed_breach_host: ws01.corp.nexuslab.local   # the low-priv foothold

steps:
  - step_id: discover-domain-accounts
    name: Enumerate domain accounts
    technique_id: T1087.002        # MITRE ATT&CK technique (sub-technique ok)
    tactic: discovery
    executor: netexec              # caldera | sliver | atomic | impacket | netexec
    target_host: ws01.corp.nexuslab.local
    command: "nxc ldap {{dc_ip}} -u {{username}} -p {{password}} --users"
    depends_on: []
    telemetry_expectation:
      event_sources: ["security:4662", "sysmon:1"]
      sigma_rule_ids: [win_ad_user_enum_net_commands]
      notes: "LDAP enumeration via a workstation-launched tool."

  - step_id: kerberoast
    name: Kerberoast SPN accounts
    technique_id: T1558.003
    tactic: credential-access
    executor: impacket
    target_host: ws01.corp.nexuslab.local
    command: "impacket-GetUserSPNs {{domain}}/{{username}}:{{password}} -dc-ip {{dc_ip}} -request"
    depends_on: [discover-domain-accounts]
    telemetry_expectation:
      event_sources: ["security:4769"]
      sigma_rule_ids: [win_kerberoasting_rc4_tgs]
```

Either `ability_ref` (a Caldera ability UUID, for `executor: caldera`) or
`command` (a templated shell/PowerShell string, for the subprocess-based
executors) is required — not both. `{{placeholder}}` tokens in `command` are
filled from `step.inputs` (a free-form `dict[str, str]`) at execution time;
see `engine/executors/base.py::Executor.execute` for the substitution.

## Fields reference

| Field | Required | Notes |
|---|---|---|
| `step_id` | yes | Unique within the scenario; referenced by `depends_on`. |
| `name` | yes | Human-readable, shown in CLI tables and the web timeline. |
| `technique_id` | yes | Must resolve via `attack.loader.get_technique()` — bundled techniques live in `fixtures/attack/techniques.json`; add new ones there if missing (see [ATTACK_COVERAGE.md](ATTACK_COVERAGE.md)). |
| `tactic` | yes | One ATT&CK tactic slug (`discovery`, `credential-access`, `lateral-movement`, …). |
| `executor` | yes | Which adapter runs the step; see `ExecutorKind` in `models/scenario.py`. |
| `target_host` | yes | Must exactly match the `host` field of the telemetry events that are expected to cover this step — the detection matcher correlates on `(host, technique_id)`, not on timestamps. |
| `ability_ref` / `command` | one of | Caldera ability UUID vs. templated command. |
| `inputs` | no | Dict used to fill `{{placeholder}}` tokens in `command`. |
| `depends_on` | no | List of `step_id`s that must succeed first; `ordered_steps()` topologically sorts on this, and `runner.run_campaign` skips a step if any dependency failed. |
| `telemetry_expectation` | strongly recommended | See below. |

## `telemetry_expectation` — the purple-team contract

```yaml
telemetry_expectation:
  event_sources: ["security:4769", "sysmon:1"]   # host-level sources that should capture this
  sigma_rule_ids: [win_kerberoasting_rc4_tgs]     # rule_id(s) from fixtures/sigma_rules/
  expected_log_fields: {}                          # optional: field -> expected-value hints
  notes: "Free text: why this should/shouldn't be caught, known gaps, etc."
```

This is a *prediction*, independent of the actual run. `detect/matcher.py`
scores verdicts purely from observed telemetry (it does not read this block
to decide MISSED/DETECTED/ALERTED); `sigma_rule_ids` here is documentation
of intent, cross-checked against `detect.sigma.technique_to_rule_ids()`'s
actual tag-derived mapping for the same `technique_id`. Use `notes` to
record *why* a gap is expected or surprising — e.g. "WMI lateral movement is
intentionally excluded from the Sysmon pipe-event forwarding filter in this
lab, to demonstrate a realistic blind spot" (see
`defensive-stack/templates/sysmon-config.xml.j2`).

## Dry-run fixtures (for the offline/demo path)

For a scenario to run with `--dry-run` (the default, and the only mode the
public web demo uses), add a matching transcript at
`fixtures/campaigns/<scenario_id>.json`:

```json
{
  "step_id": "kerberoast",
  "offset_seconds": 42.0,
  "duration_seconds": 3.5,
  "success": true,
  "stdout": "...recorded sample output...",
  "error": null
}
```

`runner._replay_step_from_fixture()` looks up each step by `step_id` in this
file; a step with no matching entry falls back to `executor.dry_run(step)`
(a synthetic, clearly-labeled stub result). `offset_seconds` is relative to
the run start and is what makes MTTD calculations reproducible in fixture
mode — keep it consistent with the `offset_seconds` values in
`fixtures/telemetry/events.json` for any step you expect to be detected.

## Adding the scenario everywhere it needs to appear

1. `src/nexus/engine/scenarios/<id>.yml` — the scenario itself.
2. `fixtures/campaigns/<id>.json` — the dry-run transcript (all steps).
3. `fixtures/telemetry/events.json` — telemetry events for the steps you want
   detected, forwarded, or deliberately missed; `host` must match each
   step's `target_host` exactly.
4. New `technique_id`s not already in `fixtures/attack/techniques.json` —
   add an entry there (id, name, tactic, url).
5. New Sigma rules referenced in `expected_sigma_rules` — add them under
   `fixtures/sigma_rules/` (see [DETECTION_AUTHORING.md](DETECTION_AUTHORING.md)).
6. Run `nexus campaign run --scenario <id> --dry-run` and
   `nexus detect validate --scenario <id>` to sanity-check the new steps
   produce the verdicts you expect, then add scenario-specific assertions to
   `tests/test_engine.py` / `tests/test_detect.py`.
7. `python scripts/export_web_fixtures.py` to refresh `web/public/fixtures/`
   if the new scenario should be reachable from the dashboard.
