#!/usr/bin/env python3
"""run_smoke.sh segment C/D — extracted to a sibling script so the harness no longer
relies on a bash heredoc, which the local sandbox refuses (TMPDIR EPERM).

Usage:
    python3 smoke_cross_tenant_invariants.py <SMOKE_OUT_ROOT> <tenant1> [<tenant2> ...]

Exit codes match the original heredoc:
    0  PASS
    5  FAIL (any invariant violated)
"""

import json
import os
import sys


def load(p):
    with open(p, encoding="utf-8") as f:
        return json.load(f)


def fail(msg):
    print(f"\033[31mFAIL\033[0m  {msg}")
    sys.exit(5)


def ok(msg):
    print(f"\033[32mPASS\033[0m  {msg}")


def parse_ref(ref):
    """Parse 'blueprints/execution_blueprint.json#<blueprintId>/<scenarioId>' -> (bid, sid)."""
    if not isinstance(ref, str) or "#" not in ref:
        return None
    tail = ref.split("#", 1)[1]
    if "/" not in tail:
        return None
    bid, sid = tail.split("/", 1)
    return (bid, sid)


def main(argv):
    if len(argv) < 3:
        print("usage: smoke_cross_tenant_invariants.py <SMOKE_OUT_ROOT> <tenant1> [<tenant2> ...]", file=sys.stderr)
        return 2

    out_root = argv[1]
    tenants = argv[2:]

    snapshots = {}

    for t in tenants:
        root = os.path.join(out_root, t)
        bp = load(os.path.join(root, "blueprints/execution_blueprint.json"))
        ap = load(os.path.join(root, "opportunity/opportunity_action_plan.json"))

        briefs = {}
        exec_dir = os.path.join(root, "execution")
        for fn in sorted(os.listdir(exec_dir)):
            if fn.startswith("_") or not fn.endswith("_brief.json"):
                continue
            briefs[fn] = load(os.path.join(exec_dir, fn))

        valid_pairs = {
            (b.get("blueprintId"), s.get("scenarioId"))
            for b in bp.get("blueprints", [])
            for s in b.get("scenarios", [])
        }
        if not valid_pairs:
            fail(f"[{t}] blueprint has no (blueprintId, scenarioId) pairs")

        # C1: action-plan executionHandoffs scenarioRef -> blueprint
        bad_ap = []
        for opp in ap.get("opportunityHandoffs", []):
            for h in opp.get("executionHandoffs", []):
                pair = parse_ref(h.get("scenarioRef") or "")
                if pair is None:
                    continue
                if pair not in valid_pairs:
                    bad_ap.append(h.get("handoffId") or h.get("scenarioRef"))
        if bad_ap:
            fail(f"[{t}] {len(bad_ap)} action-plan handoff(s) have unresolved scenarioRef: {bad_ap[:5]}")

        # C2: brief items scenarioRef -> blueprint
        bad_brief = []
        for fn, j in briefs.items():
            for it in j.get("items", []):
                pair = parse_ref(it.get("scenarioRef") or "")
                if pair is None:
                    continue
                if pair not in valid_pairs:
                    bad_brief.append((fn, it.get("handoffId") or it.get("scenarioRef")))
        if bad_brief:
            fail(f"[{t}] unresolved scenarioRef in briefs: {bad_brief[:5]}")

        # C3: blocked handoff entries must carry blockedReasons
        bad_block = []
        for opp in ap.get("opportunityHandoffs", []):
            for h in opp.get("executionHandoffs", []):
                if h.get("status") == "blocked" and not h.get("blockedReasons"):
                    bad_block.append(h.get("handoffId"))
        if bad_block:
            fail(f"[{t}] blocked handoff(s) missing reasons: {bad_block}")

        bp_count = len(bp.get("blueprints", []))
        scenario_count = sum(len(b.get("scenarios", [])) for b in bp.get("blueprints", []))
        handoff_count = sum(len(o.get("executionHandoffs", [])) for o in ap.get("opportunityHandoffs", []))
        brief_files = sorted(briefs.keys())

        brief_top_keys = {fn: sorted(j.keys()) for fn, j in briefs.items()}
        item_keys = {}
        for fn, j in briefs.items():
            items = j.get("items", [])
            if items:
                keys = set(items[0].keys())
                for it in items[1:]:
                    keys |= set(it.keys())
            else:
                keys = set()
            item_keys[fn] = sorted(keys)

        snapshots[t] = {
            "blueprintCount": bp_count,
            "scenarioCount": scenario_count,
            "handoffCount": handoff_count,
            "briefFiles": brief_files,
            "briefTopKeys": brief_top_keys,
            "itemKeys": item_keys,
        }
        ok(
            f"[{t}] scenarioRef + blockedReasons OK   "
            f"blueprints={bp_count}  scenarios={scenario_count}  handoffs={handoff_count}"
        )

    # D: cross-run schema equivalence
    ref_t = tenants[0]
    ref = snapshots[ref_t]
    for t in tenants[1:]:
        cur = snapshots[t]
        for k in ("blueprintCount", "scenarioCount", "handoffCount"):
            if cur[k] != ref[k]:
                fail(f"{k} mismatch  {ref_t}={ref[k]}  {t}={cur[k]}")
        if cur["briefFiles"] != ref["briefFiles"]:
            fail(f"brief filename set mismatch  {ref_t}={ref['briefFiles']}  {t}={cur['briefFiles']}")
        for fn in ref["briefFiles"]:
            if cur["briefTopKeys"][fn] != ref["briefTopKeys"][fn]:
                fail(
                    f"top-level key mismatch in {fn}: "
                    f"{ref_t}={ref['briefTopKeys'][fn]}  {t}={cur['briefTopKeys'][fn]}"
                )
            if cur["itemKeys"][fn] != ref["itemKeys"][fn]:
                fail(
                    f"item key mismatch in {fn}: "
                    f"{ref_t}={ref['itemKeys'][fn]}  {t}={cur['itemKeys'][fn]}"
                )
        ok(f"[{t}] schema equivalent to {ref_t}")

    ok("cross-run invariants hold")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))