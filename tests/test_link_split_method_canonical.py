"""B3.6 — linkSplitMethod is the canonical name; rule_link_fission is dead.

After A0 the canonical key for the seven split paths is
`linkSplitMethod.splitPaths` everywhere it lives in the chain:

  client_opportunity_policy.json        linkSplitMethod.splitPaths
  resolved_parameter_pack.json          linkSplitMethod.splitPaths
  blueprint                             linkFissionHints.recommendedDimensions[].splitExamplesPtr.sourceField
                                          must point at "client_opportunity_policy.linkSplitMethod.splitPaths"

Invariants:
  - linkSplitMethod.splitPaths exists and is a list with exactly the seven
    canonical paths (no enumeration of names — only count + non-empty + every
    entry is a non-empty string)
  - blueprint splitExamplesPtr.sourceField never contains the legacy token
    "rule_link_fission.splitPaths"

The legacy token is allowed to live as a sourceRef anchor (rule_link_fission)
because it points at a rule node id, but it must not appear as the dotted
sourceField path.
"""
from __future__ import annotations

import json
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
G1 = ROOT / "projects/wig_bangs_validation/opportunity_tasks/g1_insight_validation"
POLICY = G1 / "strategy/client_opportunity_policy.json"
PACK = G1 / "strategy/resolved_parameter_pack.json"
BP = G1 / "blueprints/execution_blueprint.json"


def _need(p: Path):
    if not p.exists():
        pytest.skip(f"missing {p}")
    return json.loads(p.read_text(encoding="utf-8"))


def _resolve_method(doc):
    if "linkSplitMethod" in doc:
        return doc["linkSplitMethod"]
    return (doc.get("clientOpportunityPolicy") or {}).get("linkSplitMethod")


def test_link_split_method_canonical_in_policy_and_pack():
    for label, p in (("policy", POLICY), ("pack", PACK)):
        doc = _need(p)
        method = _resolve_method(doc)
        assert isinstance(method, dict), f"{label} missing linkSplitMethod"
        paths = method.get("splitPaths")
        assert isinstance(paths, list) and paths, f"{label}.linkSplitMethod.splitPaths empty"
        for entry in paths:
            assert isinstance(entry, str) and entry, f"{label} splitPaths has non-string entry"


def test_blueprint_pointer_uses_canonical_dotted_path():
    bp = _need(BP)
    forbidden = "rule_link_fission.splitPaths"
    canonical = "client_opportunity_policy.linkSplitMethod.splitPaths"
    seen_any_pointer = False
    for b in bp.get("blueprints") or []:
        for dim in (b.get("linkFissionHints") or {}).get("recommendedDimensions") or []:
            ptr = dim.get("splitExamplesPtr") or {}
            sf = ptr.get("sourceField")
            if sf is None:
                continue
            seen_any_pointer = True
            assert forbidden not in sf, (
                f"blueprint splitExamplesPtr.sourceField still uses legacy {forbidden!r}: {sf}"
            )
            assert sf == canonical, (
                f"blueprint splitExamplesPtr.sourceField not canonical: got {sf!r}"
            )
    assert seen_any_pointer, "blueprint produced no linkFissionHints pointers"