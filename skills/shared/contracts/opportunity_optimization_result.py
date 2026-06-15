from __future__ import annotations
from dataclasses import dataclass, field
from ._base import _validate_required, to_dict


@dataclass
class OptimizationMetrics:
    visibleOpportunityCount: int = 0
    validatedOpportunityCount: int = 0
    candidateOpportunityCount: int = 0
    duplicateOpportunityRate: float = 0.0
    duplicateByLaneOverlapRate: float = 0.0
    reverseEvidenceCoverageRate: float = 0.0
    validatedOpportunityWithCandidateRate: float = 0.0
    reverseEvidenceAttachedRate: float = 0.0
    reverseEvidenceShouldHaveCount: int = 0
    reverseEvidenceAttachedCount: int = 0
    reverseEvidenceMissingCount: int = 0
    reverseCoverageConsistencyPass: bool | None = None
    ownCoverageFalseOpportunityCount: int = 0
    proxyOnlyCandidateCount: int = 0
    duplicateVariantCount: int = 0
    rejectedOpportunityCount: int = 0
    opportunityCount: int = 0
    laneCandidateCount: int = 0
    validatedLaneCoverageRate: float = 0.0

    @classmethod
    def from_dict(cls, d: dict) -> "OptimizationMetrics":
        if not isinstance(d, dict):
            return cls()
        known = {f for f in cls.__dataclass_fields__}
        return cls(**{k: v for k, v in d.items() if k in known})


@dataclass
class OpportunityOptimizationResult:
    taskId: str = ""
    skillName: str = ""
    createdAt: str = ""
    schemaVersion: str = ""
    metrics: OptimizationMetrics = field(default_factory=OptimizationMetrics)
    quality: dict = field(default_factory=dict)
    validatedOpportunities: list = field(default_factory=list)
    candidateOpportunities: list = field(default_factory=list)
    duplicateVariants: list = field(default_factory=list)
    rejectedOpportunities: list = field(default_factory=list)

    @classmethod
    def from_dict(cls, d: dict) -> "OpportunityOptimizationResult":
        if not isinstance(d, dict):
            return cls()
        return cls(
            taskId=d.get("taskId", ""),
            skillName=d.get("skillName", ""),
            createdAt=d.get("createdAt", ""),
            schemaVersion=d.get("schemaVersion", ""),
            metrics=OptimizationMetrics.from_dict(d.get("metrics") or {}),
            quality=d.get("quality") or {},
            validatedOpportunities=d.get("validatedOpportunities") or [],
            candidateOpportunities=d.get("candidateOpportunities") or [],
            duplicateVariants=d.get("duplicateVariants") or [],
            rejectedOpportunities=d.get("rejectedOpportunities") or [],
        )

    def validate(self) -> list[str]:
        return _validate_required(self, ["taskId", "skillName"])

    def to_dict(self) -> dict:
        return to_dict(self)
