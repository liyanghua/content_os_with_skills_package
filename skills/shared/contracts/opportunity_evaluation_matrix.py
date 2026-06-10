from __future__ import annotations
from dataclasses import dataclass, field
from ._base import _from_dict, _validate_required, to_dict


@dataclass
class OpportunityEvaluation:
    opportunityId: str = ""
    baseDimensionFacts: dict = field(default_factory=dict)
    clientOverlayFacts: dict = field(default_factory=dict)
    candidateTriggeredGateFacts: list = field(default_factory=list)
    evaluationBoundary: dict = field(default_factory=dict)

    @classmethod
    def from_dict(cls, d: dict) -> "OpportunityEvaluation":
        return _from_dict(cls, d)

    def validate(self) -> list[str]:
        return _validate_required(self, ["opportunityId", "baseDimensionFacts"])


@dataclass
class OpportunityEvaluationMatrix:
    taskId: str = ""
    skillName: str = ""
    createdAt: str = ""
    evaluationProfile: dict = field(default_factory=dict)
    opportunityEvaluations: list = field(default_factory=list)
    qualityEval: dict = field(default_factory=dict)

    @classmethod
    def from_dict(cls, d: dict) -> "OpportunityEvaluationMatrix":
        if not isinstance(d, dict):
            return cls()
        return cls(
            taskId=d.get("taskId", ""),
            skillName=d.get("skillName", ""),
            createdAt=d.get("createdAt", ""),
            evaluationProfile=d.get("evaluationProfile") or {},
            opportunityEvaluations=[
                OpportunityEvaluation.from_dict(x) if isinstance(x, dict) else x
                for x in (d.get("opportunityEvaluations") or [])
            ],
            qualityEval=d.get("qualityEval") or {},
        )

    def validate(self) -> list[str]:
        issues = _validate_required(self, ["taskId", "skillName", "opportunityEvaluations"])
        for i, ev in enumerate(self.opportunityEvaluations):
            if isinstance(ev, OpportunityEvaluation):
                for sub in ev.validate():
                    issues.append(f"opportunityEvaluations[{i}].{sub}")
        return issues

    def to_dict(self) -> dict:
        return to_dict(self)