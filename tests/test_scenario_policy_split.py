"""P4-T1 — scenario 真分流契约。

每个 (opportunity, scenarioType) 切片的 expression prompt 必须按
resolved_parameter_pack.scenarioPolicy 注入差异化的 languageRegister /
hookPatterns / mustAvoidPhrases。验证：

1. 同一 opportunity 下，shelf_side 和 content_side 的 prompt.user 必须可 diff。
2. shelf_side prompt 必须包含 scenarioPolicy.shelf_side.hookPatterns 中的字符串。
3. content_side prompt 必须包含 scenarioPolicy.content_side.hookPatterns 中的字符串。
4. shelf_side mustAvoidPhrases 集合 != content_side mustAvoidPhrases 集合（至少一项不同）。
5. 多机会场景下（tenant_d）每个 opportunity 各自走一遍 1-4。

只检查 title-optimizer（同时跑 shelf+content 的 scenario-scope skill），
其它 skill 共享同一份 renderEnums 注入路径，无需重复断言。
"""

from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
G1 = ROOT / "projects/wig_bangs_validation/opportunity_tasks/g1_insight_validation"
TENANT_D = Path("/tmp/cross_tenant_smoke/tenant_d_multi_opportunity")

ARTIFACTS = [
    ("g1", G1),
    ("tenant_d", TENANT_D),
]


def _load(p: Path) -> dict:
    return json.loads(p.read_text(encoding="utf-8"))


def _scenario_type(scenario_id: str) -> str:
    if scenario_id.endswith("_shelf_side"):
        return "shelf_side"
    if scenario_id.endswith("_content_side"):
        return "content_side"
    return ""


def _user_prompt(item: dict) -> str:
    return ((item.get("draftPrompt") or {}).get("user") or "")


def test_scenario_policy_split() -> None:
    for art_name, artifact_root in ARTIFACTS:
        if not artifact_root.exists():
            continue

        pack_path = artifact_root / "strategy" / "resolved_parameter_pack.json"
        expr_path = artifact_root / "expression" / "title-optimizer_expression.json"
        assert pack_path.exists(), f"[{art_name}] missing resolved_parameter_pack: {pack_path}"
        assert expr_path.exists(), f"[{art_name}] missing title expression: {expr_path}"

        pack = _load(pack_path)
        scenario_policy = pack.get("scenarioPolicy") or {}
        shelf_policy = scenario_policy.get("shelf_side") or {}
        content_policy = scenario_policy.get("content_side") or {}
        assert shelf_policy and content_policy, (
            f"[{art_name}] scenarioPolicy must declare shelf_side and content_side"
        )

        shelf_hooks = set(shelf_policy.get("hookPatterns") or [])
        content_hooks = set(content_policy.get("hookPatterns") or [])
        assert shelf_hooks and content_hooks, (
            f"[{art_name}] hookPatterns must be non-empty for both scenarioTypes"
        )
        assert shelf_hooks != content_hooks, (
            f"[{art_name}] shelf vs content hookPatterns must differ; got equal sets"
        )

        shelf_avoid = set(shelf_policy.get("mustAvoidPhrases") or [])
        content_avoid = set(content_policy.get("mustAvoidPhrases") or [])
        assert shelf_avoid.symmetric_difference(content_avoid), (
            f"[{art_name}] shelf vs content mustAvoidPhrases must differ in at least one entry"
        )

        expr = _load(expr_path)
        slices = expr.get("opportunitySlices") or []
        assert slices, f"[{art_name}] expression must carry opportunitySlices"

        for sl in slices:
            oid = sl.get("opportunityId")
            items_by_type: dict[str, dict] = {}
            for item in sl.get("items") or []:
                st = _scenario_type(item.get("scenarioId") or "")
                if st and item.get("status") == "ready":
                    items_by_type[st] = item

            for st, policy_hooks in (("shelf_side", shelf_hooks), ("content_side", content_hooks)):
                item = items_by_type.get(st)
                if item is None:
                    continue
                prompt = _user_prompt(item)
                assert prompt, f"[{art_name}/{oid}/{st}] empty prompt.user"
                for hook in policy_hooks:
                    assert hook in prompt, (
                        f"[{art_name}/{oid}/{st}] prompt must contain hookPattern '{hook}'; "
                        f"prompt={prompt!r}"
                    )

            shelf_item = items_by_type.get("shelf_side")
            content_item = items_by_type.get("content_side")
            if shelf_item is not None and content_item is not None:
                shelf_user = _user_prompt(shelf_item)
                content_user = _user_prompt(content_item)
                assert shelf_user != content_user, (
                    f"[{art_name}/{oid}] shelf vs content prompt.user must differ; "
                    f"both equal to {shelf_user!r}"
                )