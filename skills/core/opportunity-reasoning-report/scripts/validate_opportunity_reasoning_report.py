#!/usr/bin/env python3
"""Validate static opportunity reasoning card reports."""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any


REQUIRED_CARD_KEYS = {
    "id",
    "opportunityId",
    "layer",
    "type",
    "title",
    "summary",
    "sourceRefs",
    "confidence",
    "status",
    "businessView",
}

REQUIRED_EDGE_KEYS = {
    "id",
    "from",
    "to",
    "relationType",
    "weight",
    "evidenceRefs",
    "ruleId",
}

ALLOWED_LAYERS = {"fact", "reasoning", "expression"}
ALLOWED_EDGE_TYPES = {
    "supports",
    "validates",
    "contradicts",
    "reveals_gap",
    "can_carry",
    "blocks",
    "degrades",
    "converts_to_action",
}

ENGINEERING_VISIBLE_RE = re.compile(
    r"\b(?:hook|shot|scene|voice|register|claim|detail_block|dim|frame|caption|forbidden)_[A-Za-z0-9_]+\b"
    r"|\b(?:demand|trend|visual|shelf|metric):[A-Za-z0-9_+.-]+\b"
    r"|\b(?:ds|ts|vp|sf|dg|ev)_\d+\b"
    r"|gapId|sourceRef|handoffId|scenarioRef|scoreSnapshotRef|ready_with_gaps"
)

PRIMARY_ACTION_TITLES = [
    "标题与首屏表达优化",
    "补视觉证明素材",
    "详情页证明顺序优化",
]


def load_json(path: Path) -> dict[str, Any]:
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise ValueError(f"{path}: root must be object")
    return data


def as_list(value: Any) -> list[Any]:
    return value if isinstance(value, list) else []


def contains_engineering_token(value: Any) -> bool:
    return bool(ENGINEERING_VISIBLE_RE.search(json.dumps(value, ensure_ascii=False)))


def visible_action_key(action: dict[str, Any]) -> tuple[str, str, str]:
    spec = action.get("actionSpec") if isinstance(action.get("actionSpec"), dict) else {}
    return (
        str(action.get("title") or ""),
        str(spec.get("objective") or ""),
        str(spec.get("targetScope") or ""),
    )


def validate_presentation_view_v2(
    *,
    oid: str,
    chain: dict[str, Any],
    action_card_count: int,
) -> list[str]:
    issues: list[str] = []
    pv = chain.get("presentationViewV2")
    if not isinstance(pv, dict):
        return [f"{oid}: missing presentationViewV2"]
    scenario = pv.get("scenarioCard")
    opportunity = pv.get("opportunityCard")
    actions = as_list(pv.get("actionCards"))
    secondary_actions = as_list(pv.get("secondaryActionCards"))
    if contains_engineering_token(pv):
        issues.append(f"{oid}: presentationViewV2 contains engineering token in visible business fields")
    if not isinstance(scenario, dict):
        issues.append(f"{oid}: presentationViewV2.scenarioCard must be object")
    else:
        for key in ("summary", "desiredOutcome", "proofStandard"):
            if not scenario.get(key):
                issues.append(f"{oid}: scenarioCard.{key} must not be empty")
    if not isinstance(opportunity, dict):
        issues.append(f"{oid}: presentationViewV2.opportunityCard must be object")
    else:
        for key in ("what", "howItCame", "whyWorthDoing", "reasoningLines"):
            if not opportunity.get(key):
                issues.append(f"{oid}: opportunityCard.{key} must not be empty")
        lines = "\n".join(str(item) for item in as_list(opportunity.get("reasoningLines")))
        for label in ("场景：", "需求：", "趋势：", "视觉承诺：", "竞品事实：", "我方事实：", "差距："):
            if label not in lines:
                issues.append(f"{oid}: opportunityCard.reasoningLines missing {label}")
    if not actions:
        issues.append(f"{oid}: presentationViewV2.actionCards must not be empty")
    else:
        titles = [str(action.get("title") or "") for action in actions if isinstance(action, dict)]
        expected_order = [title for title in PRIMARY_ACTION_TITLES if title in titles]
        if titles != expected_order:
            issues.append(f"{oid}: presentationViewV2.actionCards must follow primary business action order")
    if not isinstance(secondary_actions, list):
        issues.append(f"{oid}: presentationViewV2.secondaryActionCards must be list when present")
    if action_card_count and len(actions) > action_card_count:
        issues.append(f"{oid}: presentation actionCards must not exceed raw action cards")
    visible_keys: set[tuple[str, str, str]] = set()
    for idx, action in enumerate(actions):
        if not isinstance(action, dict):
            issues.append(f"{oid}: actionCards[{idx}] must be object")
            continue
        for key in ("targetObject", "actionSummary", "concreteSteps", "sourcePath", "gapSolved", "validationMetric"):
            if not action.get(key):
                issues.append(f"{oid}: actionCards[{idx}].{key} must not be empty")
        if not as_list(action.get("concreteSteps")):
            issues.append(f"{oid}: actionCards[{idx}].concreteSteps must be non-empty list")
        key = (
            str(action.get("title") or ""),
            str(action.get("actionSummary") or ""),
            str(action.get("targetObject") or ""),
        )
        if all(key):
            if key in visible_keys:
                issues.append(f"{oid}: duplicate presentation action card {key[0]}")
            visible_keys.add(key)
    return issues


