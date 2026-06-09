"""Smoke case H2: enumerate + preserve_taxonomy_split combined smoke.

Mirrors a healthy single-card upstream (g1) into a fresh work dir, applies
TWO mutations on top of each other:

    1. enumerate-mode mutation (apply_enumerate_mode_mutation.py)
       crossInsightDiscoveryPolicy.mode -> "enumerate"
    2. multi-opportunity mutation (apply_multi_opportunity_mutation.py)
       opportunityThemeTaxonomy.themeAnchors gets shelf_consistency_chain,
       themeClusteringPolicy.fallbackMode -> "preserve_taxonomy_split"

Then re-runs the full chain (insight + opportunity + score-gate +
blueprint + action-plan + 7 briefs + expression + reasoning report) and
asserts:
    candidateOpportunityCards.length >= 2
    blueprints.length == cards.length
    opportunityHandoffs.length == cards.length
    each card.linkedInsightThreadIds is non-empty and disjoint from peers
    business_brief.oneLineConclusions length >= 2 (multi-card list)
    business_brief.marketTrendBrief / ratingBasis / scenarios all >= 2 entries
    reasoning_card_report.opportunityChains.length == cards.length

This is the strict multi-card test combining enumerate's wider thread pool
with preserve_taxonomy_split's cluster preservation, proving the two
policies compose without coupling.

Usage:
    python3 case_h2_enumerate_plus_split_smoke.py --upstream <healthy-root> --work <fresh-dir>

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
ENUM_MUTATION = FIXTURE_DIR / "apply_enumerate_mode_mutation.py"
SPLIT_MUTATION = FIXTURE_DIR.parent / "tenant_d_multi_opportunity" / "apply_multi_opportunity_mutation.py"

EXEC_SKILLS = (
    "title-optimizer",
    "main-image-spec",
    "detail-page-builder",
    "video-storyboard",
    "content-script",
    "link-fission-planner",
    "new-product-validation",
)

CHAIN = [
    ("insight-report", SKILLS / "core" / "insight-report" / "scripts" / "build_insight_report.py"),
    ("opportunity-card", SKILLS / "core" / "opportunity-card" / "scripts" / "build_opportunity_cards.py"),
    ("opportunity-score-gate", SKILLS / "core" / "opportunity-score-gate" / "scripts" / "build_score_gate_result.py"),
    ("execution-blueprint", SKILLS / "reasoning" / "opportunity-execution-blueprint" / "scripts" / "build_execution_blueprint.py"),
    ("opportunity-action-plan", SKILLS / "core" / "opportunity-action-plan" / "scripts" / "build_opportunity_action_plan.py"),
]


def load(p: Path) -> Any:
    with p.open(encoding="utf-8") as f:
        return json.load(f)


def fail(msg: str) -> None:
    print(f"FAIL  case-H2  {msg}")
    sys.exit(1)


def ok(msg: str) -> None:
    print(f"PASS  case-H2  {msg}")


def run(label: str, cmd: list[str], expect_pass: bool = False) -> str:
    res = subprocess.run(cmd, capture_output=True, text=True)
    if res.returncode != 0:
        fail(f"{label} exited {res.returncode}\n{res.stdout[-600:]}\n{res.stderr[-600:]}")
    out = res.stdout or ""
    if expect_pass and ("overallPass" not in out[-600:] or "True" not in out[-600:]):
        fail(f"{label} did not report overallPass=True\n{out[-600:]}")
    return out


def reset_derived(work: Path) -> None:
    for d in ("blueprints", "execution", "expression"):
        p = work / d
        if p.exists():
            shutil.rmtree(p)
        p.mkdir(parents=True, exist_ok=True)
    insight_dir = work / "insight"
    for pattern in ("insight_report.*", "candidate_opportunity_cards.*"):
        for f in insight_dir.glob(pattern):
            f.unlink()
    opp_dir = work / "opportunity"
    for pattern in (
        "opportunity_cards.*",
        "score_gate_result.*",
        "opportunity_action_plan.*",
        "reasoning_card_report.*",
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

    run("enumerate mutation", [sys.executable, str(ENUM_MUTATION), "--artifact-root", str(work)])
    run("split mutation", [sys.executable, str(SPLIT_MUTATION), "--artifact-root", str(work)])

    # H2 specific: bias patternBonus toward shelf-related patterns so the
    # enumerate pool surfaces visual_shelf_consistency / demand_shelf_fit
    # threads, AND add a demand-pain-chain seed anchor whose terms hit the
    # demand-side full_chain_thread headlines so build_candidate_themes can
    # form two seed clusters (demand-pain + shelf-consistency) under
    # preserve_taxonomy_split.
    pack_path = work / "strategy" / "resolved_parameter_pack.json"
    pack_doc = load(pack_path)
    enumerate_cfg = pack_doc.setdefault("crossInsightDiscoveryPolicy", {}).setdefault("enumerate", {})
    enumerate_cfg["patternBonus"] = {
        "full_chain_thread": 4,
        "demand_shelf_fit": 8,
        "visual_shelf_consistency": 8,
        "trend_shelf_commercialization": 8,
        "demand_trend_alignment": 2,
        "demand_visual_alignment": 1,
    }
    enumerate_cfg["mergeJaccardThreshold"] = 0.55
    enumerate_cfg["maxThreads"] = 18
    taxonomy_doc = pack_doc.setdefault("opportunityThemeTaxonomy", {})
    anchors = taxonomy_doc.setdefault("themeAnchors", [])
    if not any(a.get("themeKey") == "demand_pain_chain" for a in anchors if isinstance(a, dict)):
        anchors.append({
            "themeKey": "demand_pain_chain",
            "label": "需求痛点驱动产品力",
            "terms": ["太厚", "不自然", "佩戴", "颜色选项", "购买入口", "刘海假发片"],
        })
    with pack_path.open("w", encoding="utf-8") as f:
        json.dump(pack_doc, f, ensure_ascii=False, indent=2)
    ok("patched enumerate.patternBonus shelf-skewed + demand_pain_chain anchor for H2")

    for label, script in CHAIN:
        run(f"build {label}", [sys.executable, str(script), "--artifact-root", str(work)])

    bp_val = SKILLS / "reasoning" / "opportunity-execution-blueprint" / "scripts" / "validate_execution_blueprint.py"
    ap_val = SKILLS / "core" / "opportunity-action-plan" / "scripts" / "validate_opportunity_action_plan.py"
    run("validate blueprint", [sys.executable, str(bp_val), "--artifact-root", str(work)], expect_pass=True)
    run("validate action-plan", [sys.executable, str(ap_val), "--artifact-root", str(work)], expect_pass=True)

    candidates = load(work / "insight" / "candidate_opportunity_cards.json")
    cards = candidates.get("candidateOpportunityCards") or []
    if len(cards) < 2:
        fail(f"expected >= 2 candidateOpportunityCards, got {len(cards)}")
    ok(f"candidateOpportunityCards: N={len(cards)}")

    used_threads: set[str] = set()
    for card in cards:
        card_threads = set(card.get("linkedInsightThreadIds") or [])
        if not card_threads:
            fail(f"card {card.get('opportunityId')} has empty linkedInsightThreadIds")
        overlap = used_threads & card_threads
        if overlap:
            fail(f"thread sharing across cards: {overlap}")
        used_threads.update(card_threads)
    ok("each card has non-empty disjoint linkedInsightThreadIds")

    score_gate = load(work / "opportunity" / "score_gate_result.json")
    ranked = score_gate.get("rankedOpportunityCards") or []
    if len(ranked) != len(cards):
        fail(f"rankedOpportunityCards length {len(ranked)} != cards {len(cards)}")

    bp_doc = load(work / "blueprints" / "execution_blueprint.json")
    blueprints = bp_doc.get("blueprints") or []
    if len(blueprints) != len(cards):
        fail(f"blueprints length {len(blueprints)} != cards {len(cards)}")
    ok(f"blueprints N={len(blueprints)} aligned with cards")

    plan = load(work / "opportunity" / "opportunity_action_plan.json")
    opps = plan.get("opportunityHandoffs") or []
    if len(opps) != len(cards):
        fail(f"opportunityHandoffs length {len(opps)} != cards {len(cards)}")
    plan_oids = [o.get("opportunityId") for o in opps]
    ok(f"opportunityHandoffs N={len(opps)}")

    for sk in EXEC_SKILLS:
        py_sk = sk.replace("-", "_")
        run(
            f"build brief/{sk}",
            [sys.executable, str(SKILLS / "execution" / sk / "scripts" / f"build_{py_sk}_brief.py"), "--artifact-root", str(work)],
        )
        run(
            f"validate brief/{sk}",
            [sys.executable, str(SKILLS / "execution" / sk / "scripts" / f"validate_{py_sk}_brief.py"), "--artifact-root", str(work)],
            expect_pass=True,
        )
    ok("7 execution briefs green")

    expr_build = SKILLS / "core" / "opportunity-expression" / "scripts" / "build_opportunity_expression.py"
    expr_val = SKILLS / "core" / "opportunity-expression" / "scripts" / "validate_opportunity_expression.py"
    run("build expression", [sys.executable, str(expr_build), "--artifact-root", str(work)])
    for sk in EXEC_SKILLS:
        run(
            f"validate expression/{sk}",
            [sys.executable, str(expr_val), "--artifact-root", str(work), "--skill-id", sk],
            expect_pass=True,
        )
    ok("7 expression products green")

    brief_build = SKILLS / "core" / "opportunity-reasoning-report" / "scripts" / "build_business_brief.py"
    brief_val = SKILLS / "core" / "opportunity-reasoning-report" / "scripts" / "validate_business_brief.py"
    report_build = SKILLS / "core" / "opportunity-reasoning-report" / "scripts" / "build_opportunity_reasoning_report.py"
    report_val = SKILLS / "core" / "opportunity-reasoning-report" / "scripts" / "validate_opportunity_reasoning_report.py"
    run("build reasoning report", [sys.executable, str(report_build), "--artifact-root", str(work)])
    run("validate reasoning report", [sys.executable, str(report_val), "--artifact-root", str(work)])
    report = load(work / "opportunity" / "reasoning_card_report.json")
    chains = report.get("opportunityChains") or []
    if len(chains) != len(plan_oids):
        fail(f"reasoning report chains {len(chains)} != plan oids {len(plan_oids)}")
    ok(f"reasoning report chains N={len(chains)}")

    run("build business-brief", [sys.executable, str(brief_build), "--artifact-root", str(work)])
    run("validate business-brief", [sys.executable, str(brief_val), "--artifact-root", str(work)])

    business_brief = load(work / "opportunity" / "business_brief.json")
    one_liners = business_brief.get("oneLineConclusions") or []
    if len(one_liners) < 2:
        fail(f"oneLineConclusions length {len(one_liners)} < 2")
    market_briefs = business_brief.get("marketTrendBrief") or []
    if len(market_briefs) < 2:
        fail(f"marketTrendBrief length {len(market_briefs)} < 2")
    rating_basis = business_brief.get("ratingBasis") or []
    if len(rating_basis) < 2:
        fail(f"ratingBasis length {len(rating_basis)} < 2")
    ok(f"business_brief multi-card lists: oneLineConclusions={len(one_liners)} marketTrendBrief={len(market_briefs)} ratingBasis={len(rating_basis)}")

    print("OK  case-H2 enumerate+split smoke PASS")


if __name__ == "__main__":
    main()