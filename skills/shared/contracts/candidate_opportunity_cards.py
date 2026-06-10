from __future__ import annotations
from dataclasses import dataclass, field
from ._base import _validate_required, to_dict


@dataclass
class CandidateOpportunityCard:
    opportunityId: str = ""
    themeId: str = ""
    title: str = ""
    themeProvenance: dict = field(default_factory=dict)
    sourceEvidenceRefs: list = field(default_factory=list)

    @classmethod
    def from_dict(cls, d: dict) -> "CandidateOpportunityCard":
        if not isinstance(d, dict):
            return cls()
        known = set(cls.__dataclass_fields__)
        return cls(**{k: v for k, v in d.items() if k in known})

    def validate(self) -> list[str]:
        return _validate_required(self, ["opportunityId", "title"])


@dataclass
class CandidateOpportunityCards:
    taskId: str = ""
    skillName: str = ""
    createdAt: str = ""
    candidateOpportunityCards: list = field(default_factory=list)
    qualityEval: dict = field(default_factory=dict)

    @classmethod
    def from_dict(cls, d: dict) -> "CandidateOpportunityCards":
        if not isinstance(d, dict):
            return cls()
        return cls(
            taskId=d.get("taskId", ""),
            skillName=d.get("skillName", ""),
            createdAt=d.get("createdAt", ""),
            candidateOpportunityCards=[
                CandidateOpportunityCard.from_dict(x) if isinstance(x, dict) else x
                for x in (d.get("candidateOpportunityCards") or [])
            ],
            qualityEval=d.get("qualityEval") or {},
        )

    def validate(self) -> list[str]:
        issues = _validate_required(self, ["taskId", "skillName"])
        for i, card in enumerate(self.candidateOpportunityCards):
            if isinstance(card, CandidateOpportunityCard):
                for sub in card.validate():
                    issues.append(f"candidateOpportunityCards[{i}].{sub}")
        return issues

    def to_dict(self) -> dict:
        return to_dict(self)