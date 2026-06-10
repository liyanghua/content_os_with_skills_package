from __future__ import annotations
from dataclasses import dataclass, field
from ._base import _validate_required, to_dict


@dataclass
class LaneStat:
    laneKey: str = ""
    label: str = ""
    laneType: str = ""
    evidenceCount: int = 0
    proxyOnly: bool = False

    @classmethod
    def from_dict(cls, d: dict) -> "LaneStat":
        if not isinstance(d, dict):
            return cls()
        known = set(cls.__dataclass_fields__)
        return cls(**{k: v for k, v in d.items() if k in known})


@dataclass
class LaneEvidenceMatrix:
    taskId: str = ""
    skillName: str = ""
    createdAt: str = ""
    schemaVersion: str = ""
    taggedEvidence: list = field(default_factory=list)
    laneStats: list = field(default_factory=list)
    quality: dict = field(default_factory=dict)

    @classmethod
    def from_dict(cls, d: dict) -> "LaneEvidenceMatrix":
        if not isinstance(d, dict):
            return cls()
        return cls(
            taskId=d.get("taskId", ""),
            skillName=d.get("skillName", ""),
            createdAt=d.get("createdAt", ""),
            schemaVersion=d.get("schemaVersion", ""),
            taggedEvidence=d.get("taggedEvidence") or [],
            laneStats=[
                LaneStat.from_dict(x) if isinstance(x, dict) else x
                for x in (d.get("laneStats") or [])
            ],
            quality=d.get("quality") or {},
        )

    def validate(self) -> list[str]:
        issues = _validate_required(self, ["taskId", "skillName"])
        if not self.laneStats:
            issues.append("missing_required:laneStats")
        return issues

    def to_dict(self) -> dict:
        return to_dict(self)