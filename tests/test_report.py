from nexus.detect.collectors.fixture import FixtureCollector
from nexus.detect.matcher import validate_campaign
from nexus.engine import load_scenario, run_campaign
from nexus.graph.pathfinder import analyze_from_fixture
from nexus.report import build_report, render_html, render_markdown


def _build_sample_report():
    run = run_campaign(load_scenario("assumed_breach"), dry_run=True)
    events = FixtureCollector().fetch_events()
    summary = validate_campaign(run, events)
    graph_report = analyze_from_fixture()
    return build_report(run, summary, graph_report)


def test_build_report_has_scorecard_and_coverage():
    report = _build_sample_report()
    assert len(report.scorecard) == 8
    assert 0.0 <= report.attack_coverage_pct <= 100.0
    assert 0.0 <= report.detection_coverage_pct <= 100.0


def test_build_report_gap_findings_match_detection_gaps():
    report = _build_sample_report()
    assert len(report.gap_findings) > 0
    for finding in report.gap_findings:
        assert finding.severity in ("high", "medium")


def test_navigator_layer_has_one_entry_per_technique_execution():
    report = _build_sample_report()
    assert "techniques" in report.navigator_layer
    assert len(report.navigator_layer["techniques"]) == len(report.timeline)


def test_render_html_contains_key_sections():
    report = _build_sample_report()
    html = render_html(report)
    assert "Executive Scorecard" in html
    assert "Detection gaps" not in html or "Findings" in html
    assert report.scenario_name in html


def test_render_markdown_contains_scorecard_table():
    report = _build_sample_report()
    md = render_markdown(report)
    assert "Executive Scorecard" in md
    assert "Attack Execution Timeline" in md
