"""Curated Cypher query library for BloodHound-style attack-path analysis
against a live Neo4j instance (loaded via ``graph.ingest.load_into_neo4j``).

Each query targets one class of AD weakness called out in the project
spec. These run against the ``NexusNode``/``ABUSES`` schema that
``graph.ingest`` writes. For the fixture-backed, no-Neo4j-required path,
``graph.pathfinder`` implements equivalent logic directly over the in-memory
sample graph — the two are kept in 1:1 conceptual correspondence so a user
can move from the fixture demo to a live BloodHound dataset without
relearning the analysis.
"""

from __future__ import annotations

PRIVILEGED_ACCOUNT_RELATIONSHIPS = """
MATCH (u:NexusNode {kind: 'User'})-[r:ABUSES*1..3]->(g:NexusNode)
WHERE g.highly_privileged = true
RETURN u.display_name AS user, g.display_name AS privileged_target,
       [rel IN r | rel.relationship] AS path_relationships
ORDER BY length(r) ASC
"""

DOMAIN_TRUST_RELATIONSHIPS = """
MATCH (d1:NexusNode {kind: 'Domain'})-[r:ABUSES]->(d2:NexusNode {kind: 'Domain'})
RETURN d1.display_name AS source_domain, r.relationship AS trust_type, d2.display_name AS target_domain
"""

ACL_MISCONFIGURATIONS = """
MATCH (principal:NexusNode)-[r:ABUSES]->(target:NexusNode)
WHERE r.relationship IN ['GenericAll', 'GenericWrite', 'WriteDacl', 'WriteOwner', 'Owns']
RETURN principal.display_name AS principal, r.relationship AS acl_right, target.display_name AS target
ORDER BY target.highly_privileged DESC
"""

DELEGATION_WEAKNESSES = """
MATCH (principal:NexusNode)-[r:ABUSES]->(target:NexusNode)
WHERE r.relationship IN ['AllowedToDelegate', 'AllowedToAct', 'TrustedForDelegation']
RETURN principal.display_name AS principal, r.relationship AS delegation_type, target.display_name AS target
"""

SERVICE_ACCOUNT_EXPOSURE = """
MATCH (u:NexusNode {kind: 'User'})
WHERE u.properties.hasspn = true
OPTIONAL MATCH (u)-[r:ABUSES*1..2]->(g:NexusNode)
WHERE g.highly_privileged = true
RETURN u.display_name AS service_account, u.properties.serviceprincipalnames AS spns,
       count(g) > 0 AS reaches_privileged_target
"""

ADCS_ESC_TEMPLATES = """
MATCH (t:NexusNode {kind: 'CertTemplate'})
WHERE t.properties.enrollee_supplies_subject = true
  AND t.properties.client_auth = true
  AND t.properties.requires_manager_approval = false
MATCH (p:NexusNode)-[r:ABUSES {relationship: 'Enroll'}]->(t)
RETURN p.display_name AS enrolling_principal, t.display_name AS vulnerable_template, 'ESC1' AS esc_class
"""

LOCAL_AND_DOMAIN_PRIVESC_PATHS = """
MATCH p = (foothold:NexusNode {owned: true})-[r:ABUSES*1..6]->(target:NexusNode)
WHERE target.highly_privileged = true
RETURN [n IN nodes(p) | n.display_name] AS path_nodes,
       [rel IN relationships(p) | rel.relationship] AS path_edges,
       reduce(cost = 0.0, rel IN relationships(p) | cost + rel.cost) AS total_cost
ORDER BY total_cost ASC
LIMIT 10
"""

DCSYNC_RIGHTS_HOLDERS = """
MATCH (principal:NexusNode)-[r:ABUSES]->(domain:NexusNode {kind: 'Domain'})
WHERE r.relationship IN ['DCSync', 'GetChanges', 'GetChangesAll']
RETURN principal.display_name AS principal, domain.display_name AS domain, r.relationship AS right
"""

QUERY_LIBRARY: dict[str, str] = {
    "privileged_account_relationships": PRIVILEGED_ACCOUNT_RELATIONSHIPS,
    "domain_trust_relationships": DOMAIN_TRUST_RELATIONSHIPS,
    "acl_misconfigurations": ACL_MISCONFIGURATIONS,
    "delegation_weaknesses": DELEGATION_WEAKNESSES,
    "service_account_exposure": SERVICE_ACCOUNT_EXPOSURE,
    "adcs_esc_templates": ADCS_ESC_TEMPLATES,
    "local_and_domain_privesc_paths": LOCAL_AND_DOMAIN_PRIVESC_PATHS,
    "dcsync_rights_holders": DCSYNC_RIGHTS_HOLDERS,
}


def run_query(session, query_name: str, **params) -> list[dict]:
    """Execute a named query from QUERY_LIBRARY against a live Neo4j session."""
    if query_name not in QUERY_LIBRARY:
        raise KeyError(f"Unknown query '{query_name}'. Available: {', '.join(QUERY_LIBRARY)}")
    result = session.run(QUERY_LIBRARY[query_name], **params)
    return [record.data() for record in result]
