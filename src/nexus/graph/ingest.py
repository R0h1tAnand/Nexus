"""BloodHound CE JSON ingestion.

Parses SharpHound/BloodHound CE collection JSON (users.json, computers.json,
groups.json, domains.json, gpos.json, ...) into the lightweight
``GraphNode``/``GraphEdge`` models this project uses, and optionally loads
them into Neo4j for Cypher-based analysis. A bundled sample graph
(``fixtures/graph/sample_bloodhound.json`` — already in NEXUS's own node/edge
shape, since re-deriving it from raw SharpHound collection JSON on every
load would just be extra indirection for a fixture) lets ``graph.pathfinder``
run fully offline.
"""

from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path

from nexus.config import FIXTURES_DIR
from nexus.models.graph import GraphEdge, GraphNode

SAMPLE_GRAPH_PATH = FIXTURES_DIR / "graph" / "sample_bloodhound.json"


@lru_cache
def load_sample_graph() -> tuple[list[GraphNode], list[GraphEdge]]:
    """Load the bundled sample attack graph (offline, no Neo4j required)."""
    if not SAMPLE_GRAPH_PATH.exists():
        return [], []
    data = json.loads(SAMPLE_GRAPH_PATH.read_text())
    nodes = [GraphNode(**n) for n in data.get("nodes", [])]
    edges = [GraphEdge(**e) for e in data.get("edges", [])]
    return nodes, edges


def load_into_neo4j(nodes: list[GraphNode], edges: list[GraphEdge], uri: str, user: str, password: str) -> None:
    """Load a parsed graph into Neo4j for ad-hoc Cypher exploration
    (``graph.queries`` ships curated Cypher for this). Optional — the
    pathfinder itself operates on the in-memory node/edge lists and does not
    require a running Neo4j instance.
    """
    from neo4j import GraphDatabase

    driver = GraphDatabase.driver(uri, auth=(user, password))
    try:
        with driver.session() as session:
            session.run("MATCH (n) DETACH DELETE n")
            for node in nodes:
                session.run(
                    "MERGE (n:NexusNode {object_id: $object_id}) "
                    "SET n.kind=$kind, n.display_name=$display_name, n.owned=$owned, "
                    "n.highly_privileged=$highly_privileged",
                    object_id=node.object_id,
                    kind=node.kind,
                    display_name=node.display_name,
                    owned=node.owned,
                    highly_privileged=node.highly_privileged,
                )
            for edge in edges:
                session.run(
                    "MATCH (a:NexusNode {object_id: $src}), (b:NexusNode {object_id: $dst}) "
                    "MERGE (a)-[r:ABUSES {relationship: $rel}]->(b) "
                    "SET r.technique_id=$technique_id, r.cost=$cost, r.detectability=$detectability",
                    src=edge.source,
                    dst=edge.target,
                    rel=edge.relationship,
                    technique_id=edge.technique_id,
                    cost=edge.cost,
                    detectability=edge.detectability,
                )
    finally:
        driver.close()


def parse_raw_sharphound(collection_dir: Path) -> tuple[list[GraphNode], list[GraphEdge]]:
    """Parse a real raw SharpHound/BloodHound CE collection export directory
    (users.json, computers.json, groups.json, ...) into NEXUS's graph models.

    This is the path used against a live lab's real BloodHound collection;
    the bundled fixture graph takes the simpler pre-shaped path above.
    """
    nodes: list[GraphNode] = []
    edges: list[GraphEdge] = []

    def _add_nodes(filename: str, kind: str, name_key: str = "name") -> None:
        path = collection_dir / filename
        if not path.exists():
            return
        payload = json.loads(path.read_text())
        for obj in payload.get("data", []):
            props = obj.get("Properties", {})
            object_id = obj.get("ObjectIdentifier", props.get(name_key, ""))
            nodes.append(
                GraphNode(
                    object_id=object_id,
                    label=kind,
                    kind=kind,
                    display_name=props.get(name_key, object_id),
                    properties=props,
                    highly_privileged=props.get("admincount", False) is True,
                )
            )
            for ace in obj.get("Aces", []):
                edges.append(
                    GraphEdge(
                        source=ace.get("PrincipalSID", ""),
                        target=object_id,
                        relationship=ace.get("RightName", "ACE"),
                    )
                )

    _add_nodes("users.json", "User")
    _add_nodes("computers.json", "Computer")
    _add_nodes("groups.json", "Group")
    _add_nodes("gpos.json", "GPO")
    _add_nodes("domains.json", "Domain")
    return nodes, edges
