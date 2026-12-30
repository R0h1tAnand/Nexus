"""Attack-path / BloodHound graph models."""

from __future__ import annotations

from pydantic import BaseModel, Field


class GraphNode(BaseModel):
    object_id: str
    label: str
    kind: str = Field(..., description="User, Computer, Group, GPO, Domain, CertTemplate, ...")
    display_name: str
    properties: dict = Field(default_factory=dict)
    highly_privileged: bool = False
    owned: bool = Field(default=False, description="Marked as compromised/foothold in the current run")


class GraphEdge(BaseModel):
    source: str
    target: str
    relationship: str = Field(..., description="MemberOf, GenericAll, AdminTo, HasSession, ...")
    technique_id: str | None = Field(default=None, description="ATT&CK technique this edge is abused via")
    cost: float = Field(default=1.0, description="Lower = easier/cheaper to abuse")
    detectability: float = Field(default=0.5, ge=0.0, le=1.0, description="0 = silent, 1 = highly likely to be logged")


class AttackPath(BaseModel):
    """A ranked path from an assumed-breach foothold to a high-value target."""

    path_id: str
    nodes: list[str] = Field(..., description="Ordered object_ids from foothold to target")
    edges: list[GraphEdge]
    total_cost: float
    techniques: list[str] = Field(default_factory=list)

    @property
    def length(self) -> int:
        return len(self.edges)


class RemediationSuggestion(BaseModel):
    """A single edge whose removal collapses the most attack paths."""

    edge: GraphEdge
    paths_removed: int
    recommendation: str


class AttackGraphReport(BaseModel):
    foothold: str
    high_value_targets: list[str]
    nodes: list[GraphNode]
    edges: list[GraphEdge]
    paths: list[AttackPath]
    remediations: list[RemediationSuggestion] = Field(default_factory=list)
