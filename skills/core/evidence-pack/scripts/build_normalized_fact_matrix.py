#!/usr/bin/env python3
"""Build normalized_fact_matrix.json from EvidencePack 2.0."""

from __future__ import annotations

import argparse
import json
import sys
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

CONTENT_OS_ROOT = Path(__file__).resolve().parents[4]
if str(CONTENT_OS_ROOT) not in sys.path:
    sys.path.insert(0, str(CONTENT_OS_ROOT))

from skills.shared.contracts.evidence_pack import PROOF_POWERS, SIGNAL_ROLES
from skills.shared.contracts.lineage import with_lineage

SCHEMA_VERSION = "0.1.0"


def load_json(path: Path) -> dict[str, Any]:
    if not path.exists():
        raise FileNotFoundError(f"{path} not found")
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise ValueError(f"{path}: root must be an object")
    return data


def write_json(path: Path, data: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def clean_text(value: Any) -> str:
    if value in (None, ""):
        return ""
    return str(value).strip()


def as_dict(value: Any) -> dict[str, Any]:
    return value if isinstance(value, dict) else {}


def as_list(value: Any) -> list[Any]:
    return value if isinstance(value, list) else []


def first_present(*values: Any) -> Any:
    for value in values:
        if value not in (None, "", [], {}):
            return value
    return None


def split_terms(value: Any) -> list[str]:
    if value in (None, ""):
        return []
    if isinstance(value, list):
        terms: list[str] = []
        for item in value:
            terms.extend(split_terms(item))
        return terms
    text = str(value)
    for sep in ("\n", "，", ",", "、", "|", ";", "；"):
        text = text.replace(sep, "/")
    return [part.strip() for part in text.split("/") if part.strip()]


def dedupe(items: list[str]) -> list[str]:
    seen: set[str] = set()
    result: list[str] = []
    for item in items:
        if not item or item in seen:
            continue
        seen.add(item)
        result.append(item)
    return result


def text_terms(facts: dict[str, Any]) -> str:
    keys = (
        "content",
        "title",
        "desc",
        "goodsName",
        "sellingPoint",
        "visualAnalysis",
        "goodsKeywords",
        "aiGoodsKeywords",
        "keyword",
        "sourceKeyword",
        "coreNeeds",
        "scenes",
        "purchaseBarriers",
        "proofLabel",
        "gapReason",
        "hitTerms",
        "businessImplication",
    )
    parts: list[str] = []
    for key in keys:
        value = facts.get(key)
        if isinstance(value, list):
            parts.extend(clean_text(item) for item in value if clean_text(item))
        elif clean_text(value):
            parts.append(clean_text(value))
    return " / ".join(dedupe(parts))


def metric_values(facts: dict[str, Any], metrics: dict[str, Any]) -> dict[str, Any]:
    values = {key: value for key, value in metrics.items() if value not in (None, "")}
    metric_markers = (
        "count",
        "Count",
        "rate",
        "Rate",
        "ratio",
        "Ratio",
        "revenue",
        "Revenue",
        "price",
        "Price",
        "rank",
        "Rank",
        "visitors",
        "Visitors",
        "buyers",
        "Buyers",
        "amount",
        "Amount",
        "percent",
        "Percent",
        "popularity",
        "Popularity",
    )
    for key, value in facts.items():
        if value in (None, "") or key in values:
            continue
        if any(marker in key for marker in metric_markers):
            values[key] = value
    return values


def candidate_lane_tags(facts: dict[str, Any], join_keys: dict[str, Any]) -> list[str]:
    terms: list[str] = []
    for key in (
        "keyword",
        "sourceKeyword",
        "laneKey",
        "priceBand",
        "goodsKeywords",
        "aiGoodsKeywords",
        "coreNeeds",
        "scenes",
        "purchaseBarriers",
        "keywords",
    ):
        terms.extend(split_terms(facts.get(key)))
    for key in ("keyword", "laneKey", "priceBand"):
        terms.extend(split_terms(join_keys.get(key)))
    return dedupe(terms)


def entity_key_for(row_seed: dict[str, Any]) -> str:
    entity_type = clean_text(row_seed.get("entityType")) or "unknown"
    join_keys = as_dict(row_seed.get("joinKeys"))
    facts = as_dict(row_seed.get("facts"))
    evidence_id = clean_text(row_seed.get("evidenceId")) or "unknown"

    if entity_type == "comment":
        value = first_present(join_keys.get("commentId"), facts.get("commentId"), evidence_id)
    elif entity_type == "content":
        value = first_present(join_keys.get("contentId"), facts.get("contentId"), evidence_id)
    elif entity_type == "keyword":
        value = first_present(join_keys.get("keyword"), facts.get("keyword"), evidence_id)
    elif entity_type == "product":
        value = first_present(join_keys.get("goodsId"), facts.get("goodsId"), evidence_id)
    elif entity_type == "priceBand":
        value = first_present(join_keys.get("priceBand"), facts.get("priceBand"), evidence_id)
    elif entity_type == "metric":
        value = first_present(
            join_keys.get("goodsId"),
            join_keys.get("contentId"),
            join_keys.get("categoryId"),
            facts.get("goodsId"),
            evidence_id,
        )
    elif entity_type == "userPersona":
        value = first_present(join_keys.get("segmentId"), facts.get("segmentId"), join_keys.get("laneKey"), evidence_id)
    elif entity_type in {"risk", "gap"}:
        value = first_present(join_keys.get("gapType"), facts.get("gapType"), evidence_id)
    else:
        value = first_present(join_keys.get("goodsId"), join_keys.get("contentId"), join_keys.get("keyword"), evidence_id)
    return f"{entity_type}:{clean_text(value)}"


def time_range_for(facts: dict[str, Any], source_ref: dict[str, Any], join_keys: dict[str, Any]) -> Any:
    return first_present(
        join_keys.get("dateRange"),
        source_ref.get("period"),
        facts.get("bizDate"),
        facts.get("businessDate"),
        facts.get("statistDate"),
        facts.get("createdAt"),
    )


def channel_for(facts: dict[str, Any], source_ref: dict[str, Any], join_keys: dict[str, Any]) -> str:
    return clean_text(
        first_present(
            join_keys.get("channel"),
            facts.get("sourcePlatform"),
            source_ref.get("platform"),
            facts.get("channel"),
        )
    )


def row_from_block(block: dict[str, Any], index: int) -> dict[str, Any]:
    facts = as_dict(block.get("facts"))
    source_ref = as_dict(block.get("sourceRef"))
    join_keys = as_dict(block.get("joinKeys"))
    quality = as_dict(block.get("quality"))
    metrics = as_dict(block.get("metrics"))
    category_ref = as_dict(block.get("categoryRef"))
    row_seed = {
        "evidenceId": block.get("evidenceId"),
        "entityType": block.get("entityType"),
        "joinKeys": join_keys,
        "facts": facts,
    }
    return {
        "factId": f"fact_{index + 1:05d}",
        "evidenceId": block.get("evidenceId") or "",
        "entityType": block.get("entityType") or "",
        "entityKey": entity_key_for(row_seed),
        "factType": block.get("factType") or "",
        "signalRole": block.get("signalRole") or "",
        "proofPower": block.get("proofPower") or "",
        "textTerms": text_terms(facts),
        "metricValues": metric_values(facts, metrics),
        "factPayload": facts,
        "timeRange": time_range_for(facts, source_ref, join_keys),
        "channel": channel_for(facts, source_ref, join_keys),
        "categoryId": first_present(join_keys.get("categoryId"), facts.get("categoryId"), category_ref.get("categoryId")),
        "joinKeys": join_keys,
        "candidateLaneTags": candidate_lane_tags(facts, join_keys),
        "confidence": quality.get("confidence") or block.get("confidence") or "medium",
        "sourceRef": source_ref,
    }


def add_group(groups: dict[str, list[str]], name: str, fact_id: str) -> None:
    if fact_id not in groups[name]:
        groups[name].append(fact_id)


def goods_id_for(row: dict[str, Any]) -> str:
    join_keys = as_dict(row.get("joinKeys"))
    payload = as_dict(row.get("factPayload"))
    return clean_text(first_present(join_keys.get("goodsId"), payload.get("goodsId"), payload.get("goods_id")))


def is_own_coverage_row(row: dict[str, Any], block: dict[str, Any]) -> bool:
    signal_role = clean_text(row.get("signalRole"))
    block_type = clean_text(block.get("type"))
    return signal_role == "ownCoverage" or (block_type == "enterpriseEvidence" and signal_role != "reverseEvidence")


def is_competitor_candidate_row(row: dict[str, Any], block: dict[str, Any]) -> bool:
    signal_role = clean_text(row.get("signalRole"))
    block_type = clean_text(block.get("type"))
    return block_type == "shelfEvidence" and signal_role in {"shelfCoverage", "competitionGap", "trendProxy"}


def own_goods_ids_for(rows: list[dict[str, Any]], blocks_by_id: dict[str, dict[str, Any]]) -> set[str]:
    return {
        goods_id
        for row in rows
        if is_own_coverage_row(row, blocks_by_id.get(row.get("evidenceId") or "", {}))
        if (goods_id := goods_id_for(row))
    }


def own_goods_excluded_from_competitor_count(rows: list[dict[str, Any]], blocks_by_id: dict[str, dict[str, Any]]) -> int:
    own_goods_ids = own_goods_ids_for(rows, blocks_by_id)
    return sum(
        1
        for row in rows
        if is_competitor_candidate_row(row, blocks_by_id.get(row.get("evidenceId") or "", {}))
        and goods_id_for(row) in own_goods_ids
    )


def fact_groups(rows: list[dict[str, Any]], blocks_by_id: dict[str, dict[str, Any]]) -> dict[str, list[str]]:
    groups: dict[str, list[str]] = {
        "demandFacts": [],
        "audienceFacts": [],
        "scenarioFacts": [],
        "keywordProxyFacts": [],
        "shelfFacts": [],
        "competitorFacts": [],
        "ownCoverageFacts": [],
        "reverseEvidenceFacts": [],
        "dataGapFacts": [],
    }
    own_goods_ids = own_goods_ids_for(rows, blocks_by_id)
    for row in rows:
        fact_id = row["factId"]
        signal_role = row.get("signalRole")
        proof_power = row.get("proofPower")
        entity_type = row.get("entityType")
        block = blocks_by_id.get(row.get("evidenceId") or "", {})
        block_type = block.get("type")
        facts = as_dict(block.get("facts"))

        if signal_role == "verifiedDemand" and proof_power == "direct":
            add_group(groups, "demandFacts", fact_id)
        if signal_role == "audienceLaneSupport" or entity_type == "userPersona":
            add_group(groups, "audienceFacts", fact_id)
        if signal_role == "scenarioPreference" or (entity_type == "userPersona" and facts.get("scenes")):
            add_group(groups, "scenarioFacts", fact_id)
        if entity_type == "keyword" and proof_power == "proxy":
            add_group(groups, "keywordProxyFacts", fact_id)
        if signal_role == "shelfCoverage" or block_type == "shelfEvidence":
            add_group(groups, "shelfFacts", fact_id)
        if is_competitor_candidate_row(row, block) and goods_id_for(row) not in own_goods_ids:
            add_group(groups, "competitorFacts", fact_id)
        if is_own_coverage_row(row, block):
            add_group(groups, "ownCoverageFacts", fact_id)
        if signal_role == "reverseEvidence" or proof_power == "reverse":
            add_group(groups, "reverseEvidenceFacts", fact_id)
        if signal_role == "dataGap" or proof_power == "gap":
            add_group(groups, "dataGapFacts", fact_id)
    return groups


def build_indexes(rows: list[dict[str, Any]]) -> tuple[dict[str, list[str]], dict[str, list[str]]]:
    entity_index: dict[str, list[str]] = defaultdict(list)
    lane_term_index: dict[str, list[str]] = defaultdict(list)
    for row in rows:
        fact_id = row["factId"]
        entity_index[row["entityKey"]].append(fact_id)
        for term in row.get("candidateLaneTags") or []:
            if fact_id not in lane_term_index[term]:
                lane_term_index[term].append(fact_id)
    return dict(sorted(entity_index.items())), dict(sorted(lane_term_index.items()))


def quality_for(rows: list[dict[str, Any]], groups: dict[str, list[str]], blocks_by_id: dict[str, dict[str, Any]]) -> dict[str, Any]:
    proof_counts = Counter(clean_text(row.get("proofPower")) for row in rows)
    signal_counts = Counter(clean_text(row.get("signalRole")) for row in rows)
    missing_join_key_ids = [
        clean_text(row.get("evidenceId"))
        for row in rows
        if not isinstance(row.get("joinKeys"), dict) or not row.get("joinKeys")
    ]
    unmapped_signal_role_count = sum(1 for row in rows if row.get("signalRole") not in SIGNAL_ROLES)
    unmapped_proof_power_count = sum(1 for row in rows if row.get("proofPower") not in PROOF_POWERS)
    return {
        "factRowCount": len(rows),
        "proxyOnlyFactCount": proof_counts.get("proxy", 0),
        "contextFactCount": proof_counts.get("context", 0),
        "directDemandFactCount": len(groups["demandFacts"]),
        "reverseEvidenceCount": len(groups["reverseEvidenceFacts"]),
        "personaFactCount": sum(1 for row in rows if row.get("entityType") == "userPersona"),
        "shelfFactCount": len(groups["shelfFacts"]),
        "keywordProxyFactCount": len(groups["keywordProxyFacts"]),
        "ownGoodsExcludedFromCompetitorCount": own_goods_excluded_from_competitor_count(rows, blocks_by_id),
        "missingJoinKeyCount": len(missing_join_key_ids),
        "missingJoinKeyEvidenceIds": [item for item in missing_join_key_ids if item][:50],
        "unmappedSignalRoleCount": unmapped_signal_role_count,
        "unmappedProofPowerCount": unmapped_proof_power_count,
        "proofPowerSummary": dict(sorted(proof_counts.items())),
        "signalRoleSummary": dict(sorted(signal_counts.items())),
        "dataGaps": [],
    }


def build_matrix(evidence_pack: dict[str, Any], *, evidence_pack_ref: str = "evidence/evidence_pack.json") -> dict[str, Any]:
    blocks = [item for item in evidence_pack.get("evidenceBlocks") or [] if isinstance(item, dict)]
    rows = [row_from_block(block, index) for index, block in enumerate(blocks)]
    blocks_by_id = {clean_text(block.get("evidenceId")): block for block in blocks}
    groups = fact_groups(rows, blocks_by_id)
    entity_index, lane_term_index = build_indexes(rows)
    proof_summary = dict(sorted(Counter(clean_text(row.get("proofPower")) for row in rows).items()))
    signal_summary = dict(sorted(Counter(clean_text(row.get("signalRole")) for row in rows).items()))

    return {
        "schemaVersion": SCHEMA_VERSION,
        "taskId": evidence_pack.get("taskId") or "",
        "skillName": "normalized-fact-matrix",
        "createdAt": datetime.now(timezone.utc).isoformat(),
        "inputRefs": {
            "evidencePackRef": evidence_pack_ref,
            "evidencePackId": evidence_pack.get("evidencePackId") or "",
        },
        "categoryProfile": evidence_pack.get("categoryProfile") if isinstance(evidence_pack.get("categoryProfile"), dict) else {},
        "factRows": rows,
        "factGroups": groups,
        "entityIndex": entity_index,
        "laneTermIndex": lane_term_index,
        "proofPowerSummary": proof_summary,
        "signalRoleSummary": signal_summary,
        "quality": quality_for(rows, groups, blocks_by_id),
    }


def resolve_args(args: argparse.Namespace, parser: argparse.ArgumentParser) -> argparse.Namespace:
    if args.artifact_root is not None:
        args.evidence_pack = args.evidence_pack or args.artifact_root / "evidence/evidence_pack.json"
        args.output = args.output or args.artifact_root / "insight/normalized_fact_matrix.json"
    if args.evidence_pack is None:
        parser.error("--evidence-pack is required unless --artifact-root is provided")
    if args.output is None:
        parser.error("--output is required unless --artifact-root is provided")
    return args


def main() -> int:
    parser = argparse.ArgumentParser(description="Build normalized_fact_matrix.json from EvidencePack 2.0.")
    parser.add_argument("--artifact-root", type=Path)
    parser.add_argument("--evidence-pack", type=Path)
    parser.add_argument("--output", type=Path)
    args = resolve_args(parser.parse_args(), parser)

    try:
        evidence_pack = load_json(args.evidence_pack)
    except FileNotFoundError:
        print(f"evidence_pack.json not found: {args.evidence_pack}", file=sys.stderr)
        return 1
    except (OSError, json.JSONDecodeError, ValueError) as exc:
        print(f"failed to read evidence pack: {exc}", file=sys.stderr)
        return 1

    artifact_root = args.artifact_root or args.output.parent.parent
    evidence_pack_ref = "evidence/evidence_pack.json"
    if args.artifact_root is None:
        try:
            evidence_pack_ref = str(args.evidence_pack.resolve().relative_to(artifact_root.resolve()))
        except ValueError:
            evidence_pack_ref = str(args.evidence_pack)

    matrix = build_matrix(evidence_pack, evidence_pack_ref=evidence_pack_ref)
    with_lineage(matrix, [args.evidence_pack], artifact_root=artifact_root)
    write_json(args.output, matrix)

    quality = matrix["quality"]
    print(f"normalized fact matrix: {args.output}")
    print(
        "factRowCount={factRowCount} missingJoinKeyCount={missingJoinKeyCount} "
        "directDemandFactCount={directDemandFactCount} proxyOnlyFactCount={proxyOnlyFactCount} "
        "reverseEvidenceCount={reverseEvidenceCount}".format(**quality)
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
