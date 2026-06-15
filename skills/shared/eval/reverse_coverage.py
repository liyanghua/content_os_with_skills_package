"""Canonical reverse evidence coverage calculation.

This helper is shared by run eval and opportunity-vector-optimizer so the same
fixture cannot report different reverse evidence rates in different layers.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Iterable


@dataclass(frozen=True)
class ReverseCoverageResult:
    rate: float
    should_have_count: int
    attached_count: int
    should_have_ids: list[str] = field(default_factory=list)
    attached_ids: list[str] = field(default_factory=list)
    missing_ids: list[str] = field(default_factory=list)

    def to_metrics(self) -> dict[str, Any]:
        return {
            "reverseEvidenceCoverageRate": self.rate,
            "reverseEvidenceAttachedRate": self.rate,
            "reverseEvidenceShouldHaveCount": self.should_have_count,
            "reverseEvidenceAttachedCount": self.attached_count,
            "reverseEvidenceMissingCount": len(self.missing_ids),
            "reverseEvidenceShouldHaveIds": self.should_have_ids,
            "reverseEvidenceAttachedIds": self.attached_ids,
            "reverseEvidenceMissingIds": self.missing_ids,
        }


def _as_dict(value: Any) -> dict[str, Any]:
    return value if isinstance(value, dict) else {}


def _as_list(value: Any) -> list[Any]:
    return value if isinstance(value, list) else []


def _text(value: Any) -> str:
    if value is None:
        return ""
    if isinstance(value, str):
        return value
    if isinstance(value, (list, tuple, set)):
        return " ".join(_text(item) for item in value)
    if isinstance(value, dict):
        return " ".join(f"{key} {_text(val)}" for key, val in value.items())
    return str(value)


def _dim(item: dict[str, Any], key: str) -> dict[str, Any]:
    dimensions = _as_dict(item.get("dimensions"))
    return _as_dict(dimensions.get(key))


def _dim_value(item: dict[str, Any], key: str) -> Any:
    dim = _dim(item, key)
    return dim.get("value") if dim else item.get(key)


def _dim_score(item: dict[str, Any], key: str) -> float:
    dim = _dim(item, key)
    value = dim.get("score") if dim else item.get(f"{key}Score")
    try:
        return float(value)
    except (TypeError, ValueError):
        return 0.0


def _opportunity_id(item: dict[str, Any], fallback_index: int) -> str:
    for key in ("opportunityId", "opportunityVectorId", "cardId", "id"):
        value = item.get(key)
        if value:
            return str(value)
    return f"opportunity_{fallback_index:03d}"


def _has_own_coverage(item: dict[str, Any]) -> bool:
    value = _dim_value(item, "ownCoverage")
    if isinstance(value, dict):
        if _as_list(value.get("coveredTerms")):
            return True
        verdict = str(value.get("coverageVerdict") or value.get("verdict") or "")
        if verdict and verdict not in {"uncovered", "unknown", "none"}:
            return True
    text = _text(value)
    return "自有已覆盖" in text or "ownCoverage" in text or "coveredTerms" in text


def _has_proxy_without_direct_demand(item: dict[str, Any]) -> bool:
    keyword_score = _dim_score(item, "keywordDemand")
    trend_score = _dim_score(item, "trendSignal")
    shelf_score = _dim_score(item, "shelfCoverage")
    demand_score = _dim_score(item, "demandCluster")
    proxy_only = bool(item.get("proxyOnly"))
    proxy_text = _text(_dim_value(item, "keywordDemand")) + " " + _text(_dim_value(item, "trendSignal")) + " " + _text(_dim_value(item, "shelfCoverage"))
    has_proxy = proxy_only or keyword_score > 0 or trend_score > 0 or shelf_score > 0 or "proxy" in proxy_text.lower() or "代理" in proxy_text
    has_direct_demand = demand_score >= 0.4
    return has_proxy and not has_direct_demand


def _normalized_score(item: dict[str, Any]) -> float:
    raw = item.get("optimizationScore")
    if raw is None:
        raw = item.get("score")
    try:
        score = float(raw)
    except (TypeError, ValueError):
        return 0.0
    return score / 100 if score > 1 else score


def _is_scale_action(item: dict[str, Any]) -> bool:
    value = _dim_value(item, "verifiableAction")
    text = _text(value) + " " + _text(item.get("verifiableActionCandidates")) + " " + _text(item.get("actionType"))
    lower = text.lower()
    scale_terms = (
        "new_product",
        "link_fission",
        "新品",
        "改品",
        "链接裂变",
        "分流",
        "放大",
        "上架",
    )
    return any(term in lower or term in text for term in scale_terms)


def should_have_reverse_evidence(item: dict[str, Any]) -> bool:
    return (
        _has_own_coverage(item)
        or _has_proxy_without_direct_demand(item)
        or (_normalized_score(item) >= 0.7 and _is_scale_action(item))
    )


def _has_reverse_evidence(item: dict[str, Any]) -> bool:
    reverse_dim = _dim(item, "reverseEvidence")
    values = _as_list(reverse_dim.get("value")) or _as_list(item.get("reverseEvidence"))
    refs = (
        _as_list(reverse_dim.get("supportingEvidenceRefs"))
        + _as_list(reverse_dim.get("counterEvidenceRefs"))
        + _as_list(item.get("reverseEvidenceRefs"))
    )
    if values or refs:
        return True
    text = _text(reverse_dim) + " " + _text(item.get("reverseEvidence"))
    return "reverseEvidence" in text or "反向证据" in text or "自有已覆盖" in text


def compute_reverse_coverage(items: Iterable[dict[str, Any]]) -> ReverseCoverageResult:
    should_have_ids: list[str] = []
    attached_ids: list[str] = []
    missing_ids: list[str] = []

    for index, raw in enumerate(items, start=1):
        if not isinstance(raw, dict):
            continue
        opp_id = _opportunity_id(raw, index)
        if not should_have_reverse_evidence(raw):
            continue
        should_have_ids.append(opp_id)
        if _has_reverse_evidence(raw):
            attached_ids.append(opp_id)
        else:
            missing_ids.append(opp_id)

    denom = max(len(should_have_ids), 1)
    rate = round(len(attached_ids) / denom, 4)
    return ReverseCoverageResult(
        rate=rate,
        should_have_count=len(should_have_ids),
        attached_count=len(attached_ids),
        should_have_ids=should_have_ids,
        attached_ids=attached_ids,
        missing_ids=missing_ids,
    )
