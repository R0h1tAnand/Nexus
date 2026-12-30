from nexus.detect.collectors.fixture import FixtureCollector
from nexus.detect.matcher import validate_campaign
from nexus.engine import load_scenario, run_campaign
from nexus.models.detection import DetectionVerdict


def _validated_summary():
    run = run_campaign(load_scenario("assumed_breach"), dry_run=True)
    events = FixtureCollector().fetch_events()
    return validate_campaign(run, events), run


def test_fixture_collector_loads_events():
    events = FixtureCollector().fetch_events()
    assert len(events) > 10
    assert all(e.host and e.source for e in events)


def test_validate_campaign_produces_one_detection_per_executed_step():
    summary, run = _validated_summary()
    executed_steps = [s for s in run.steps if s.status.value in ("success", "failed")]
    assert len(summary.detections) == len(executed_steps)


def test_kerberoasting_is_alerted_with_positive_mttd():
    summary, _ = _validated_summary()
    kerberoast = next(d for d in summary.detections if d.step_id == "kerberoast")
    assert kerberoast.verdict == DetectionVerdict.ALERTED
    assert kerberoast.mttd_seconds is not None
    assert kerberoast.mttd_seconds > 0


def test_rbcd_abuse_is_a_known_detection_gap():
    summary, _ = _validated_summary()
    rbcd = next(d for d in summary.detections if d.step_id == "rbcd-abuse")
    assert rbcd.verdict in (DetectionVerdict.MISSED, DetectionVerdict.LOGGED_ONLY)
    assert rbcd in summary.gaps


def test_coverage_pct_is_between_0_and_100():
    summary, _ = _validated_summary()
    assert 0.0 <= summary.coverage_pct <= 100.0


def test_gaps_only_contains_missed_or_logged_only():
    summary, _ = _validated_summary()
    for g in summary.gaps:
        assert g.verdict in (DetectionVerdict.MISSED, DetectionVerdict.LOGGED_ONLY)
