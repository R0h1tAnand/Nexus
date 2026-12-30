"""Assumed-breach attack-path analysis over the in-memory graph model.

Starts from a **low-privileged foothold** (never Domain Admin) and finds
ranked paths to high-value targets using a cost function that weights both
exploitation difficulty and detectability — so the "easiest" path is not
necessarily the shortest one, mirroring how an operator actually chooses a
path. Also ranks which single edge removal collapses the most paths, for
the remediation-recommendation report section.
"""

from __future__ import annotations

import heapq
import itertools
from collections import defaultdict

from nexus.graph.ingest import load_sample_graph
from nexus.models.graph import (
    AttackGraphReport,
    AttackPath,
    GraphEdge,
    GraphNode,
    RemediationSuggestion,
)


def _build_adjacency(edges: list[GraphEdge]) -> dict[str, list[GraphEdge]]:
    adjacency: dict[str, list[GraphEdge]] = defaultdict(list)
    for edge in edges:
        adjacency[edge.source].append(edge)
    return adjacency


def _edge_weight(edge: GraphEdge) -> float:
    """Lower weight = an operator would prefer this edge: cheap AND quiet.

    Detectability in [0,1] (0 = silent) is folded in multiplicatively so a
    high-cost-but-silent edge can still beat a cheap-but-loud one, matching
    how a real operator trades off effort against detection risk.
    """
    return edge.cost * (1.0 + edge.detectability)


def find_paths_from_foothold(
    foothold_id: str,
    nodes: list[GraphNode],
    edges: list[GraphEdge],
    max_paths: int = 10,
    max_depth: int = 6,
) -> list[AttackPath]:
    """Enumerate ranked paths from the foothold to every highly-privileged
    node, using a weighted shortest-path search (Dijkstra-style, allowing
    revisits up to max_depth so multiple distinct routes are surfaced).
    """
    adjacency = _build_adjacency(edges)
    node_by_id = {n.object_id: n for n in nodes}
    targets = {n.object_id for n in nodes if n.highly_privileged and n.object_id != foothold_id}

    paths: list[AttackPath] = []
    # Priority queue of (cumulative_cost, insertion_order, path_nodes, path_edges).
    # insertion_order breaks ties on equal cost so heapq never has to compare
    # GraphEdge objects (which aren't orderable).
    counter = itertools.count()
    heap: list[tuple[float, int, list[str], list[GraphEdge]]] = [(0.0, next(counter), [foothold_id], [])]
    seen_path_signatures: set[tuple[str, ...]] = set()

    while heap and len(paths) < max_paths * 3:
        cost, _, path_nodes, path_edges = heapq.heappop(heap)
        current = path_nodes[-1]

        if current in targets and len(path_nodes) > 1:
            signature = tuple(path_nodes)
            if signature not in seen_path_signatures:
                seen_path_signatures.add(signature)
                paths.append(
                    AttackPath(
                        path_id=f"path-{len(paths) + 1}",
                        nodes=path_nodes,
                        edges=path_edges,
                        total_cost=round(cost, 2),
                        techniques=sorted({e.technique_id for e in path_edges if e.technique_id}),
                    )
                )
            continue

        if len(path_nodes) > max_depth:
            continue

        for edge in adjacency.get(current, []):
            if edge.target in path_nodes:  # avoid cycles within a single path
                continue
            heapq.heappush(
                heap,
                (
                    cost + _edge_weight(edge),
                    next(counter),
                    [*path_nodes, edge.target],
                    [*path_edges, edge],
                ),
            )

    paths.sort(key=lambda p: p.total_cost)
    return paths[:max_paths]


def suggest_remediations(paths: list[AttackPath], top_n: int = 5) -> list[RemediationSuggestion]:
    """Rank edges by how many discovered paths they appear in — cutting the
    highest-count edge collapses the most routes to privilege for the least
    remediation effort.
    """
    edge_path_count: dict[tuple[str, str, str], int] = defaultdict(int)
    edge_lookup: dict[tuple[str, str, str], GraphEdge] = {}

    for path in paths:
        for edge in path.edges:
            key = (edge.source, edge.target, edge.relationship)
            edge_path_count[key] += 1
            edge_lookup[key] = edge

    ranked = sorted(edge_path_count.items(), key=lambda kv: kv[1], reverse=True)
    suggestions: list[RemediationSuggestion] = []
    for key, count in ranked[:top_n]:
        edge = edge_lookup[key]
        suggestions.append(
            RemediationSuggestion(
                edge=edge,
                paths_removed=count,
                recommendation=(
                    f"Remove/restrict '{edge.relationship}' from {edge.source} to {edge.target} "
                    f"— present in {count} of {len(paths)} discovered attack path(s)."
                ),
            )
        )
    return suggestions


def analyze_from_fixture(max_paths: int = 10) -> AttackGraphReport:
    """The no-Neo4j-required entrypoint: run the full assumed-breach analysis
    against the bundled sample BloodHound-derived graph.
    """
    nodes, edges = load_sample_graph()
    foothold = next((n for n in nodes if n.owned), None)
    if foothold is None:
        raise ValueError("Sample graph has no node marked owned=true as the assumed-breach foothold.")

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
