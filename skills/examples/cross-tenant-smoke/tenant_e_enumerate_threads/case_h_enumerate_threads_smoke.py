"""Smoke case H: enumerate-threads pool expansion smoke.

Mirrors a healthy single-card upstream (g1) into a fresh work dir, applies
the enumerate-mode mutation (crossInsightDiscoveryPolicy.mode="enumerate"),
then re-runs build_insight_report + build_opportunity_cards + score-gate.

After the chain runs, asserts:
    insight_report.insightThreads.length >= 12
    threads cover >= 4 distinct demands (from 5 total)
    threads cover >= 3 distinct trends (from 5 total)
    any two threads pairwise jaccard(linkedSignalIds ∪ supportingEvidenceIds) <= 0.85
    non-gap threads have non-empty supportingEvidenceIds
    candidate_opportunity_cards.candidateOpportunityCards.length >= 1
    assert_per_card_thread_isolation still holds (no cross-card thread sharing)

This case does NOT require multi-card output (fallbackMode still defaults to
merge_to_primary). Case H2 adds preserve_taxonomy_split + secondary anchor.

Usage:
    python3 case_h_enumerate_threads_smoke.py --upstream <healthy-root> --work <fresh-dir>

Exits 0 when all assertions hold.
"""
from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any

THIS = Path(__file__).resolve()
FIXTURE_DIR = THIS.parent
SKILLS = THIS.parents[3]
MUTATION = FIXTURE_DIR / "apply_enumerate_mode_mutation.py"

CHAIN = [
    ("insight-report", SKILLS / "core" / "insight-report" / "scripts" / "build_insight_report.py"),
    ("opportunity-card", SKILLS / "core" / "opportunity-card" / "scripts" / "build_opportunity_cards.py"),
    ("opportunity-score-gate", SKILLS / "core" / "opportunity-score-gate" / "scripts" / "build_score_gate_result.py"),
]


def load(p: Path) -> Any:
    with p.open(encoding="utf-8") as f:
        return json.load(f)


def fail(msg: str) -> None:
    print(f"FAIL  case-H  {msg}")
    sys.exit(1)


def ok(msg: str) -> None:
    print(f"PASS  case-H  {msg}")


def run(label: str, cmd: list[str]) -> str:
    res = subprocess.run(cmd, capture_output=True, text=True)
    if res.returncode != 0:
        fail(f"{label} exited {res.returncode}\n{res.stdout[-600:]}\n{res.stderr[-600:]}")
    return res.stdout or ""


def reset_derived(work: Path) -> None:
    for pattern in ("insight_report.*", "candidate_opportunity_cards.*"):
        for f in (work / "insight").glob(pattern):
            f.unlink()
    for pattern in ("opportunity_cards.*", "score_gate_result.*"):
        for f in (work / "opportunity").glob(pattern):
            f.unlink()


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--upstream", required=True, type=Path)
    ap.add_argument("--work", required=True, type=Path)
    args = ap.parse_args()

    upstream: Path = args.upstream.resolve()
    work: Path = args.work.resolve()
    if not upstream.is_dir():
        fail(f"upstream not a directory: {upstream}")
    if work.exists():
        shutil.rmtree(work)
    shutil.copytree(upstream, work)
    reset_derived(work)

    run("mutation", [sys.executable, str(MUTATION), "--artifact-root", str(work)])

    for label, script in CHAIN:
        run(f"build {label}", [sys.executable, str(script), "--artifact-root", str(work)])

    report = load(work / "insight" / "insight_report.json")
    threads = report.get("insightThreads") or []
    if len(threads) < 12:
        fail(f"expected >= 12 insightThreads, got {len(threads)}")
    ok(f"insightThreads: N={len(threads)}")

    demand_set = set()
    trend_set = set()
    for t in threads:
        demand_set.update(t.get("linkedDemandSignalIds") or [])
        trend_set.update(t.get("linkedTrendSignalIds") or [])
    if len(demand_set) < 4:
        fail(f"expected >= 4 distinct demands covered, got {len(demand_set)}: {sorted(demand_set)}")
    if len(trend_set) < 3:
        fail(f"expected >= 3 distinct trends covered, got {len(trend_set)}: {sorted(trend_set)}")
    ok(f"demand coverage={len(demand_set)}, trend coverage={len(trend_set)}")

    def thread_signature(thread: dict[str, Any]) -> set[str]:
        sig: set[str] = set()
        for key in ("linkedDemandSignalIds", "linkedTrendSignalIds", "linkedVisualPromiseIds", "linkedShelfSignalIds"):
            sig.update(str(x) for x in (thread.get(key) or []) if str(x))
        sig.update(str(x) for x in (thread.get("supportingEvidenceIds") or []) if str(x))
        return sig

    max_jaccard = 0.0
    pair = None
    for i in range(len(threads)):
        for j in range(i + 1, len(threads)):
            si, sj = thread_signature(threads[i]), thread_signature(threads[j])
            if not si or not sj:
                continue
            jaccard = len(si & sj) / len(si | sj)
            if jaccard > max_jaccard:
                max_jaccard = jaccard
                pair = (threads[i].get("threadId"), threads[j].get("threadId"))
    if max_jaccard > 0.85:
        fail(f"pairwise jaccard {max_jaccard:.3f} > 0.85 for pair={pair}")
    ok(f"pairwise jaccard max={max_jaccard:.3f} <= 0.85")

    for t in threads:
        if t.get("crossStagePattern") in {"gap_or_contradiction"}:
            continue
        if not (t.get("supportingEvidenceIds") or []):
            fail(f"non-gap thread {t.get('threadId')} has empty supportingEvidenceIds")
    ok("non-gap threads have non-empty supportingEvidenceIds")

    candidates = load(work / "insight" / "candidate_opportunity_cards.json")
    cards = candidates.get("candidateOpportunityCards") or []
    if not cards:
        fail("expected >= 1 candidateOpportunityCards, got 0")
    ok(f"candidateOpportunityCards: N={len(cards)}")

    # per-card thread isolation
    used_threads: set[str] = set()
    for card in cards:
        card_threads = set(card.get("linkedInsightThreadIds") or [])
        overlap = used_threads & card_threads
        if overlap:
            fail(f"thread sharing across cards: {overlap}")
        used_threads.update(card_threads)
    ok(f"per-card thread isolation preserved (no cross-card thread sharing)")

    print("OK  case-H enumerate-threads smoke PASS")


if __name__ == "__main__":
    main()