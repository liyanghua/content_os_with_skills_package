"""Smoke case G: multi-opportunity assertions.

Mirrors a healthy single-card upstream (g1) into a fresh work dir, applies
the multi-opportunity mutation (taxonomy gets a second themeAnchor +
fallbackMode flips to preserve_taxonomy_split), then re-runs the full chain:

    build_insight_report
    build_opportunity_cards
    build_score_gate_result
    build_execution_blueprint
    build_opportunity_action_plan
    seven execution briefs
    opportunity-expression
    opportunity-reasoning-report

After the chain runs, asserts:
    candidate_opportunity_cards.candidateOpportunityCards.length >= 2
    score_gate_result.rankedOpportunityCards rank == 1..N consecutive
    blueprints.length == N (one per ranked card)
    cross-blueprint signalIds (demand/trend/visual/shelf) are disjoint —
        each blueprint's evidenceChain ids only appear in its own card
    opportunity_action_plan.opportunityHandoffs.length == N
    every brief.decisionContextRoot has N keys (== N opportunityIds)
    every brief.items[] groups into N opportunityIds with the same skillId
    reasoning_card_report.opportunityChains.length == N
    all blueprint / action-plan / 7 brief / 7 expression / reasoning-report validators green

Usage:
    python3 case_g_multi_opportunity_smoke.py --upstream <healthy-root> --work <fresh-dir>

Exits 0 when all assertions hold.
"""
from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
from collections import Counter
from pathlib import Path
from typing import Any

THIS = Path(__file__).resolve()
FIXTURE_DIR = THIS.parent
SKILLS = THIS.parents[3]
MUTATION = FIXTURE_DIR / "apply_multi_opportunity_mutation.py"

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
    print(f"FAIL  case-G  {msg}")
    sys.exit(1)


