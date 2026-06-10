from __future__ import annotations
from dataclasses import dataclass, field
from typing import Any
from ._base import _from_dict, _validate_required, to_dict


@dataclass
class ScoreGateDecision:
    opportunityId: str = ""
    decision: str = ""
    triggeredGates: list = field(default_factory=list)
    decisionReasons: list = field(default_factory=list)
    requiredEvidence: list = field(default_factory=list)
    humanReviewRequired: bool = False
    recommendedPath: str | None = None

    @classmethod
    def from_dict(cls, d: dict) -> "ScoreGateDecision":
        return _from_dict(cls, d)

    def validate(self) -> list[str]:
        return _validate_required(self, ["opportunityId", "decision"])


@dataclass
class ScoreGateResult:
    taskId: str = ""
    skillName: str = ""
    createdAt: str = ""
    baseGateDecision: ScoreGateDecision | None = None
    clientAdjustedGateDecision: ScoreGateDecision | None = None
    rankedOpportunityCards: list = field(default_factory=list)
    qualityEval: dict = field(default_factory=dict)

    @classmethod
    def from_dict(cls, d: dict) -> "ScoreGateResult":
        if not isinstance(d, dict):
            return cls()
        obj = cls(
            taskId=d.get("taskId", ""),
            skillName=d.get("skillName", ""),
            createdAt=d.get("createdAt", ""),
            rankedOpportunityCards=d.get("rankedOpportunityCards") or [],
            qualityEval=d.get("qualityEval") or {},
        )
        if isinstance(d.get("baseGateDecision"), dict):
            obj.baseGateDecision = ScoreGateDecision.from_dict(d["baseGateDecision"])
        if isinstance(d.get("clientAdjustedGateDecision"), dict):
            obj.clientAdjustedGateDecision = ScoreGateDecision.from_dict(d["clientAdjustedGateDecision"])
        return obj

    def validate(self) -> list[str]:
        issues = _validate_required(self, ["taskId", "skillName"])
        if self.baseGateDecision is None:
            issues.append("missing_required:baseGateDecision")
        return issues

    def to_dict(self) -> dict:
        return to_dict(self)