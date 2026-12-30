from nexus.engine import list_scenario_ids, load_scenario, run_campaign
from nexus.models.scenario import StepStatus


def test_list_scenario_ids_includes_assumed_breach():
    ids = list_scenario_ids()
    assert "assumed_breach" in ids
    assert "adcs_esc" in ids


def test_load_scenario_assumed_breach():
    scenario = load_scenario("assumed_breach")
    assert scenario.scenario_id == "assumed_breach"
    assert len(scenario.steps) >= 15
    assert scenario.assumed_breach_host != ""
    # Never start from a privileged host/role.
    assert "dc" not in scenario.assumed_breach_host.split(".")[0].lower()


def test_ordered_steps_respects_dependencies():
    scenario = load_scenario("assumed_breach")
    ordered = scenario.ordered_steps()
    position = {s.step_id: i for i, s in enumerate(ordered)}
    for step in ordered:
        for dep in step.depends_on:
            assert position[dep] < position[step.step_id], f"{dep} must precede {step.step_id}"


def test_run_campaign_dry_run_replays_fixture():
    scenario = load_scenario("assumed_breach")
    run = run_campaign(scenario, dry_run=True)
    assert run.total_count == len(scenario.steps)
    statuses = {s.step_id: s.status for s in run.steps}
    # Every step except the one recorded as failing in the fixture should succeed.
    assert statuses["kerberoast"] == StepStatus.SUCCESS
    assert statuses["lateral-rdp"] == StepStatus.FAILED
    assert run.success_count == run.total_count - 1


def test_run_campaign_dry_run_is_deterministic_in_outcome():
    scenario = load_scenario("assumed_breach")
    run1 = run_campaign(scenario, dry_run=True)
    run2 = run_campaign(load_scenario("assumed_breach"), dry_run=True)
    assert [s.status for s in run1.steps] == [s.status for s in run2.steps]
