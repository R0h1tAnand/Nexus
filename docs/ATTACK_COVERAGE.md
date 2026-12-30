# ATT&CK Technique Coverage

Techniques exercised by the bundled scenarios (`src/nexus/engine/scenarios/`),
with the executor backend and detection content that covers each one. This
matrix is also exported as a MITRE ATT&CK Navigator layer by every generated
report (`report.navigator_layer`).

## `assumed_breach` — Foothold to Domain Admin

| Technique | Name | Tactic | Executor | Sigma rule(s) |
|---|---|---|---|---|
| T1087.002 | Account Discovery: Domain Account | Discovery | Caldera | `win_ad_user_enum_net_commands` |
| T1018 | Remote System Discovery | Discovery | NetExec | `net_smb_enum_sweep` |
| T1482 | Domain Trust Discovery | Discovery | Caldera | `win_ad_trust_enum` |
| T1558.003 | Kerberoasting | Credential Access | Impacket | `win_kerberoasting_rc4_tgs` |
| T1558.004 | AS-REP Roasting | Credential Access | Impacket | `win_asrep_roasting_no_preauth` |
| T1003.006 | OS Credential Dumping: DCSync | Credential Access | Caldera | `win_dcsync_replication_request` |
| T1550.002 | Pass the Hash | Lateral Movement | Impacket | `win_pth_logon_type3_admin` |
| T1550.003 | Pass the Ticket | Lateral Movement | Impacket | `win_ptt_anomalous_tgs` |
| T1021.002 | Remote Services: SMB/Admin Shares | Lateral Movement | NetExec | `win_smb_admin_share_access` |
| T1021.006 | Remote Services: WinRM | Lateral Movement | NetExec | `win_winrm_remote_powershell` |
| T1047 | Windows Management Instrumentation | Execution | Impacket | `win_wmi_remote_process_create` |
| T1021.001 | Remote Services: RDP | Lateral Movement | Caldera | `win_rdp_logon_type10` |
| T1021.003 | Remote Services: DCOM | Lateral Movement | Impacket | `win_dcom_mmc_lateral_movement` |
| T1098 | Account Manipulation (RBCD abuse) | Persistence | Impacket | `win_rbcd_msds_allowedtoactonbehalf_write` |
| T1053.005 | Scheduled Task/Job | Persistence | NetExec | `win_scheduled_task_created_remote` |
| T1005 | Data from Local System | Collection | NetExec | `win_mass_file_access_fileshare` |
| T1041 | Exfiltration Over C2 Channel | Exfiltration | Caldera | `net_c2_beacon_exfil_pattern` |

## `adcs_esc` — ADCS Misconfiguration to Domain Compromise (ESC1)

| Technique | Name | Tactic | Executor | Sigma rule(s) |
|---|---|---|---|---|
| T1649 | Steal/Forge Authentication Certificates | Credential Access | Caldera | `win_adcs_template_enum` |
| T1649 | Steal/Forge Authentication Certificates (ESC1 request) | Privilege Escalation | Impacket | `win_adcs_esc1_san_mismatch` |
| T1550.003 | Use Alternate Authentication Material (PKINIT) | Defense Evasion | Impacket | `win_pkinit_certificate_logon_anomaly` |

## Sample run detection-coverage result

From the bundled fixture telemetry (`fixtures/telemetry/events.json`) — illustrative, not a claim about any real environment:

- **Attack coverage:** 16/17 steps succeeded (RDP lateral movement blocked by policy)
- **Detection coverage:** 8/17 techniques detected or alerted (47%)
- **Mean MTTD:** ~25s (detected/alerted techniques only)
- **Detection gaps:** domain-trust enumeration (T1482), Pass-the-Ticket (T1550.003),
  WMI lateral movement (T1047), DCOM lateral movement (T1021.003), RBCD abuse (T1098)
  — all logged on-host but never forwarded to the SIEM.

## Adding a new technique

1. Add a step to a scenario YAML (`src/nexus/engine/scenarios/*.yml`) with its
   `technique_id`, `executor`, and `telemetry_expectation`.
2. If the technique is new to the bundled offline set, add it to
   `fixtures/attack/techniques.json`.
3. Author a Sigma rule in `fixtures/sigma_rules/` tagged with the matching
   `attack.tNNNN` tag.
4. Add a recorded telemetry event in `fixtures/telemetry/events.json` (set
   `forwarded`/`sigma_matches`/`alert_ids` to tell the detection story you
   want — a clean detection, a forwarding gap, or a full miss).
5. Add the step's recorded transcript entry to
   `fixtures/campaigns/<scenario_id>.json` so `--dry-run` can replay it.
