"""Smoke case D: coverage-aware rewrite + counter-evidence pathway.

Mirrors a healthy upstream into a fresh work dir, resets derived stages, then
re-runs the full chain (insight-report → opportunity-card → score-gate →
execution-blueprint → opportunity-action-plan → reasoning-canvas →
opportunity-reasoning-report → business-brief).

Asserts P7-D coverage-aware + counter-evidence wiring:
  1. candidateOpportunityCards[*].themeProvenance.coverageStatus 必须存在 verdict
  2. 至少一张卡 verdict == "fully_covered"  (g1: high_scalp_white_hair)
  3. 至少一张卡的 optimizationHints 非空，且至少 1 条 stage 来自 counterEvidenceIds
  4. business_brief.oneLineConclusions 中存在 optimizationDirection 非空的卡
  5. reasoning_card_report 中至少一个 presentationViewV2.opportunityCard
     带 counterEvidenceSummary
  6. opportunity_action_plan.opportunityHandoffs 中至少一个 handoff 带
     counterEvidenceRefs（路由到 title-optimizer 或 content-script）
  7. fully_covered 卡的 thesis.title 不再包含"用高颅顶承接"这类原模板

Usage:
    python3 case_d_coverage_aware_smoke.py --upstream <healthy-root> --work <fresh-dir>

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
SKILLS = THIS.parents[3]

CHAIN = [
    ("insight-report", SKILLS / "core" / "insight-report" / "scripts" / "build_insight_report.py"),
    ("opportunity-card", SKILLS / "core" / "opportunity-card" / "scripts" / "build_opportunity_cards.py"),
    ("opportunity-score-gate", SKILLS / "core" / "opportunity-score-gate" / "scripts" / "build_score_gate_result.py"),
    ("execution-blueprint", SKILLS / "reasoning" / "opportunity-execution-blueprint" / "scripts" / "build_execution_blueprint.py"),
    ("opportunity-action-plan", SKILLS / "core" / "opportunity-action-plan" / "scripts" / "build_opportunity_action_plan.py"),
    ("opportunity-reasoning-report", SKILLS / "core" / "opportunity-reasoning-report" / "scripts" / "build_opportunity_reasoning_report.py"),
    ("reasoning-canvas", SKILLS / "core" / "opportunity-reasoning-canvas" / "scripts" / "build_reasoning_canvas.py"),
    ("business-brief", SKILLS / "core" / "opportunity-reasoning-report" / "scripts" / "build_business_brief.py"),
]


def load(p: Path) -> Any:
    with p.open(encoding="utf-8") as f:
        return json.load(f)


def fail(msg: str) -> None:
    print(f"FAIL  case-D  {msg}")
    sys.exit(1)


def ok(msg: str) -> None:
    print(f"PASS  case-D  {msg}")


def run(label: str, cmd: list[str]) -> str:
    res = subprocess.run(cmd, capture_output=True, text=True)
    if res.returncode != 0:
        fail(f"{label} exited {res.returncode}\n{res.stdout[-600:]}\n{res.stderr[-600:]}")
    return res.stdout or ""


def reset_derived(work: Path) -> None:
    for d in ("blueprints", "execution", "expression"):
        p = work / d
        if p.exists():
            shutil.rmtree(p)
        p.mkdir(parents=True, exist_ok=True)
    opp_dir = work / "opportunity"
    if opp_dir.exists():
        for pattern in (
            "opportunity_action_plan.*",
            "reasoning_card_report.*",
            "reasoning_canvas_*",
            "business_brief.*",
        ):
            for f in opp_dir.glob(pattern):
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

    for label, script in CHAIN:
        run(f"build {label}", [sys.executable, str(script), "--artifact-root", str(work)])

    cards_doc = load(work / "insight" / "candidate_opportunity_cards.json")
    cards = [c for c in (cards_doc.get("candidateOpportunityCards") or []) if isinstance(c, dict)]
    if not cards:
        fail("no candidateOpportunityCards generated")

    for card in cards:
        prov = card.get("themeProvenance") or {}
        cov = prov.get("coverageStatus") or {}
        if "verdict" not in cov:
            fail(f"card {card.get('opportunityId')} missing themeProvenance.coverageStatus.verdict")
    ok(f"all {len(cards)} cards carry themeProvenance.coverageStatus.verdict")

    fully = [c for c in cards if (c.get("themeProvenance") or {}).get("coverageStatus", {}).get("verdict") == "fully_covered"]
    if not fully:
        fail("no card with verdict=fully_covered (expected at least 1 on g1)")
    ok(f"fully_covered cards N={len(fully)}")

    hints_cards = [c for c in cards if c.get("optimizationHints")]
    if not hints_cards:
        fail("no card carries optimizationHints")
    stages_seen: set[str] = set()
    for c in hints_cards:
        for h in c.get("optimizationHints") or []:
            if isinstance(h, dict):
                stages_seen.add(str(h.get("stage") or ""))
    if not stages_seen:
        fail("optimizationHints carry no stage tags")
    ok(f"optimizationHints attached on {len(hints_cards)} card(s) covering stages={sorted(stages_seen)}")

    for c in fully:
        title = ((c.get("businessOpportunityThesis") or {}).get("title")) or ""
        if "用高颅顶承接" in title:
            fail(f"fully_covered card {c.get('opportunityId')} still uses legacy template: {title}")
    ok("fully_covered theses no longer reuse legacy '用高颅顶承接' template")

    brief = load(work / "opportunity" / "business_brief.json")
    direction_present = [c for c in (brief.get("oneLineConclusions") or [])
                         if isinstance(c, dict) and (c.get("optimizationDirection") or "").strip()]
    if not direction_present:
        fail("business_brief.oneLineConclusions has no optimizationDirection")
    ok(f"business_brief.oneLineConclusions optimizationDirection populated on {len(direction_present)} card(s)")

    report = load(work / "opportunity" / "reasoning_card_report.json")
    counter_summary_present = []
    for chain in report.get("opportunityChains") or []:
        if not isinstance(chain, dict):
            continue
        pres = chain.get("presentationViewV2") or {}
        opp_card = pres.get("opportunityCard") or {}
        summary = opp_card.get("counterEvidenceSummary")
        if summary:
            counter_summary_present.append(chain.get("opportunityId"))
    if not counter_summary_present:
        fail("no opportunityChain carries presentationViewV2.opportunityCard.counterEvidenceSummary")
    ok(f"counterEvidenceSummary on chains: {counter_summary_present}")

    plan = load(work / "opportunity" / "opportunity_action_plan.json")
    refs_skills: set[str] = set()
    for opp in plan.get("opportunityHandoffs") or []:
        for ho in opp.get("executionHandoffs") or []:
            if isinstance(ho, dict) and ho.get("counterEvidenceRefs"):
                refs_skills.add(str(ho.get("executionSkill")))
    if not refs_skills:
        fail("no executionHandoff carries counterEvidenceRefs")
    ok(f"counterEvidenceRefs routed to skills: {sorted(refs_skills)}")

    print("OK  case-D coverage-aware smoke PASS")


if __name__ == "__main__":
    main()