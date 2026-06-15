"""EvidencePack 2.0 semantic field contract and mapping helpers."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from hashlib import sha256
import json
from typing import Any

from ._base import to_dict

SIGNAL_ROLES = {
    "verifiedDemand",
    "trendProxy",
    "shelfCoverage",
    "ownCoverage",
    "competitionGap",
    "audienceLaneSupport",
    "scenarioPreference",
    "contentExpressionPreference",
    "visualProof",
    "reverseEvidence",
    "dataGap",
}

PROOF_POWERS = {"direct", "proxy", "context", "reverse", "gap"}

REQUIRED_SEMANTIC_FIELDS = (
    "entityType",
    "factType",
    "signalRole",
    "proofPower",
    "joinKeys",
    "lineage",
    "quality",
    "visibilityPolicy",
)

KEYWORD_PROXY_SUBTYPES = {"industry_keyword_7d", "keyword_price_demand_proxy"}
SPEED_GOODS_SUBTYPES = {"monthly_speed_goods", "weekly_speed_goods"}
TOP_GOODS_SUBTYPES = {"monthly_top_goods", "weekly_top_goods"}
PRICE_BAND_SUBTYPES = {"price_band_summary", "price_band_goods"}


def _clean(value: Any) -> str:
    if value in (None, ""):
        return ""
    return str(value).strip()


def _first_present(*values: Any) -> Any:
    for value in values:
        if value not in (None, ""):
            return value
    return None


def _stable_hash(value: Any) -> str:
    text = json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return sha256(text.encode("utf-8")).hexdigest()


def semantic_identity(
    evidence_type: str,
    sub_type: str,
    facts: dict[str, Any],
) -> tuple[str, str, str, str]:
    """Return entityType, factType, signalRole and proofPower for one evidence block."""

    normalized_sub_type = sub_type.strip()

    if evidence_type == "commentEvidence":
        return "comment", "text", "verifiedDemand", "direct"

    if evidence_type == "contentEvidence":
        if any(facts.get(key) not in (None, "") for key in ("coverUrl", "imageUrl", "mainImageUrl", "pic")):
            return "content", "media", "contentExpressionPreference", "context"
        return "content", "text", "scenarioPreference", "context"

    if evidence_type == "engagementEvidence":
        if normalized_sub_type in KEYWORD_PROXY_SUBTYPES:
            return "keyword", "metric", "trendProxy", "proxy"
        return "content", "metric", "trendProxy", "proxy"

    if evidence_type in {"socialPersonaEvidence", "personaEvidence"}:
        semantic_role = _clean(facts.get("semanticRole") or facts.get("signalRole"))
        if semantic_role in {
            "audienceLaneSupport",
            "scenarioPreference",
            "contentExpressionPreference",
        }:
            return "userPersona", "aggregate", semantic_role, "context"
        if facts.get("scenes") and not facts.get("coreNeeds"):
            return "userPersona", "aggregate", "scenarioPreference", "context"
        if facts.get("contentExpressionPreference") or facts.get("expressionThemes"):
            return "userPersona", "aggregate", "contentExpressionPreference", "context"
        return "userPersona", "aggregate", "audienceLaneSupport", "context"

    if evidence_type == "shelfEvidence":
        if normalized_sub_type in SPEED_GOODS_SUBTYPES:
            return "product", "metric", "trendProxy", "proxy"
        if normalized_sub_type in TOP_GOODS_SUBTYPES:
            return "product", "metric", "shelfCoverage", "proxy"
        if normalized_sub_type == "price_band_summary":
            return "priceBand", "aggregate", "shelfCoverage", "proxy"
        if normalized_sub_type == "price_band_goods":
            return "product", "metric", "shelfCoverage", "proxy"
        return "product", "metric", "shelfCoverage", "proxy"

    if evidence_type == "enterpriseEvidence":
        if normalized_sub_type == "own_product_performance":
            return "metric", "metric", "reverseEvidence", "reverse"
        return "product", "aggregate", "ownCoverage", "context"

    if evidence_type == "productEvidence":
        return "product", "metric", "shelfCoverage", "proxy"

    if evidence_type == "visualEvidence":
        return "content", "media", "visualProof", "direct"

    if evidence_type in {"riskEvidence", "gapEvidence"}:
        if normalized_sub_type in {
            "own_competitor_proof_gap",
            "proof_standard_gap",
            "supply_gap_proof",
        }:
            return "gap", "diagnosticGap", "reverseEvidence", "reverse"
        if "gap" in normalized_sub_type or evidence_type == "gapEvidence":
            return "gap", "diagnosticGap", "dataGap", "gap"
        return "risk", "diagnosticGap", "reverseEvidence", "reverse"

    return "gap", "diagnosticGap", "dataGap", "gap"


def join_keys_for(
    *,
    evidence_type: str,
    facts: dict[str, Any],
    source_ref: dict[str, Any],
    category_ref: dict[str, Any],
) -> dict[str, Any]:
    keys: dict[str, Any] = {}

    def add(key: str, *values: Any) -> None:
        value = _first_present(*values)
        if value not in (None, ""):
            keys[key] = value

    add("contentId", facts.get("contentId"), source_ref.get("contentId"))
    add("commentId", facts.get("commentId"), source_ref.get("commentId"))
    add("goodsId", facts.get("goodsId"), facts.get("goods_id"), source_ref.get("goodsId"))
    add("skuId", facts.get("skuId"), facts.get("sku_id"), source_ref.get("skuId"))
    add("keyword", facts.get("keyword"), facts.get("sourceKeyword"), source_ref.get("keyword"))
    add("priceBand", facts.get("priceBand"))
    add("categoryId", facts.get("categoryId"), source_ref.get("categoryId"), category_ref.get("categoryId"))
    add("segmentId", facts.get("segmentId"), source_ref.get("segmentId"))
    add("laneKey", facts.get("laneKey"), source_ref.get("laneKey"))
    add("gapType", facts.get("gapType"), source_ref.get("gapType"))
    add("proofKey", facts.get("proofKey"), source_ref.get("proofKey"))
    add("artifactRef", source_ref.get("rawPath"), source_ref.get("visualCardsPath"))
    add("rankPeriod", source_ref.get("period"))
    add("dateRange", source_ref.get("period"), facts.get("bizDate"), facts.get("businessDate"), facts.get("statistDate"))

    channel = _first_present(
        facts.get("sourcePlatform"),
        facts.get("platform"),
        source_ref.get("platform"),
        facts.get("channel"),
    )
    if channel not in (None, ""):
        keys["channel"] = channel

    if evidence_type in {"contentEvidence", "commentEvidence", "socialPersonaEvidence", "personaEvidence"}:
        add(
            "authorUserId",
            facts.get("authorUserId"),
            facts.get("userid"),
            facts.get("userId"),
            source_ref.get("authorUserId"),
            source_ref.get("userid"),
        )

    return keys


def _source_path(source_ref: dict[str, Any], facts: dict[str, Any], source_candidate_id: str, source_name: str) -> str:
    value = _first_present(
        source_ref.get("rawPath"),
        source_ref.get("visualCardsPath"),
        source_ref.get("path"),
        source_ref.get("endpoint"),
        source_ref.get("aggregateKey"),
        source_ref.get("contentId"),
        source_ref.get("commentId"),
        source_ref.get("segmentId"),
        facts.get("contentId"),
        facts.get("commentId"),
        facts.get("segmentId"),
        facts.get("goodsId"),
        facts.get("keyword"),
        source_candidate_id,
        source_name,
    )
    return _clean(value) or "unknown_source"


def semantic_fields_for_block(
    *,
    evidence_type: str,
    sub_type: str,
    source_name: str,
    source_candidate_id: str,
    source_ref: dict[str, Any],
    category_ref: dict[str, Any],
    facts: dict[str, Any],
    metrics: dict[str, Any],
    confidence: str,
    limitations: list[Any],
    created_at: str | None = None,
) -> dict[str, Any]:
    entity_type, fact_type, signal_role, proof_power = semantic_identity(evidence_type, sub_type, facts)
    source_path = _source_path(source_ref, facts, source_candidate_id, source_name)
    clean_limitations = [str(item) for item in limitations if item not in (None, "")]
    payload_for_hash = {
        "type": evidence_type,
        "subType": sub_type,
        "sourceCandidateId": source_candidate_id,
        "sourceRef": source_ref,
        "facts": facts,
        "metrics": metrics,
    }

    return {
        "entityType": entity_type,
        "factType": fact_type,
        "signalRole": signal_role,
        "proofPower": proof_power,
        "joinKeys": join_keys_for(
            evidence_type=evidence_type,
            facts=facts,
            source_ref=source_ref,
            category_ref=category_ref,
        ),
        "lineage": {
            "sourceArtifact": source_name,
            "sourcePath": source_path,
            "recordHash": _stable_hash(payload_for_hash),
            "mapperName": "evidence-pack.normalize_candidate.v2",
            "createdAt": created_at or datetime.now(timezone.utc).isoformat(),
        },
        "quality": {
            "confidence": confidence or "medium",
            "limitations": clean_limitations,
            "dataGaps": [],
            "fieldCompleteness": 1.0,
        },
        "visibilityPolicy": {
            "businessBrief": False,
            "evidenceExplorer": True,
            "technicalTrace": True,
            "rawIdentifiersVisible": False,
        },
    }


def semantic_coverage(blocks: list[dict[str, Any]]) -> dict[str, Any]:
    total = len(blocks)
    classified = 0
    unclassified_ids: list[str] = []
    direct_demand = 0
    reverse = 0
    proxy_or_context = 0
    missing_join_key = 0
    by_signal_role: dict[str, int] = {}
    by_proof_power: dict[str, int] = {}

    for block in blocks:
        signal_role = block.get("signalRole")
        proof_power = block.get("proofPower")
        by_signal_role[str(signal_role)] = by_signal_role.get(str(signal_role), 0) + 1
        by_proof_power[str(proof_power)] = by_proof_power.get(str(proof_power), 0) + 1

        has_fields = all(block.get(field) not in (None, "", [], {}) for field in REQUIRED_SEMANTIC_FIELDS)
        valid_role = signal_role in SIGNAL_ROLES
        valid_power = proof_power in PROOF_POWERS
        if has_fields and valid_role and valid_power:
            classified += 1
        else:
            unclassified_ids.append(str(block.get("evidenceId") or ""))

        if not isinstance(block.get("joinKeys"), dict) or not block.get("joinKeys"):
            missing_join_key += 1

        if signal_role == "verifiedDemand" and proof_power == "direct":
            direct_demand += 1
        elif proof_power == "reverse" or signal_role == "reverseEvidence":
            reverse += 1
        else:
            proxy_or_context += 1

    return {
        "totalEvidenceCount": total,
        "classifiedEvidenceCount": classified,
        "unclassifiedEvidenceCount": total - classified,
        "unclassifiedEvidenceIds": [item for item in unclassified_ids if item][:50],
        "fieldCoverageRate": round(classified / total, 4) if total else 1.0,
        "proxyOnlyFactCount": proxy_or_context,
        "directDemandFactCount": direct_demand,
        "reverseFactCount": reverse,
        "missingJoinKeyCount": missing_join_key,
        "bySignalRole": dict(sorted(by_signal_role.items())),
        "byProofPower": dict(sorted(by_proof_power.items())),
    }


@dataclass
class EvidencePack:
    evidencePackId: str = ""
    taskId: str = ""
    skillName: str = ""
    createdAt: str = ""
    categoryProfile: dict[str, Any] = field(default_factory=dict)
    evidenceBlocks: list[dict[str, Any]] = field(default_factory=list)
    quality: dict[str, Any] = field(default_factory=dict)

    @classmethod
    def from_dict(cls, d: dict) -> "EvidencePack":
        if not isinstance(d, dict):
            return cls()
        return cls(
            evidencePackId=d.get("evidencePackId", ""),
            taskId=d.get("taskId", ""),
            skillName=d.get("skillName", ""),
            createdAt=d.get("createdAt", ""),
            categoryProfile=d.get("categoryProfile") if isinstance(d.get("categoryProfile"), dict) else {},
            evidenceBlocks=d.get("evidenceBlocks") if isinstance(d.get("evidenceBlocks"), list) else [],
            quality=d.get("quality") if isinstance(d.get("quality"), dict) else {},
        )

    def validate(self) -> list[str]:
        issues: list[str] = []
        for key in ("evidencePackId", "taskId", "skillName", "createdAt"):
            if getattr(self, key) in (None, ""):
                issues.append(f"missing_required:{key}")
        if not self.evidenceBlocks:
            issues.append("missing_required:evidenceBlocks")
        semantic = semantic_coverage([block for block in self.evidenceBlocks if isinstance(block, dict)])
        if semantic["unclassifiedEvidenceCount"]:
            issues.append(f"semantic_unclassified:{semantic['unclassifiedEvidenceCount']}")
        if semantic["missingJoinKeyCount"]:
            issues.append(f"semantic_missing_join_keys:{semantic['missingJoinKeyCount']}")
        recorded = self.quality.get("semanticCoverage")
        if not isinstance(recorded, dict):
            issues.append("missing_required:quality.semanticCoverage")
        return issues

    def to_dict(self) -> dict[str, Any]:
        return to_dict(self)
