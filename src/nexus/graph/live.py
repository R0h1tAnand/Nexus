"""Live Neo4j analysis path: loads the graph a real BloodHound collection
was ingested into (via ``graph.ingest.load_into_neo4j``) back into the same
``GraphNode``/``GraphEdge`` models the fixture path uses, so
``graph.pathfinder`` runs identically against either source.
"""

from __future__ import annotations

from nexus.config import Neo4jSettings
from nexus.models.graph import AttackGraphReport, GraphEdge, GraphNode


def load_from_neo4j(settings: Neo4jSettings) -> tuple[list[GraphNode], list[GraphEdge]]:
    from neo4j import GraphDatabase

    driver = GraphDatabase.driver(settings.uri, auth=(settings.user, settings.password))
    nodes: list[GraphNode] = []
    edges: list[GraphEdge] = []
    try:
        with driver.session(database=settings.database) as session:
            for record in session.run(
                "MATCH (n:NexusNode) RETURN n.object_id AS object_id, n.kind AS kind, "
                "n.display_name AS display_name, n.owned AS owned, n.highly_privileged AS highly_privileged"
            ):
                nodes.append(
                    GraphNode(
                        object_id=record["object_id"],
                        label=record["kind"] or "Unknown",
                        kind=record["kind"] or "Unknown",
                        display_name=record["display_name"] or record["object_id"],
                        owned=bool(record["owned"]),
                        highly_privileged=bool(record["highly_privileged"]),
                    )
                )
            for record in session.run(
                "MATCH (a:NexusNode)-[r:ABUSES]->(b:NexusNode) RETURN a.object_id AS source, "
                "b.object_id AS target, r.relationship AS relationship, r.technique_id AS technique_id, "
                "r.cost AS cost, r.detectability AS detectability"
            ):
                edges.append(
                    GraphEdge(
                        source=record["source"],
                        target=record["target"],
                        relationship=record["relationship"] or "ABUSES",
                        technique_id=record["technique_id"],
                        cost=float(record["cost"] or 1.0),
                        detectability=float(record["detectability"] or 0.5),
                    )
                )
    finally:
        driver.close()
    return nodes, edges


def analyze_live(settings: Neo4jSettings, max_paths: int = 10) -> AttackGraphReport:
    """The live-Neo4j counterpart to ``pathfinder.analyze_from_fixture`` —
    same ranking/remediation logic, sourced from a real BloodHound dataset
    instead of the bundled sample graph.
    """
    from nexus.graph.pathfinder import find_paths_from_foothold, suggest_remediations

    nodes, edges = load_from_neo4j(settings)
    foothold = next((n for n in nodes if n.owned), None)
    if foothold is None:
        raise ValueError(
            "No node is marked owned=true in the live Neo4j graph. Mark the assumed-breach "
            "foothold with `MATCH (n {object_id: '<sid>'}) SET n.owned = true` before analyzing."
        )

    paths = find_paths_from_foothold(foothold.object_id, nodes, edges, max_paths=max_paths)
    remediations = suggest_remediations(paths)
    high_value_targets = sorted({n.display_name for n in nodes if n.highly_privileged})

    return AttackGraphReport(
        foothold=foothold.display_name,
        high_value_targets=high_value_targets,
        nodes=nodes,
        edges=edges,
        paths=paths,
        remediations=remediations,
    )
