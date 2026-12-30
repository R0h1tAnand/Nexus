"""The detection-validation matcher — the centerpiece of NEXUS.

For every executed scenario step, answers the purple-team contract's six
questions:

  1. Was it logged at all?
  2. Was the relevant event forwarded to the SIEM?
  3. Did a detection rule (Sigma) match it?
  4. Was an alert actually generated?
  5. How long did detection take (MTTD)?
  6. Which stages went completely undetected (the gap list)?

Correlation key: (``target_host``, ``technique_id``) against the normalized
telemetry a Collector returns — events are enriched with a ``technique_id``
field (the same enrichment a real SIEM pipeline performs when a Sigma rule
or EDR detection tags ATT&CK metadata onto an event), so this matches how
real detection coverage is tracked without depending on fragile exact
timestamp alignment between a replayed campaign and recorded telemetry.
"""

from __future__ import annotations

from datetime import datetime, timedelta

from nexus.detect.sigma import get_rule
from nexus.models.detection import Detection, DetectionSummary, DetectionVerdict, TelemetryEvent
from nexus.models.scenario import CampaignRun, ScenarioStep, StepStatus


def _parse_ts(value: str | None) -> datetime | None:
    if not value:
        return None
    try:
        return datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return None


def _step_offset_seconds(step: ScenarioStep, run_started_at: datetime) -> float | None:
    if not step.started_at:
        return None
    return (step.started_at - run_started_at).total_seconds()


def _events_for_step(step: ScenarioStep, events: list[TelemetryEvent]) -> list[TelemetryEvent]:
    return [
        e
        for e in events
        if e.host.lower() == step.target_host.lower() and e.raw.get("technique_id") == step.technique_id
    ]


def match_step(step: ScenarioStep, events: list[TelemetryEvent], run_started_at: datetime | None = None) -> Detection:
    """Determine the detection verdict for a single executed step.

    ``run_started_at`` enables offset-based MTTD math for fixture-replayed
    campaigns (see ``TelemetryEvent.offset_seconds``); live campaigns can
    omit it and MTTD falls back to comparing real wall-clock timestamps.
    """
    from nexus.attack import get_technique

    technique = get_technique(step.technique_id)
    matched = _events_for_step(step, events)

    detection = Detection(
        step_id=step.step_id,
        technique_id=step.technique_id,
        technique_name=technique.name,
        tactic=step.tactic,
        host=step.target_host,
        executed_at=(step.started_at.isoformat() if step.started_at else ""),
        matched_events=matched,
        expected_sources=step.telemetry_expectation.event_sources,
    )

    if not matched:
        detection.verdict = DetectionVerdict.MISSED
        detection.missing_sources = step.telemetry_expectation.event_sources
        detection.notes = "No telemetry observed for this technique on this host."
        return detection

    any_forwarded = any(e.forwarded for e in matched)
    sigma_hits = sorted({rule_id for e in matched for rule_id in e.sigma_matches})
    alert_ids = sorted({a for e in matched for a in e.alert_ids})

    detection.matched_sigma_rules = sigma_hits
    detection.alert_ids = alert_ids

    if not any_forwarded:
        detection.verdict = DetectionVerdict.LOGGED_ONLY
        detection.notes = (
            "Event generated on the host but never reached the SIEM — a log-forwarding gap "
            "(check Windows Event Forwarding / Sysmon-to-SIEM pipeline for this host/event source)."
        )
    elif alert_ids:
        detection.verdict = DetectionVerdict.ALERTED
    elif sigma_hits:
        detection.verdict = DetectionVerdict.DETECTED
        detection.notes = "Sigma rule matched but did not escalate to an alert (check alerting thresholds)."
    else:
        detection.verdict = DetectionVerdict.FORWARDED
        detection.notes = "Event reached the SIEM but no detection rule fired for it — a detection-content gap."

    # MTTD only makes sense once a detection actually fired (DETECTED/ALERTED) —
    # a forwarded-but-unmatched or logged-only event was never "detected".
    detecting_events = [e for e in matched if e.sigma_matches] if sigma_hits else []
    if detecting_events:
        earliest = min(
            detecting_events,
            key=lambda e: e.offset_seconds if e.offset_seconds is not None else float("inf"),
        )
        step_offset = _step_offset_seconds(step, run_started_at) if run_started_at else None

        if earliest.offset_seconds is not None and step_offset is not None:
            detection.mttd_seconds = max(0.0, round(earliest.offset_seconds - step_offset, 1))
            detection.detected_at = (
                (run_started_at + timedelta(seconds=earliest.offset_seconds)).isoformat()
                if run_started_at
                else earliest.timestamp
            )
        elif earliest.timestamp:
            detection.detected_at = earliest.timestamp
            exec_ts = _parse_ts(detection.executed_at)
            det_ts = _parse_ts(earliest.timestamp)
            if exec_ts and det_ts:
                detection.mttd_seconds = max(0.0, round((det_ts - exec_ts).total_seconds(), 1))

    if sigma_hits:
        rules = [get_rule(rid) for rid in sigma_hits]
        rule_names = [rule.get("title", rid) for rid, rule in zip(sigma_hits, rules, strict=True) if rule is not None]
        if rule_names:
            detection.notes = f"Matched: {', '.join(rule_names)}. {detection.notes}".strip()

    return detection


def validate_campaign(run: CampaignRun, events: list[TelemetryEvent]) -> DetectionSummary:
    """Run the matcher across every executed step of a campaign."""
    summary = DetectionSummary(run_id=run.run_id)
    for step in run.steps:
        if step.status not in (StepStatus.SUCCESS, StepStatus.FAILED):
            continue  # skipped steps never generated activity to detect
        summary.detections.append(match_step(step, events, run_started_at=run.started_at))
    return summary