def validate_report(report: dict[str, Any]) -> list[str]:
    issues: list[str] = []
    if report.get("skillName") != "opportunity-reasoning-report":
        issues.append("skillName must be opportunity-reasoning-report")
    chains = as_list(report.get("opportunityChains"))
    if not chains:
        issues.append("opportunityChains must not be empty")

    for chain_idx, chain in enumerate(chains):
        if not isinstance(chain, dict):
            issues.append(f"opportunityChains[{chain_idx}] must be object")
            continue
        oid = str(chain.get("opportunityId") or "")
        cards = as_list(chain.get("cards"))
        edges = as_list(chain.get("edges"))
        if not oid:
            issues.append(f"opportunityChains[{chain_idx}] missing opportunityId")
        if not cards:
            issues.append(f"{oid}: cards must not be empty")
        card_ids: set[str] = set()
        cards_by_id: dict[str, dict[str, Any]] = {}
        layers: set[str] = set()
        types: set[str] = set()
        for card_idx, card in enumerate(cards):
            if not isinstance(card, dict):
                issues.append(f"{oid}: cards[{card_idx}] must be object")
                continue
            missing = sorted(REQUIRED_CARD_KEYS - set(card.keys()))
            if missing:
                issues.append(f"{oid}: card missing keys {missing}: {card.get('id')}")
            cid = str(card.get("id") or "")
            if not cid:
                issues.append(f"{oid}: card id must not be empty")
            elif cid in card_ids:
                issues.append(f"{oid}: duplicate card id {cid}")
            else:
                card_ids.add(cid)
                cards_by_id[cid] = card
            layer = str(card.get("layer") or "")
            if layer not in ALLOWED_LAYERS:
                issues.append(f"{oid}: card {cid} has invalid layer {layer}")
            layers.add(layer)
            ctype = str(card.get("type") or "")
            types.add(ctype)
            refs = card.get("sourceRefs")
            if not isinstance(refs, list):
                issues.append(f"{oid}: card {cid} sourceRefs must be list")
            elif not refs and card.get("status") not in {"hypothesis", "partial"}:
                issues.append(f"{oid}: card {cid} has no sourceRefs")
            bv = card.get("businessView")
            if not isinstance(bv, dict):
                issues.append(f"{oid}: card {cid} missing businessView")
            else:
                for key in ("headline", "takeaway", "concreteFacts", "explainTrace"):
                    if key not in bv:
                        issues.append(f"{oid}: card {cid} businessView missing {key}")
                if not bv.get("headline"):
                    issues.append(f"{oid}: card {cid} businessView.headline must not be empty")
                if not bv.get("takeaway"):
                    issues.append(f"{oid}: card {cid} businessView.takeaway must not be empty")
                if not isinstance(bv.get("concreteFacts"), list):
                    issues.append(f"{oid}: card {cid} businessView.concreteFacts must be list")
                if not isinstance(bv.get("explainTrace"), list):
                    issues.append(f"{oid}: card {cid} businessView.explainTrace must be list")

        if not {"fact", "reasoning", "expression"}.issubset(layers):
            issues.append(f"{oid}: report must include fact/reasoning/expression layers")
        for required_type in ("scenario", "demand", "trend", "visual_promise", "opportunity", "gap", "action"):
            if required_type not in types:
                issues.append(f"{oid}: missing required card type {required_type}")

        edge_ids: set[str] = set()
        for edge_idx, edge in enumerate(edges):
            if not isinstance(edge, dict):
                issues.append(f"{oid}: edges[{edge_idx}] must be object")
                continue
            missing = sorted(REQUIRED_EDGE_KEYS - set(edge.keys()))
            if missing:
                issues.append(f"{oid}: edge missing keys {missing}: {edge.get('id')}")
            eid = str(edge.get("id") or "")
            if not eid:
                issues.append(f"{oid}: edge id must not be empty")
            elif eid in edge_ids:
                issues.append(f"{oid}: duplicate edge id {eid}")
            else:
                edge_ids.add(eid)
            from_id = str(edge.get("from") or "")
            to_id = str(edge.get("to") or "")
            if from_id not in cards_by_id:
                issues.append(f"{oid}: edge {eid} from endpoint missing: {from_id}")
            if to_id not in cards_by_id:
                issues.append(f"{oid}: edge {eid} to endpoint missing: {to_id}")
            rel = str(edge.get("relationType") or "")
            if rel not in ALLOWED_EDGE_TYPES:
                issues.append(f"{oid}: edge {eid} invalid relationType {rel}")
            try:
                weight = float(edge.get("weight"))
            except (TypeError, ValueError):
                issues.append(f"{oid}: edge {eid} weight must be numeric")
            else:
                if weight < 0 or weight > 1:
                    issues.append(f"{oid}: edge {eid} weight must be between 0 and 1")
            if not isinstance(edge.get("evidenceRefs"), list):
                issues.append(f"{oid}: edge {eid} evidenceRefs must be list")
            from_card = cards_by_id.get(from_id) or {}
            to_card = cards_by_id.get(to_id) or {}
            if (
                from_card.get("type") in {"trend", "visual_promise"}
                and rel == "converts_to_action"
            ):
                issues.append(f"{oid}: trend/visual cannot convert directly to action ({eid})")
            if (
                from_card.get("type") == "visual_promise"
                and to_card.get("type") == "demand"
                and rel == "validates"
            ):
                issues.append(f"{oid}: visual promise cannot validate demand ({eid})")

        raw_actions = [c for c in cards if isinstance(c, dict) and c.get("type") == "action"]
        action_keys: set[tuple[str, str, str]] = set()
        for action in raw_actions:
            aid = action.get("id")
            incoming = [e for e in edges if isinstance(e, dict) and e.get("to") == aid]
            if not any(e.get("relationType") == "converts_to_action" for e in incoming):
                issues.append(f"{oid}: action {aid} missing converts_to_action incoming edge")
            if action.get("status") == "blocked" and not any(e.get("relationType") == "blocks" for e in incoming):
                issues.append(f"{oid}: blocked action {aid} missing blocks edge")
            spec = action.get("actionSpec")
            if not isinstance(spec, dict):
                issues.append(f"{oid}: action {aid} missing actionSpec")
                spec = {}
            else:
                if not spec.get("targetScope"):
                    issues.append(f"{oid}: action {aid} actionSpec.targetScope must not be empty")
                if not spec.get("objective"):
                    issues.append(f"{oid}: action {aid} actionSpec.objective must not be empty")
                if not isinstance(spec.get("evidenceBasis"), list):
                    issues.append(f"{oid}: action {aid} actionSpec.evidenceBasis must be list")
                if action.get("status") == "ready":
                    if not as_list(spec.get("targetObjects")):
                        issues.append(f"{oid}: ready action {aid} must include targetObjects")
                    if not as_list(spec.get("concreteChanges")):
                        issues.append(f"{oid}: ready action {aid} must include concreteChanges")
                if action.get("status") == "blocked" and not as_list(spec.get("blockedBy")):
                    issues.append(f"{oid}: blocked action {aid} must include blockedBy")
            reasoning_path = action.get("reasoningPath")
            if not isinstance(reasoning_path, list) or not reasoning_path:
                issues.append(f"{oid}: action {aid} missing reasoningPath")
            else:
                for step_idx, step in enumerate(reasoning_path):
                    if not isinstance(step, dict):
                        issues.append(f"{oid}: action {aid} reasoningPath[{step_idx}] must be object")
                        continue
                    cid = str(step.get("cardId") or "")
                    if cid not in cards_by_id:
                        issues.append(f"{oid}: action {aid} reasoningPath[{step_idx}] card missing: {cid}")
            key = visible_action_key(action)
            if all(key):
                if key in action_keys:
                    issues.append(f"{oid}: duplicate visible action card {key[0]} / {key[1]} / {key[2]}")
                action_keys.add(key)
        issues.extend(validate_presentation_view_v2(oid=oid, chain=chain, action_card_count=len(raw_actions)))

    qe = report.get("qualityEval") if isinstance(report.get("qualityEval"), dict) else {}
    if qe.get("overallPass") is not True:
        issues.append("qualityEval.overallPass must be true for active report")
    return issues


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Validate opportunity reasoning card report")
    parser.add_argument("--artifact-root", required=True, type=Path)
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    path = args.artifact_root / "opportunity/reasoning_card_report.json"
    if not path.exists():
        print("ERROR: missing opportunity/reasoning_card_report.json")
        sys.exit(1)
    try:
        report = load_json(path)
    except (json.JSONDecodeError, ValueError) as exc:
        print(f"ERROR: {exc}")
        sys.exit(1)
    issues = validate_report(report)
    if issues:
        print("FAIL opportunity-reasoning-report")
        for issue in issues:
            print(f"- {issue}")
        sys.exit(1)
    print(
        "OK opportunity-reasoning-report "
        f"chains={len(as_list(report.get('opportunityChains')))}"
    )


if __name__ == "__main__":
    main()
