"""Export an AttackGraphReport to the JSON shapes consumed by the Next.js
dashboard's graph canvas (Cytoscape.js / React Flow elements) and by the
reporting engine's attack-path diagrams.
"""

from __future__ import annotations

from nexus.models.graph import AttackGraphReport


def to_cytoscape_elements(report: AttackGraphReport) -> dict:
    """Cytoscape.js elements JSON: {nodes: [...], edges: [...]}."""
    path_node_ids = {nid for path in report.paths for nid in path.nodes}
    path_edge_keys = {
        (e.source, e.target, e.relationship) for path in report.paths for e in path.edges
    }

    nodes = [
        {
            "data": {
                "id": n.object_id,
                "label": n.display_name,
                "kind": n.kind,
                "highlyPrivileged": n.highly_privileged,
                "owned": n.owned,
                "onAttackPath": n.object_id in path_node_ids,
            }
        }
        for n in report.nodes
    ]
    edges = [
        {
            "data": {
                "id": f"{e.source}__{e.relationship}__{e.target}",
                "source": e.source,
                "target": e.target,
                "label": e.relationship,
                "techniqueId": e.technique_id,
                "cost": e.cost,
                "detectability": e.detectability,
                "onAttackPath": (e.source, e.target, e.relationship) in path_edge_keys,
            }
        }
        for e in report.edges
    ]
    return {"nodes": nodes, "edges": edges}


def to_summary_dict(report: AttackGraphReport) -> dict:
    """Compact JSON for the Reports view / CampaignReport.attack_paths."""
    return {
        "foothold": report.foothold,
        "high_value_targets": report.high_value_targets,
        "path_count": len(report.paths),
        "paths": [
            {
                "path_id": p.path_id,
                "nodes": p.nodes,
                "length": p.length,
                "total_cost": p.total_cost,
                "techniques": p.techniques,
            }
            for p in report.paths
        ],
        "remediations": [
            {
                "recommendation": r.recommendation,
                "paths_removed": r.paths_removed,
                "relationship": r.edge.relationship,
            }
            for r in report.remediations
        ],
    }
