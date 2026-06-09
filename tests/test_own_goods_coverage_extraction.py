"""P7-D-1 — own_goods_covered_terms 抽取行为约束.

`own_goods_covered_terms(metric_matrix, resolved_pack, taxonomy)` 必须按
themeAnchors.terms 在 metric_matrix.ownProductPerformance.detail[*] 的
goodsName / sellingPoint / goodsKeywords 中做包含匹配，输出：

  - byThemeKey[themeKey].coveredTerms: 命中过的 anchor 词
  - byThemeKey[themeKey].uncoveredTerms: anchor 词 - coveredTerms
  - byThemeKey[themeKey].coveredOwnGoodsIds: 至少命中 1 个 anchor 词的 goodsId
  - byThemeKey[themeKey].coverageRatio: covered / total
  - byThemeKey[themeKey].verdict: fully_covered / partially_covered / uncovered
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


def test_fully_covered_theme_verdict() -> None:
    mod = _load_module()
    metric_matrix = {
        "ownProductPerformance": {
            "detail": [
                {
                    "goodsId": "100001",
                    "goodsName": "高颅顶遮白发裸感无边假发",
                    "sellingPoint": "高颅顶设计",
                    "goodsKeywords": ["遮白发", "裸感", "无边"],
                },
                {
                    "goodsId": "100002",
                    "goodsName": "裸感无边假发头顶补发",
                    "sellingPoint": "高颅顶 遮白发",
                    "goodsKeywords": [],
                },
            ]
        }
    }
    taxonomy = {
        "themeAnchors": [
            {
                "themeKey": "high_scalp_white_hair",
                "terms": ["高颅顶", "遮白发", "裸感", "无边", "遮发缝"],
            }
        ]
    }
    out = mod.own_goods_covered_terms(metric_matrix, {}, taxonomy)
    by_theme = out.get("byThemeKey") or {}
    cov = by_theme.get("high_scalp_white_hair") or {}
    
    assert set(cov.get("coveredTerms") or []) == {"高颅顶", "遮白发", "裸感", "无边"}
    assert cov.get("uncoveredTerms") == ["遮发缝"]
    assert set(cov.get("coveredOwnGoodsIds") or []) == {"100001", "100002"}
    assert abs((cov.get("coverageRatio") or 0) - 0.8) < 1e-6
    assert cov.get("verdict") == "fully_covered"


def test_uncovered_theme_verdict_when_no_match() -> None:
    mod = _load_module()
    metric_matrix = {
        "ownProductPerformance": {
            "detail": [
                {"goodsId": "200001", "goodsName": "普通假发", "sellingPoint": "舒适透气"}
            ]
        }
    }
    taxonomy = {
        "themeAnchors": [
            {"themeKey": "thin_visible_scalp", "terms": ["遮发缝", "轻薄透明"]}
        ]
    }
    out = mod.own_goods_covered_terms(metric_matrix, {}, taxonomy)
    cov = (out.get("byThemeKey") or {}).get("thin_visible_scalp") or {}
    
    assert cov.get("coveredTerms") == []
    assert set(cov.get("uncoveredTerms") or []) == {"遮发缝", "轻薄透明"}
    assert cov.get("coveredOwnGoodsIds") == []
    assert cov.get("verdict") == "uncovered"


def test_partial_coverage_verdict_between_thresholds() -> None:
    mod = _load_module()
    metric_matrix = {
        "ownProductPerformance": {
            "detail": [
                {"goodsId": "300001", "goodsName": "高颅顶假发", "sellingPoint": "", "goodsKeywords": []},
                {"goodsId": "300002", "goodsName": "遮白发假发", "sellingPoint": "", "goodsKeywords": []},
            ]
        }
    }
    taxonomy = {
        "themeAnchors": [
            {
                "themeKey": "mixed_theme",
                "terms": ["高颅顶", "遮白发", "裸感", "无边", "遮发缝"],
            }
        ]
    }
    out = mod.own_goods_covered_terms(metric_matrix, {}, taxonomy)
    cov = (out.get("byThemeKey") or {}).get("mixed_theme") or {}
    
    assert set(cov.get("coveredTerms") or []) == {"高颅顶", "遮白发"}
    assert cov.get("verdict") == "partially_covered"
    ratio = cov.get("coverageRatio") or 0
    assert 0.2 <= ratio < 0.8, f"partial ratio out of band: {ratio}"


def test_missing_metric_matrix_returns_empty_byTheme() -> None:
    mod = _load_module()
    out = mod.own_goods_covered_terms({}, {}, {"themeAnchors": [{"themeKey": "x", "terms": ["a"]}]})
    assert isinstance(out.get("byThemeKey"), dict)
    cov = (out.get("byThemeKey") or {}).get("x") or {}
    assert cov.get("verdict") in {"uncovered", None}
    assert not cov.get("coveredOwnGoodsIds")