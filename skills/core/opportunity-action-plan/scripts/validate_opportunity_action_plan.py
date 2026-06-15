#!/usr/bin/env python3
"""Validate opportunity_action_plan.json structural integrity.

Checks:
  - shape: required top-level keys present
  - opportunityHandoffs[*].executionHandoffs[*] reference a known executionSkill
  - status ∈ {ready, blocked, skipped}; priorityHint ∈ {P0, P1, P2}
  - blocked entries must list at least one blockedReasons[*]
  - scenarioRef points at blueprints/execution_blueprint.json (file exists when --strict)
  - inputRefs paths exist on disk
  - gapImpactGraph entries match handoff status table; handoffGapIndex keys
    are real handoffIds
  - qualityEval.derivation must be b1_superset and
    issueCount/warningCount/score/overallPass must exactly match the B1
    derivation over gapImpactGraph + materialGapsRollup:
      issues   = blocked × high × blocks
      warnings = ready × high × degrades ∪ dimension_fact_missing
    This is the contract that prevents qualityEval from being hardcoded
    fake-green.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

KNOWN_SKILLS = {
    "title-optimizer", "main-image-spec", "detail-page-builder",
    "video-storyboard", "content-script", "link-fission-planner",
    "new-product-validation",
}
VALID_STATUS = {"ready", "blocked", "skipped"}
VALID_PRIORITY = {"P0", "P1", "P2"}
VALID_STAGE = {"shelf", "content", "both"}
VALID_ACTION_READINESS = {"action_ready", "proof_ready", "data_needed", "blocked"}


def load_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def contains_key(node: Any, forbidden_keys: set[str]) -> bool:
    if isinstance(node, dict):
        if any(key in forbidden_keys for key in node):
            return True
        return any(contains_key(value, forbidden_keys) for value in node.values())
    if isinstance(node, list):
        return any(contains_key(item, forbidden_keys) for item in node)
    return False


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--artifact-root", required=True, type=Path)
    ap.add_argument("--strict", action="store_true",
                    help="treat warnings as failures and verify on-disk refs")
    args = ap.parse_args()

    plan_path = args.artifact_root / "opportunity" / "opportunity_action_plan.json"
    if not plan_path.exists():
        print(f"FAIL  missing {plan_path}", file=sys.stderr)
        sys.exit(2)

    plan = load_json(plan_path)
    action_quality_path = args.artifact_root / "opportunity" / "action_quality_report.json"
    action_readiness_by_id: dict[str, str] = {}
    if action_quality_path.exists():
        try:
            action_quality = load_json(action_quality_path)
            action_readiness_by_id = {
                str(item.get("actionId")): str(item.get("readiness"))
                for item in (action_quality.get("actions") or [])
                if isinstance(item, dict) and item.get("actionId")
            }
        except Exception:
            action_readiness_by_id = {}

    issues: list[str] = []
    warnings: list[str] = []

    legacy_top_keys = {"actionPlans", "selectedOpportunityIds", "actions"}
    legacy_nested_keys = {"executionBrief", "heroCopyDrafts", "briefRole"}
    present_top = sorted(key for key in legacy_top_keys if key in plan)
    if present_top or contains_key(plan, legacy_nested_keys):
        issues.append(
            "legacy schema is not allowed in active opportunity_action_plan.json "
            f"(topLevel={present_top or []}, nested={sorted(legacy_nested_keys)})"
        )

    for key in ("taskId", "skillName", "createdAt", "inputRefs",
                "opportunityHandoffs", "qualityEval"):
        if key not in plan:
            issues.append(f"missing top-level key: {key}")

    refs = plan.get("inputRefs") or {}
    for label, ref in refs.items():
        if label == "artifactRoot":
            continue
        if ref and not Path(ref).exists():
            (issues if args.strict else warnings).append(
                f"inputRefs.{label} not found on disk: {ref}"
            )

    ready = blocked = skipped = 0
    seen_handoff_ids: set[str] = set()

    rollup_gap_ids: set[str] = set()
    edge_gap_ids: set[str] = set()
    index_gap_ids: set[str] = set()

    for opp in plan.get("opportunityHandoffs") or []:
        oid = opp.get("opportunityId") or "<unknown>"

        if not opp.get("scoreSnapshotRef"):
            issues.append(f"[{oid}] opportunityHandoffs missing scoreSnapshotRef")
        if not opp.get("fiveDimensionTraceRef"):
            issues.append(f"[{oid}] opportunityHandoffs missing fiveDimensionTraceRef")
        tcr = opp.get("traceCoverageRollup")
        if not isinstance(tcr, dict):
            issues.append(f"[{oid}] opportunityHandoffs.traceCoverageRollup must be object")

        for ho in opp.get("executionHandoffs") or []:
            hid = ho.get("handoffId") or "<unknown>"
            if hid in seen_handoff_ids:
                issues.append(f"duplicate handoffId: {hid}")
            seen_handoff_ids.add(hid)

            sk = ho.get("executionSkill")
            if sk not in KNOWN_SKILLS:
                issues.append(f"[{oid}/{hid}] unknown executionSkill: {sk}")

            if ho.get("executionStage") not in VALID_STAGE:
                issues.append(f"[{oid}/{hid}] invalid executionStage: {ho.get('executionStage')}")

            st = ho.get("status")
            if st not in VALID_STATUS:
                issues.append(f"[{oid}/{hid}] invalid status: {st}")

            pr = ho.get("priorityHint")
            if pr not in VALID_PRIORITY:
                issues.append(f"[{oid}/{hid}] invalid priorityHint: {pr}")

            if st == "ready":
                ready += 1
                if ho.get("blockedReasons"):
                    issues.append(f"[{oid}/{hid}] ready handoff carries blockedReasons")
            elif st == "blocked":
                blocked += 1
                if not ho.get("blockedReasons"):
                    issues.append(f"[{oid}/{hid}] blocked handoff has empty blockedReasons")
            elif st == "skipped":
                skipped += 1

            sref = ho.get("scenarioRef") or ""
            if not sref.startswith("blueprints/execution_blueprint.json"):
                warnings.append(f"[{oid}/{hid}] scenarioRef does not point at blueprint: {sref}")

            inputs = ho.get("inputs") or {}
            if "requires" not in inputs or not isinstance(inputs["requires"], list):
                issues.append(f"[{oid}/{hid}] inputs.requires missing or not a list")
            action_id = ho.get("actionId")
            if action_id:
                if "actionCandidatePtr" not in inputs:
                    issues.append(f"[{oid}/{hid}] action-linked handoff missing inputs.actionCandidatePtr")
                if "actionQualityPtr" not in inputs:
                    issues.append(f"[{oid}/{hid}] action-linked handoff missing inputs.actionQualityPtr")
                readiness = ho.get("actionReadiness")
                if readiness not in VALID_ACTION_READINESS:
                    issues.append(f"[{oid}/{hid}] invalid actionReadiness: {readiness}")
                expected_readiness = action_readiness_by_id.get(str(action_id))
                if expected_readiness and readiness != expected_readiness:
                    issues.append(
                        f"[{oid}/{hid}] actionReadiness mismatch with action_quality_report: "
                        f"declared={readiness} expected={expected_readiness}"
                    )

            tc = ho.get("traceCoverage")
            if not isinstance(tc, dict):
                issues.append(f"[{oid}/{hid}] traceCoverage missing or not an object")
            else:
                if not isinstance(tc.get("requiredDimensions"), list):
                    issues.append(f"[{oid}/{hid}] traceCoverage.requiredDimensions must be a list")
                if not isinstance(tc.get("contextDimensions"), list):
                    issues.append(f"[{oid}/{hid}] traceCoverage.contextDimensions must be a list")

            for gi, ref in enumerate(ho.get("materialGapRefs") or []):
                if not isinstance(ref, dict):
                    continue
                if not (isinstance(ref.get("gapId"), str) and ref["gapId"].strip()):
                    issues.append(
                        f"[{oid}/{hid}].materialGapRefs[{gi}].gapId must be non-empty"
                    )
                if not (isinstance(ref.get("severitySource"), str) and ref["severitySource"].strip()):
                    issues.append(
                        f"[{oid}/{hid}].materialGapRefs[{gi}].severitySource must be non-empty"
                    )

    tallies = plan.get("handoffTallies") or {}
    for label, expected in (("ready", ready), ("blocked", blocked), ("skipped", skipped)):
        if tallies.get(label) != expected:
            issues.append(
                f"handoffTallies.{label} mismatch: declared={tallies.get(label)} actual={expected}"
            )

    qe = plan.get("qualityEval") or {}
    if qe.get("derivation") != "b1_superset":
        issues.append(
            f"qualityEval.derivation must be 'b1_superset', got {qe.get('derivation')!r}"
        )
    if qe.get("issueCount", 0) != 0 and not qe.get("issues"):
        issues.append("qualityEval.issueCount > 0 but issues list empty")

    edges = plan.get("gapImpactGraph") or []
    handoff_index = plan.get("handoffGapIndex") or {}

    handoff_status = {
        ho.get("handoffId"): ho.get("status")
        for opp in plan.get("opportunityHandoffs") or []
        for ho in opp.get("executionHandoffs") or []
    }

    expected_issues = 0
    expected_warns = 0
    seen_issue: set[tuple[str, str, str]] = set()
    seen_warn: set[tuple[str, str, str]] = set()

    for e in edges:
        if not isinstance(e, dict):
            issues.append("gapImpactGraph entry is not an object")
            continue
        for k in ("opportunityId", "gapId", "gapType", "severity", "handoffId", "executionSkill", "mode", "handoffStatus"):
            if k not in e:
                issues.append(f"gapImpactGraph entry missing key: {k}")
        if isinstance(e.get("gapId"), str):
            edge_gap_ids.add(e["gapId"])

        hid = e.get("handoffId")
        live = handoff_status.get(hid)
        if live is not None and e.get("handoffStatus") != live:
            issues.append(
                f"gapImpactGraph[{hid}/{e.get('gapType')}] handoffStatus mismatch: "
                f"declared={e.get('handoffStatus')} actual={live}"
            )

        sev = e.get("severity")
        mode = e.get("mode")
        status = e.get("handoffStatus")
        key = (hid or "", e.get("gapType") or "", mode or "")
        if sev == "high" and mode == "blocks" and status == "blocked":
            if key not in seen_issue:
                seen_issue.add(key)
                expected_issues += 1
        elif sev == "high" and mode == "degrades" and status == "ready":
            if key not in seen_warn:
                seen_warn.add(key)
                expected_warns += 1

    seen_dimension_fact_gaps: set[str] = set()
    for gap in plan.get("materialGapsRollup") or []:
        if not isinstance(gap, dict):
            continue
        if (gap.get("gapType") or gap.get("kind")) != "dimension_fact_missing":
            continue
        gid = str(gap.get("gapId") or gap.get("sourceRef") or gap.get("missingFieldPath") or "")
        if gid in seen_dimension_fact_gaps:
            continue
        seen_dimension_fact_gaps.add(gid)
        expected_warns += 1

    declared_issue_count = qe.get("issueCount", 0)
    declared_warn_count = qe.get("warningCount", 0)
    if declared_issue_count != expected_issues:
        issues.append(
            f"qualityEval.issueCount mismatch: declared={declared_issue_count} "
            f"derived-from-graph={expected_issues}"
        )
    if declared_warn_count != expected_warns:
        issues.append(
            f"qualityEval.warningCount mismatch: declared={declared_warn_count} "
            f"derived-b1={expected_warns}"
        )

    expected_score = max(0, 100 - 25 * expected_issues - 5 * expected_warns)
    if qe.get("score") not in (None, expected_score):
        issues.append(
            f"qualityEval.score mismatch: declared={qe.get('score')} "
            f"derived={expected_score}"
        )

    expected_pass = expected_issues == 0
    if qe.get("overallPass") is not expected_pass:
        issues.append(
            f"qualityEval.overallPass mismatch: declared={qe.get('overallPass')} "
            f"derived-b1={expected_pass}"
        )

    for hid, edges_for in handoff_index.items():
        if hid not in handoff_status:
            issues.append(f"handoffGapIndex references unknown handoffId: {hid}")
        if not isinstance(edges_for, list):
            issues.append(f"handoffGapIndex[{hid}] is not a list")
            continue
        for gi, ref in enumerate(edges_for):
            if isinstance(ref, dict) and isinstance(ref.get("gapId"), str):
                index_gap_ids.add(ref["gapId"])
            else:
                issues.append(f"handoffGapIndex[{hid}][{gi}] missing gapId")

    opportunity_count = len(plan.get("opportunityHandoffs") or [])
    if opportunity_count >= 2:
        opp_ids_in_handoffs = set()
        opp_ids_in_edges = set()
        opp_ids_in_gaps = set()
        for opp in plan.get("opportunityHandoffs") or []:
            oid = str(opp.get("opportunityId") or "")
            if oid:
                opp_ids_in_handoffs.add(oid)
        for edge in edges:
            oid = str(edge.get("opportunityId") or "")
            if oid:
                opp_ids_in_edges.add(oid)
        for gap in plan.get("materialGapsRollup") or []:
            oid = str(gap.get("opportunityId") or "")
            if oid:
                opp_ids_in_gaps.add(oid)
        if edges and opp_ids_in_handoffs != opp_ids_in_edges:
            issues.append(
                f"opportunityId set mismatch: handoffs={sorted(opp_ids_in_handoffs)} "
                f"vs gapImpactGraph={sorted(opp_ids_in_edges)}"
            )
        if (plan.get("materialGapsRollup") or []) and opp_ids_in_handoffs != opp_ids_in_gaps:
            issues.append(
                f"opportunityId set mismatch: handoffs={sorted(opp_ids_in_handoffs)} "
                f"vs materialGapsRollup={sorted(opp_ids_in_gaps)}"
            )
        for edge in edges:
            oid_edge = str(edge.get("opportunityId") or "")
            hid_edge = str(edge.get("handoffId") or "")
            if "__" in hid_edge:
                oid_from_hid = hid_edge.split("__", 1)[0]
                if oid_edge and oid_from_hid and oid_edge != oid_from_hid:
                    issues.append(
                        f"gapImpactGraph edge crosses opportunity boundary: "
                        f"edge.opportunityId={oid_edge} but handoffId prefix={oid_from_hid}"
                    )

    handoff_index_by_opp = plan.get("handoffGapIndexByOpportunity") or {}
    if isinstance(handoff_index_by_opp, dict) and handoff_index_by_opp:
        opp_ids_in_handoffs = {
            str(opp.get("opportunityId") or "")
            for opp in plan.get("opportunityHandoffs") or []
            if opp.get("opportunityId")
        }
        bucket_oids = {str(k) for k in handoff_index_by_opp.keys()}
        if bucket_oids != opp_ids_in_handoffs and opp_ids_in_handoffs:
            issues.append(
                f"handoffGapIndexByOpportunity bucket opportunityIds {sorted(bucket_oids)} "
                f"do not match opportunityHandoffs {sorted(opp_ids_in_handoffs)}"
            )
        for bucket_oid, bucket in handoff_index_by_opp.items():
            if not isinstance(bucket, dict):
                issues.append(
                    f"handoffGapIndexByOpportunity[{bucket_oid}] is not an object"
                )
                continue
            for composite_key, entries in bucket.items():
                if not isinstance(composite_key, str) or "::" not in composite_key:
                    issues.append(
                        f"handoffGapIndexByOpportunity[{bucket_oid}] key '{composite_key}' "
                        f"must follow '<opportunityId>::<skillId>'"
                    )
                    continue
                key_oid, key_skill = composite_key.split("::", 1)
                if key_oid != str(bucket_oid):
                    issues.append(
                        f"handoffGapIndexByOpportunity[{bucket_oid}] key '{composite_key}' "
                        f"opportunityId prefix '{key_oid}' does not match bucket"
                    )
                if not isinstance(entries, list):
                    issues.append(
                        f"handoffGapIndexByOpportunity[{bucket_oid}][{composite_key}] is not a list"
                    )
                    continue
                for entry in entries:
                    if not isinstance(entry, dict):
                        continue
                    entry_hid = str(entry.get("handoffId") or "")
                    if entry_hid and "__" in entry_hid:
                        entry_hid_oid = entry_hid.split("__", 1)[0]
                        if entry_hid_oid != str(bucket_oid):
                            issues.append(
                                f"handoffGapIndexByOpportunity[{bucket_oid}][{composite_key}] "
                                f"leaks handoffId '{entry_hid}' from opportunity '{entry_hid_oid}'"
                            )

    for gap in plan.get("materialGapsRollup") or []:
        if gap.get("severity") not in {"high", "medium", "low"}:
            warnings.append(
                f"materialGapsRollup[{gap.get('opportunityId')}] severity unknown: {gap.get('severity')}"
            )
        if not (isinstance(gap.get("gapId"), str) and gap["gapId"].strip()):
            issues.append(
                f"materialGapsRollup[{gap.get('opportunityId')}] missing gapId"
            )
        else:
            rollup_gap_ids.add(gap["gapId"])
        if not (isinstance(gap.get("severitySource"), str) and gap["severitySource"].strip()):
            issues.append(
                f"materialGapsRollup[{gap.get('opportunityId')}/{gap.get('gapId')}] "
                f"missing severitySource"
            )

    if rollup_gap_ids and edge_gap_ids:
        only_in_edges = edge_gap_ids - rollup_gap_ids
        if only_in_edges:
            issues.append(
                f"gapImpactGraph references gapIds not in materialGapsRollup: "
                f"{sorted(only_in_edges)}"
            )
    if rollup_gap_ids and index_gap_ids:
        only_in_index = index_gap_ids - rollup_gap_ids
        if only_in_index:
            issues.append(
                f"handoffGapIndex references gapIds not in materialGapsRollup: "
                f"{sorted(only_in_index)}"
            )

    overall_pass = len(issues) == 0 and (not args.strict or len(warnings) == 0)

    print("=" * 60)
    print(f"opportunity-action-plan validator   strict={args.strict}")
    print(f"opportunities: {len(plan.get('opportunityHandoffs') or [])}")
    print(f"handoffs:      ready={ready}  blocked={blocked}  skipped={skipped}")
    print(f"gapImpactGraph edges: {len(edges)}  (derived issues={expected_issues} warnings={expected_warns})")
    print(f"issues:        {len(issues)}")
    for i in issues:
        print(f"  ISSUE   {i}")
    print(f"warnings:      {len(warnings)}")
    for w in warnings:
        print(f"  WARN    {w}")
    print(f"overallPass:   {overall_pass}")
    sys.exit(0 if overall_pass else 1)


if __name__ == "__main__":
    main()
