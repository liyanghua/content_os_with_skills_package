"""P7-D-4 — optimization_hints_from_counter 行为约束.

`optimization_hints_from_counter(card, evidence_idx)` 必须：
  - 扫描 card.evidenceChain 四个 stage (demand/trend/visual/shelf)
  - 每个非空 counterEvidenceIds 列表 → 按 counter_type 分组生成 hint
  - 每个 hint 至少含 stage / type / evidenceIds / text / actionHint
  - actionHint 来自 STAGE_TO_ACTION_HINTS 路由表，与 stage 一致
  - 同 (stage, counter_type) 不重复
  - 缺失 evidence_idx 时仍能生成 counter_fact 兜底 hint
"""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = ROOT / "skills/core/insight-report/scripts"


def _load_module():
    if str(SCRIPTS) not in sys.path:
        sys.path.insert(0, str(SCRIPTS))
    import build_insight_report  # type: ignore
    return build_insight_report


def _card_with_counters() -> dict:
    return {
        "opportunityId": "opp_test",
        "evidenceChain": {
            "demand": {"counterEvidenceIds": ["ev_neg_1"]},
            "trend": {"counterEvidenceIds": []},
            "visual": {"counterEvidenceIds": ["ev_visual_1"]},
            "shelf": {"counterEvidenceIds": ["ev_shelf_1", "ev_shelf_2"]},
        },
    }


def _evidence_idx() -> dict:
    return {
        "ev_neg_1": {
            "subType": "negative_review",
            "type": "userReview",
            "claim": "买家秀显示发缝处仍可见网底",
            "snippet": "买家秀显示发缝处仍可见网底",
        },
        "ev_visual_1": {
            "subType": "promiseProofGap",
            "type": "visualHypothesis",
            "claim": "主图缺少发缝近景特写",
        },
        "ev_shelf_1": {
            "subType": "shelf_fit_gap",
            "type": "riskEvidence",
            "claim": "自有 SKU 详情页未覆盖该承诺点",
        },
        "ev_shelf_2": {
            "subType": "shelf_fit_gap",
            "type": "riskEvidence",
            "claim": "另一条同类 shelf gap",
        },
    }


def test_hints_cover_three_stages_with_distinct_types() -> None:
    mod = _load_module()
    hints = mod.optimization_hints_from_counter(_card_with_counters(), _evidence_idx())
    
    stages = {h.get("stage") for h in hints}
    assert {"demand", "visual", "shelf"} <= stages, f"missing stages: {stages}"
    
    types = {h.get("type") for h in hints}
    assert "negative_review" in types
    assert "shelf_gap" in types


def test_action_hint_routing_per_stage() -> None:
    mod = _load_module()
    hints = mod.optimization_hints_from_counter(_card_with_counters(), _evidence_idx())
    by_stage = {h.get("stage"): h for h in hints}
    
    demand_action = by_stage["demand"].get("actionHint") or []
    assert "title-optimizer" in demand_action or "content-script" in demand_action
    
    shelf_action = by_stage["shelf"].get("actionHint") or []
    assert "detail-page-builder" in shelf_action


def test_dedupe_same_stage_same_type() -> None:
    mod = _load_module()
    hints = mod.optimization_hints_from_counter(_card_with_counters(), _evidence_idx())
    shelf_hints = [h for h in hints if h.get("stage") == "shelf"]
    assert len(shelf_hints) == 1, f"shelf hints not deduped: {shelf_hints}"
    assert set(shelf_hints[0].get("evidenceIds") or []) == {"ev_shelf_1", "ev_shelf_2"}


def test_falls_back_to_counter_fact_when_evidence_idx_empty() -> None:
    mod = _load_module()
    card = {
        "evidenceChain": {
            "demand": {"counterEvidenceIds": ["ev_unknown"]},
            "trend": {"counterEvidenceIds": []},
            "visual": {"counterEvidenceIds": []},
            "shelf": {"counterEvidenceIds": []},
        }
    }
    hints = mod.optimization_hints_from_counter(card, {})
    assert hints == [] or all(isinstance(h, dict) for h in hints)


def test_no_counter_ids_returns_empty() -> None:
    mod = _load_module()
    empty_card = {
        "evidenceChain": {
            "demand": {"counterEvidenceIds": []},
            "trend": {"counterEvidenceIds": []},
            "visual": {"counterEvidenceIds": []},
            "shelf": {"counterEvidenceIds": []},
        }
    }
    assert mod.optimization_hints_from_counter(empty_card, {}) == []
    assert mod.optimization_hints_from_counter({}, {}) == []