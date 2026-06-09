"""P7-D-4 — business_brief 反向证据通路（消费侧）.

`optimization_hints_index(candidate_cards_doc)` 必须按 opportunityId 索引
candidateOpportunityCards[*].optimizationHints。`optimization_direction_text`
将前 2 条 hint.text 用 "；" 连接，作为 oneLineConclusions[*].optimizationDirection
的来源。

约束：
- 卡片无 hints 时 → 索引中不出现该 opportunityId
- 索引保留所有非空 hints
- 多条 hints 时 direction_text 仅取前 2 条，避免简报噪声过大
- 空 hints 列表 → direction_text 返回 ""
"""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = ROOT / "skills/core/opportunity-reasoning-report/scripts"


def _load_module():
    if str(SCRIPTS) not in sys.path:
        sys.path.insert(0, str(SCRIPTS))
    import build_business_brief  # type: ignore
    return build_business_brief


def test_index_skips_cards_without_hints() -> None:
    mod = _load_module()
    doc = {
        "candidateOpportunityCards": [
            {"opportunityId": "opp_a", "optimizationHints": [{"stage": "demand", "text": "x"}]},
            {"opportunityId": "opp_b", "optimizationHints": []},
            {"opportunityId": "opp_c"},
        ]
    }
    idx = mod.optimization_hints_index(doc)
    assert "opp_a" in idx
    assert "opp_b" not in idx
    assert "opp_c" not in idx


def test_index_preserves_all_hints_per_opportunity() -> None:
    mod = _load_module()
    hints = [
        {"stage": "demand", "text": "需求侧反向"},
        {"stage": "shelf", "text": "货架侧反向"},
        {"stage": "visual", "text": "视觉反向"},
    ]
    doc = {"candidateOpportunityCards": [{"opportunityId": "opp_a", "optimizationHints": hints}]}
    idx = mod.optimization_hints_index(doc)
    assert idx["opp_a"] == hints


def test_direction_text_joins_at_most_two_hints() -> None:
    mod = _load_module()
    hints = [
        {"stage": "demand", "text": "需求侧反向"},
        {"stage": "shelf", "text": "货架侧反向"},
        {"stage": "visual", "text": "视觉反向"},
    ]
    text = mod.optimization_direction_text(hints)
    assert "需求侧反向" in text
    assert "货架侧反向" in text
    assert "视觉反向" not in text, "direction_text 不应吃下第 3 条 hint"
    assert "；" in text


def test_direction_text_empty_when_no_hints() -> None:
    mod = _load_module()
    assert mod.optimization_direction_text([]) == ""
    assert mod.optimization_direction_text([{"stage": "demand", "text": ""}]) == ""


def test_index_skips_non_dict_entries() -> None:
    mod = _load_module()
    doc = {
        "candidateOpportunityCards": [
            "not_a_dict",
            None,
            {"opportunityId": "opp_x", "optimizationHints": [{"stage": "demand", "text": "ok"}]},
        ]
    }
    idx = mod.optimization_hints_index(doc)
    assert list(idx.keys()) == ["opp_x"]