"""P4-T2 — expression markdown 1:1 契约。

每个 expression/<skillId>_expression.json 必须有同名 .md 同时落盘，且 md 满足：

1. 七剑客全部 7 个 skillId 在 g1 + tenant_d 都有 md。
2. md 必须包含每个 opportunitySlice 的 `## 机会 <oid>` 段。
3. md 不复制 evidence id / signal id 列表（避免冗余）；用数量表达替代。
4. md 顶部必须有业务摘要：为什么做、当前状态、先补什么、做完看什么。
5. md 中阻断原因来自 items[*].blockedReasons，不发明新原因。
6. md 字数远小于 JSON 体积（折叠成立）。
"""

from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
G1 = ROOT / "projects/wig_bangs_validation/opportunity_tasks/g1_insight_validation"
TENANT_D = Path("/tmp/cross_tenant_smoke/tenant_d_multi_opportunity")

EXEC_SKILLS = (
    "title-optimizer",
    "main-image-spec",
    "detail-page-builder",
    "video-storyboard",
    "content-script",
    "link-fission-planner",
    "new-product-validation",
)

ARTIFACTS = [
    ("g1", G1),
    ("tenant_d", TENANT_D),
]


def test_expression_md_one_to_one() -> None:
    for art_name, artifact_root in ARTIFACTS:
        if not artifact_root.exists():
            continue
        expr_dir = artifact_root / "expression"
        for skill_id in EXEC_SKILLS:
            json_path = expr_dir / f"{skill_id}_expression.json"
            md_path = expr_dir / f"{skill_id}_expression.md"
            assert json_path.exists(), f"[{art_name}/{skill_id}] missing JSON"
            assert md_path.exists(), f"[{art_name}/{skill_id}] missing MD sibling"

            doc = json.loads(json_path.read_text(encoding="utf-8"))
            md = md_path.read_text(encoding="utf-8")

            slices = doc.get("opportunitySlices") or []
            assert slices, f"[{art_name}/{skill_id}] expression must have opportunitySlices"
            for sl in slices:
                oid = sl.get("opportunityId")
                assert f"## 机会 {oid}" in md, (
                    f"[{art_name}/{skill_id}] md missing slice header for {oid}"
                )

            for heading in ("### 业务摘要", "为什么做", "当前状态", "先补什么", "做完看什么"):
                assert heading in md, f"[{art_name}/{skill_id}] md missing business heading {heading}"

            assert "ptrTrace 中反查" not in md, (
                f"[{art_name}/{skill_id}] md should not surface ptrTrace in default business copy"
            )
            assert "详细反查请看同名 JSON" in md, (
                f"[{art_name}/{skill_id}] md must redirect detailed lookup to JSON "
                f"without exposing engineering field names"
            )

            assert "evidence id" not in md or "请在同名 JSON" in md, (
                f"[{art_name}/{skill_id}] md must not list raw evidence ids inline"
            )

            for sl in slices:
                for item in sl.get("items") or []:
                    if item.get("status") != "blocked":
                        continue
                    for reason in (item.get("blockedReasons") or [])[:8]:
                        if not reason:
                            continue
                        assert reason in md, (
                            f"[{art_name}/{skill_id}/{sl.get('opportunityId')}] "
                            f"blockedReason '{reason}' must surface in md"
                        )

            md_size = len(md.encode("utf-8"))
            json_size = json_path.stat().st_size
            assert md_size * 2 < json_size, (
                f"[{art_name}/{skill_id}] md too large ({md_size}B) vs JSON ({json_size}B); "
                f"md should fold ev/signal lists into counts"
            )
