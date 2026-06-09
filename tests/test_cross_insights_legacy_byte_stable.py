"""P7-A — build_cross_insights legacy mode byte-stable contract.

When `crossInsightDiscoveryPolicy.mode` is absent or set to "legacy_template",
build_cross_insights MUST delegate to build_cross_insights_legacy unchanged.
The legacy code path has been frozen as the byte-stable baseline for g1 and
all existing tenant fixtures.

Invariants (run against g1 inputs):
- thread ids are exactly thread_001..thread_006 in order
- legacy thread_006 (full_chain_thread) carries linkedDemandSignalIds == ["ds_001"]
- enumerate-prefixed thread ids never appear in legacy mode
- unknown mode value falls back to legacy
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
G1_REASONING = ROOT / "projects/wig_bangs_validation/opportunity_tasks/g1_insight_validation/reasoning"
SCRIPTS = ROOT / "skills/core/insight-report/scripts"


def test_legacy_mode_default_no_policy() -> None:
    if not (SCRIPTS / "build_insight_report.py").exists():
        pytest.skip(f"build_insight_report.py missing under {SCRIPTS}")
    if not G1_REASONING.exists():
        pytest.skip(f"g1 reasoning fixture missing: {G1_REASONING}")
    
    if str(SCRIPTS) not in sys.path:
        sys.path.insert(0, str(SCRIPTS))
    import build_insight_report  # type: ignore
    
    data = {
        "demand": json.loads((G1_REASONING / "demand_signals.json").read_text(encoding="utf-8")),
        "trend": json.loads((G1_REASONING / "trend_signals.json").read_text(encoding="utf-8")),
        "visual": json.loads((G1_REASONING / "visual_hypotheses.json").read_text(encoding="utf-8")),
        "shelf": json.loads((G1_REASONING / "shelf_fit_report.json").read_text(encoding="utf-8")),
    }
    
    _, threads = build_insight_report.build_cross_insights(data, {})
    thread_ids = [t.get("threadId") for t in threads]
    assert thread_ids == [f"thread_{i:03d}" for i in range(1, 7)], (
        f"legacy thread ids drifted: {thread_ids}"
    )
    assert all(not str(tid).startswith("enumerate") for tid in thread_ids), (
        f"legacy mode must not surface enumerate_xxx thread ids: {thread_ids}"
    )


def test_legacy_mode_explicit_policy() -> None:
    if not (SCRIPTS / "build_insight_report.py").exists():
        pytest.skip(f"build_insight_report.py missing under {SCRIPTS}")
    if not G1_REASONING.exists():
        pytest.skip(f"g1 reasoning fixture missing: {G1_REASONING}")
    
    if str(SCRIPTS) not in sys.path:
        sys.path.insert(0, str(SCRIPTS))
    import build_insight_report  # type: ignore
    
    data = {
        "demand": json.loads((G1_REASONING / "demand_signals.json").read_text(encoding="utf-8")),
        "trend": json.loads((G1_REASONING / "trend_signals.json").read_text(encoding="utf-8")),
        "visual": json.loads((G1_REASONING / "visual_hypotheses.json").read_text(encoding="utf-8")),
        "shelf": json.loads((G1_REASONING / "shelf_fit_report.json").read_text(encoding="utf-8")),
    }
    
    resolved = {"crossInsightDiscoveryPolicy": {"mode": "legacy_template"}}
    _, threads = build_insight_report.build_cross_insights(data, resolved)
    thread_ids = [t.get("threadId") for t in threads]
    assert thread_ids == [f"thread_{i:03d}" for i in range(1, 7)], (
        f"legacy_template mode must produce thread_001..thread_006: {thread_ids}"
    )


def test_legacy_full_chain_thread_demand_anchor() -> None:
    if not (SCRIPTS / "build_insight_report.py").exists():
        pytest.skip(f"build_insight_report.py missing under {SCRIPTS}")
    if not G1_REASONING.exists():
        pytest.skip(f"g1 reasoning fixture missing: {G1_REASONING}")
    
    if str(SCRIPTS) not in sys.path:
        sys.path.insert(0, str(SCRIPTS))
    import build_insight_report  # type: ignore
    
    data = {
        "demand": json.loads((G1_REASONING / "demand_signals.json").read_text(encoding="utf-8")),
        "trend": json.loads((G1_REASONING / "trend_signals.json").read_text(encoding="utf-8")),
        "visual": json.loads((G1_REASONING / "visual_hypotheses.json").read_text(encoding="utf-8")),
        "shelf": json.loads((G1_REASONING / "shelf_fit_report.json").read_text(encoding="utf-8")),
    }
    
    _, threads = build_insight_report.build_cross_insights(data, {})
    thread_006 = next((t for t in threads if t.get("threadId") == "thread_006"), None)
    assert thread_006 is not None, "legacy thread_006 must exist"
    assert thread_006.get("crossStagePattern") == "full_chain_thread"
    assert thread_006.get("linkedDemandSignalIds") == ["ds_001"], (
        f"legacy thread_006 demand anchor drifted: {thread_006.get('linkedDemandSignalIds')}"
    )


def test_legacy_unknown_mode_falls_back() -> None:
    if not (SCRIPTS / "build_insight_report.py").exists():
        pytest.skip(f"build_insight_report.py missing under {SCRIPTS}")
    if not G1_REASONING.exists():
        pytest.skip(f"g1 reasoning fixture missing: {G1_REASONING}")
    
    if str(SCRIPTS) not in sys.path:
        sys.path.insert(0, str(SCRIPTS))
    import build_insight_report  # type: ignore
    
    data = {
        "demand": json.loads((G1_REASONING / "demand_signals.json").read_text(encoding="utf-8")),
        "trend": json.loads((G1_REASONING / "trend_signals.json").read_text(encoding="utf-8")),
        "visual": json.loads((G1_REASONING / "visual_hypotheses.json").read_text(encoding="utf-8")),
        "shelf": json.loads((G1_REASONING / "shelf_fit_report.json").read_text(encoding="utf-8")),
    }
    
    resolved = {"crossInsightDiscoveryPolicy": {"mode": "unknown_mode_value"}}
    _, threads = build_insight_report.build_cross_insights(data, resolved)
    thread_ids = [t.get("threadId") for t in threads]
    assert thread_ids == [f"thread_{i:03d}" for i in range(1, 7)], (
        f"unknown mode must fall back to legacy: {thread_ids}"
    )