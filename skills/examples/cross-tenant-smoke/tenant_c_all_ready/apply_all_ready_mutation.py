"""apply_all_ready_mutation.py

Idempotent mutation script for the all-ready smoke fixture (case F).

Given an artifact-root that already holds a healthy upstream snapshot
(insight + reasoning + opportunity + strategy), mutate just enough fields
so the downstream chain (execution_blueprint -> opportunity_action_plan ->
seven briefs) produces zero materialGaps and qualityEval.overallPass=true.

Mutations are minimal and surgical:
  - reasoning/visual_hypotheses.json
        every visualPromises[*].confidence -> "high"
        every visualPromises[*].missingEvidence -> []
  - reasoning/demand_signals.json
        demandGapReport -> []
  - insight/candidate_opportunity_cards.json + reasoning/* signals
        every candidate gets resolvable trend / visual / shelf refs

Usage:
    python3 apply_all_ready_mutation.py --artifact-root /path/to/tenant_c

Re-running on the same root is safe (idempotent).
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any


def load(p: Path) -> Any:
    with p.open(encoding="utf-8") as f:
        return json.load(f)


def dump(p: Path, payload: Any) -> None:
    with p.open("w", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False, indent=2)


def mutate_visual_hypotheses(root: Path) -> int:
    p = root / "reasoning" / "visual_hypotheses.json"
    if not p.exists():
        return 0
    doc = load(p)
    touched = 0
    for vp in doc.get("visualPromises") or []:
        if vp.get("confidence") != "high":
            vp["confidence"] = "high"
            touched += 1
        if vp.get("missingEvidence"):
            vp["missingEvidence"] = []
            touched += 1
    dump(p, doc)
    return touched


def mutate_demand_signals(root: Path) -> int:
    p = root / "reasoning" / "demand_signals.json"
    if not p.exists():
        return 0
    doc = load(p)
    touched = 0
    if doc.get("demandGapReport"):
        doc["demandGapReport"] = []
        touched += 1
    dump(p, doc)
    return touched


def _cards(root: Path) -> tuple[Path, dict[str, Any], list[dict[str, Any]]]:
    cards_path = root / "insight" / "candidate_opportunity_cards.json"
    doc = load(cards_path)
    cards = doc.get("candidateOpportunityCards") or doc.get("candidateCards") or []
    return cards_path, doc, [card for card in cards if isinstance(card, dict)]


def _fallback_evidence_ids(card: dict[str, Any]) -> list[str]:
    ids: list[str] = []
    for stage in ("demand", "trend", "visual", "shelf"):
        chain = ((card.get("evidenceChain") or {}).get(stage) or {})
        ids.extend(str(item) for item in (chain.get("evidenceIds") or []) if item)
    ids.extend(str(item) for item in (card.get("sourceEvidenceRefs") or []) if item)
    seen: set[str] = set()
    out: list[str] = []
    for item in ids:
        if item not in seen:
            seen.add(item)
            out.append(item)
    return out[:3]


def ensure_candidate_stage_refs(root: Path) -> int:
    cards_path, doc, cards = _cards(root)
    touched = 0
    for index, card in enumerate(cards, start=1):
        oid = str(card.get("opportunityId") or f"opportunity_{index:03d}")
        chain_root = card.setdefault("evidenceChain", {})
        fallback_eids = _fallback_evidence_ids(card)
        for stage, prefix in (("trend", "ts"), ("visual", "vp"), ("shelf", "sf")):
            chain = chain_root.setdefault(stage, {})
            ids = chain.get("signalIds") or chain.get("promiseIds") or []
            if not ids:
                chain["signalIds"] = [f"{prefix}_all_ready_{oid}"]
                touched += 1
            if not chain.get("evidenceIds"):
                chain["evidenceIds"] = fallback_eids
                touched += 1
    dump(cards_path, doc)
    return touched


def synthesize_trend_signals(root: Path) -> int:
    """Materialize a minimal trend_signals.json from card.evidenceChain.trend.

    The all-ready contract: any signalId the card cites in trend.signalIds must
    have a matching upstream trend signal (otherwise the blueprint emits
    trend_signal_unresolved). The shared upstream snapshot omits this file, so
    we synthesize it from the card's own trend evidence chain. Idempotent: if
    the file already exists with non-empty trendSignals it is left untouched.
    """
    cards_path = root / "insight" / "candidate_opportunity_cards.json"
    if not cards_path.exists():
        return 0
    out_path = root / "reasoning" / "trend_signals.json"
    out_path.parent.mkdir(parents=True, exist_ok=True)
    cur = load(out_path) if out_path.exists() else {}
    cards_doc = load(cards_path)
    cards = cards_doc.get("candidateOpportunityCards") or cards_doc.get("candidateCards") or []
    seen: dict[str, dict] = {}
    for signal in cur.get("trendSignals") or []:
        if isinstance(signal, dict) and signal.get("signalId"):
            seen[str(signal.get("signalId"))] = signal
    for card in cards:
        chain = (card.get("evidenceChain") or {}).get("trend") or {}
        ids = chain.get("signalIds") or []
        evidence_ids = chain.get("evidenceIds") or []
        for sid in ids:
            sid_s = str(sid)
            if sid_s in seen:
                continue
            seen[sid_s] = {
                "signalId": sid_s,
                "title": chain.get("title") or sid_s,
                "summary": chain.get("summary") or "",
                "supportingEvidenceIds": list(evidence_ids),
                "status": "available",
            }
    payload = {
        "schemaVersion": "1.0",
        "skillName": "trend-pulse",
        "trendSignals": list(seen.values()),
    }
    dump(out_path, payload)
    return len(seen)


def synthesize_visual_promises(root: Path) -> int:
    cards_path = root / "insight" / "candidate_opportunity_cards.json"
    out_path = root / "reasoning" / "visual_hypotheses.json"
    if not cards_path.exists() or not out_path.exists():
        return 0
    doc = load(out_path)
    cards_doc = load(cards_path)
    cards = cards_doc.get("candidateOpportunityCards") or cards_doc.get("candidateCards") or []
    promises = [item for item in doc.get("visualPromises") or [] if isinstance(item, dict)]
    seen = {str(item.get("promiseId")) for item in promises if item.get("promiseId")}
    added = 0
    for card in cards:
        chain = (card.get("evidenceChain") or {}).get("visual") or {}
        ids = chain.get("signalIds") or chain.get("promiseIds") or []
        evidence_ids = chain.get("evidenceIds") or _fallback_evidence_ids(card)
        for pid in ids:
            pid_s = str(pid)
            if pid_s in seen:
                continue
            promises.append({
                "promiseId": pid_s,
                "promise": "all-ready synthetic visual promise",
                "proofPattern": "all-ready proof available",
                "confidence": "high",
                "missingEvidence": [],
                "supportingEvidenceIds": list(evidence_ids),
            })
            seen.add(pid_s)
            added += 1
    doc["visualPromises"] = promises
    dump(out_path, doc)
    return added


def synthesize_shelf_fit_signals(root: Path) -> int:
    cards_path = root / "insight" / "candidate_opportunity_cards.json"
    out_path = root / "reasoning" / "shelf_fit_report.json"
    if not cards_path.exists() or not out_path.exists():
        return 0
    doc = load(out_path)
    cards_doc = load(cards_path)
    cards = cards_doc.get("candidateOpportunityCards") or cards_doc.get("candidateCards") or []
    signals = [item for item in doc.get("shelfFitSignals") or [] if isinstance(item, dict)]
    seen = {str(item.get("signalId")) for item in signals if item.get("signalId")}
    added = 0
    for card in cards:
        chain = (card.get("evidenceChain") or {}).get("shelf") or {}
        ids = chain.get("signalIds") or []
        evidence_ids = chain.get("evidenceIds") or _fallback_evidence_ids(card)
        for sid in ids:
            sid_s = str(sid)
            if sid_s in seen:
                continue
            signals.append({
                "signalId": sid_s,
                "businessMeaning": "all-ready synthetic shelf fit signal",
                "competitorShelfFit": "strong",
                "ownShelfFit": "strong",
                "priceBandFit": "strong",
                "skuFit": "strong",
                "mainImageProof": "strong",
                "reviewProof": "strong",
                "linkStructureFit": "strong",
                "supportingEvidenceIds": list(evidence_ids),
                "enterpriseGap": [],
                "shelfGaps": [],
                "recommendedFixes": [],
            })
            seen.add(sid_s)
            added += 1
    doc["shelfFitSignals"] = signals
    dump(out_path, doc)
    return added


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--artifact-root", required=True, type=Path)
    args = ap.parse_args()
    root: Path = args.artifact_root.resolve()
    if not root.is_dir():
        raise SystemExit(f"artifact-root not a directory: {root}")
    c = ensure_candidate_stage_refs(root)
    v = mutate_visual_hypotheses(root)
    sv = synthesize_visual_promises(root)
    d = mutate_demand_signals(root)
    t = synthesize_trend_signals(root)
    sf = synthesize_shelf_fit_signals(root)
    print(
        "OK  all-ready mutation applied  "
        f"candidate_refs={c} visual_touches={v} visual_signals={sv} "
        f"demand_touches={d} trend_signals={t} shelf_signals={sf}  root={root}"
    )


if __name__ == "__main__":
    main()
