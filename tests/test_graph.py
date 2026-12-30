from nexus.graph.export import to_cytoscape_elements, to_summary_dict
from nexus.graph.pathfinder import analyze_from_fixture


def test_analyze_from_fixture_finds_a_foothold_and_paths():
    report = analyze_from_fixture()
    assert report.foothold
    assert len(report.paths) > 0
    assert len(report.high_value_targets) > 0


def test_paths_never_start_from_a_privileged_node():
    report = analyze_from_fixture()
    foothold_node = next(n for n in report.nodes if n.owned)
    assert foothold_node.highly_privileged is False
    for path in report.paths:
        assert path.nodes[0] == foothold_node.object_id


def test_paths_are_sorted_by_ascending_cost():
    report = analyze_from_fixture()
    costs = [p.total_cost for p in report.paths]
    assert costs == sorted(costs)


def test_remediations_reference_edges_present_in_paths():
    report = analyze_from_fixture()
    all_edge_keys = {
        (e.source, e.target, e.relationship) for path in report.paths for e in path.edges
    }
    for remediation in report.remediations:
        key = (remediation.edge.source, remediation.edge.target, remediation.edge.relationship)
        assert key in all_edge_keys
        assert remediation.paths_removed >= 1


def test_export_to_cytoscape_elements_shape():
    report = analyze_from_fixture()
    elements = to_cytoscape_elements(report)
    assert "nodes" in elements and "edges" in elements
    assert all("data" in n for n in elements["nodes"])
    assert all("source" in e["data"] and "target" in e["data"] for e in elements["edges"])


def test_export_to_summary_dict_shape():
    report = analyze_from_fixture()
    summary = to_summary_dict(report)
    assert summary["foothold"] == report.foothold
    assert summary["path_count"] == len(report.paths)