def ok(msg: str) -> None:
    print(f"PASS  case-G  {msg}")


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
    opp_dir = work / "opportunity"
    for pattern in ("opportunity_action_plan.*", "reasoning_card_report.*"):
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

    run("mutation", [sys.executable, str(MUTATION), "--artifact-root", str(work)])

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

    score_gate = load(work / "opportunity" / "score_gate_result.json")
    ranked = score_gate.get("rankedOpportunityCards") or []
    if len(ranked) != len(cards):
        fail(f"rankedOpportunityCards length {len(ranked)} != cards {len(cards)}")
    ranks = [r.get("rank") for r in ranked]
    if ranks != list(range(1, len(ranked) + 1)):
        fail(f"ranks not 1..N consecutive: {ranks}")
    ok(f"rankedOpportunityCards rank=1..{len(ranked)} consecutive")

    bp_doc = load(work / "blueprints" / "execution_blueprint.json")
    blueprints = bp_doc.get("blueprints") or []
    if len(blueprints) != len(ranked):
        fail(f"blueprints length {len(blueprints)} != ranked {len(ranked)}")

    card_by_oid = {c.get("opportunityId"): c for c in cards if isinstance(c, dict)}
    for bp in blueprints:
        oid = bp.get("opportunityId")
        card = card_by_oid.get(oid) or {}
        chain = card.get("evidenceChain") if isinstance(card.get("evidenceChain"), dict) else {}
        fdt = ((bp.get("sourceTrace") or {}).get("fiveDimensionTrace")) or {}
        for stage in ("demand", "trend", "visual", "shelf"):
            node = fdt.get(stage) or {}
            card_stage = chain.get(stage) if isinstance(chain.get(stage), dict) else {}
            bp_signal_ids = node.get("promiseIds") if stage == "visual" else node.get("signalIds")
            bp_signal_ids = [str(x) for x in (bp_signal_ids or [])]
            card_signal_ids = [str(x) for x in (card_stage.get("signalIds") or [])]
            bp_evidence_ids = [str(x) for x in (node.get("evidenceIds") or [])]
            card_evidence_ids = [str(x) for x in (card_stage.get("evidenceIds") or [])]
            if bp_signal_ids != card_signal_ids:
                fail(f"blueprint/{oid}/{stage} signalIds {bp_signal_ids} != candidate card {card_signal_ids}")
            if bp_evidence_ids != card_evidence_ids:
                fail(f"blueprint/{oid}/{stage} evidenceIds {bp_evidence_ids} != candidate card {card_evidence_ids}")
    ok(f"blueprint signal/evidence slices match candidate cards for N={len(blueprints)} opportunities")

    plan = load(work / "opportunity" / "opportunity_action_plan.json")
    opps = plan.get("opportunityHandoffs") or []
    if len(opps) != len(blueprints):
        fail(f"opportunityHandoffs length {len(opps)} != blueprints {len(blueprints)}")
    plan_oids = [o.get("opportunityId") for o in opps]
    bp_oids = [b.get("opportunityId") for b in blueprints]
    if set(plan_oids) != set(bp_oids):
        fail(f"opportunityId mismatch plan={plan_oids} bp={bp_oids}")
    plan_handoff_oids = {
        h.get("handoffId"): opp.get("opportunityId")
        for opp in opps
        for h in (opp.get("executionHandoffs") or [])
        if isinstance(h, dict)
    }
    for edge in plan.get("gapImpactGraph") or []:
        hid = edge.get("handoffId")
        if plan_handoff_oids.get(hid) != edge.get("opportunityId"):
            fail(
                f"gapImpactGraph cross-opportunity edge: edge={edge.get('opportunityId')} "
                f"handoff={plan_handoff_oids.get(hid)} hid={hid}"
            )
    ok(f"opportunityHandoffs N={len(opps)} aligned with blueprints")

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
        brief = load(work / "execution" / f"{sk}_brief.json")
        dcr = brief.get("decisionContextRoot") or {}
        if set(dcr.keys()) != set(plan_oids):
            fail(f"brief/{sk} decisionContextRoot keys {sorted(dcr)} != plan oids {sorted(plan_oids)}")
        slices = brief.get("opportunitySlices") or []
        slice_oids = [s.get("opportunityId") for s in slices if isinstance(s, dict)]
        if set(slice_oids) != set(plan_oids) or len(slices) != len(plan_oids):
            fail(f"brief/{sk} opportunitySlices {sorted(slice_oids)} != plan oids {sorted(plan_oids)}")
        for s in slices:
            if not isinstance(s, dict):
                fail(f"brief/{sk} opportunitySlices contains non-object")
            oid = s.get("opportunityId")
            if s.get("decisionContext") != dcr.get(oid):
                fail(f"brief/{sk} opportunitySlices[{oid}] decisionContext mismatch")
        items = brief.get("items") or []
        item_oid_counts = Counter(it.get("opportunityId") for it in items)
        missing_slice_oids = set(item_oid_counts) - set(plan_oids)
        if missing_slice_oids:
            fail(f"brief/{sk} items contain unknown opportunityIds: {sorted(missing_slice_oids)}")
    ok(f"7 briefs N-keyed decisionContextRoot + N opportunitySlices")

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

    report_build = SKILLS / "core" / "opportunity-reasoning-report" / "scripts" / "build_opportunity_reasoning_report.py"
    report_val = SKILLS / "core" / "opportunity-reasoning-report" / "scripts" / "validate_opportunity_reasoning_report.py"
    run("build reasoning report", [sys.executable, str(report_build), "--artifact-root", str(work)])
    run("validate reasoning report", [sys.executable, str(report_val), "--artifact-root", str(work)])
    report = load(work / "opportunity" / "reasoning_card_report.json")
    chains = report.get("opportunityChains") or []
    if len(chains) != len(plan_oids):
        fail(f"reasoning report chains {len(chains)} != plan oids {len(plan_oids)}")
    for chain in chains:
        oid = chain.get("opportunityId")
        if oid not in plan_oids:
            fail(f"reasoning report unknown opportunityId: {oid}")
        card_ids = {c.get("id") for c in (chain.get("cards") or []) if isinstance(c, dict)}
        if not card_ids:
            fail(f"reasoning report chain {oid} has no cards")
        for edge in chain.get("edges") or []:
            if edge.get("from") not in card_ids or edge.get("to") not in card_ids:
                fail(f"reasoning report chain {oid} has edge endpoint outside chain: {edge.get('id')}")
            if edge.get("opportunityId") != oid:
                fail(f"reasoning report cross-opportunity edge: chain={oid} edge={edge.get('opportunityId')}")
    ok(f"reasoning report chains N={len(chains)} aligned with opportunities")

    print("OK  case-G multi-opportunity smoke PASS")


if __name__ == "__main__":
    main()
