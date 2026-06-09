"""P7-A — build_cross_insights enumerate mode thread pool expansion.

When `crossInsightDiscoveryPolicy.mode = "enumerate"`, build_cross_insights
must switch to cartesian enumeration, producing a wider thread pool (default
maxThreads=24) covering more demand/trend/visual/shelf combinations.

Invariants (run against g1 inputs + enumerate policy):
- thread count >= 12
- demand coverage >= 4 out of 5
- trend coverage >= 3 out of 5
- pairwise jaccard(linkedSignalIds ∪ supportingEvidenceIds) <= 0.85
- non-gap threads have non-empty supportingEvidenceIds
- thread ids start with the configured threadIdPrefix (default "enumerate")
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
G1_REASONING = ROOT / "projects/wig_bangs_validation/opportunity_tasks/g1_insight_validation/reasoning"
SCRIPTS = ROOT / "skills/core/insight-report/scripts"


def test_enumerate_thread_count() -> None:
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
    
    policy = {
        "crossInsightDiscoveryPolicy": {
            "mode": "enumerate",
            "enumerate": {
                "minIntersectStrength": 0.2,
                "termWeight": 1,
                "evidenceWeight": 3,
                "patternBonus": {
                    "full_chain_thread": 5,
                    "demand_shelf_fit": 3,
                    "demand_trend_alignment": 2,
                },
                "mergeJaccardThreshold": 0.65,
                "maxThreads": 24,
                "minThreads": 6,
                "threadIdPrefix": "enumerate",
            },
        }
    }
    
    _, threads = build_insight_report.build_cross_insights(data, policy)
    assert len(threads) >= 12, f"enumerate mode expected >=12 threads, got {len(threads)}"


def test_enumerate_demand_coverage() -> None:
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
    
    policy = {
        "crossInsightDiscoveryPolicy": {
            "mode": "enumerate",
            "enumerate": {
                "minIntersectStrength": 0.2,
                "termWeight": 1,
                "evidenceWeight": 3,
                "patternBonus": {
                    "full_chain_thread": 5,
                    "demand_shelf_fit": 3,
                    "demand_trend_alignment": 2,
                },
                "mergeJaccardThreshold": 0.65,
                "maxThreads": 24,
                "minThreads": 6,
                "threadIdPrefix": "enumerate",
            },
        }
    }
    
    _, threads = build_insight_report.build_cross_insights(data, policy)
    demand_set = set()
    for t in threads:
        demand_set.update(t.get("linkedDemandSignalIds") or [])
    assert len(demand_set) >= 4, (
        f"enumerate mode expected >=4 demands covered, got {len(demand_set)}: {sorted(demand_set)}"
    )


def test_enumerate_trend_coverage() -> None:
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
    
    policy = {
        "crossInsightDiscoveryPolicy": {
            "mode": "enumerate",
            "enumerate": {
                "minIntersectStrength": 0.2,
                "termWeight": 1,
                "evidenceWeight": 3,
                "patternBonus": {
                    "full_chain_thread": 5,
                    "demand_shelf_fit": 3,
                    "demand_trend_alignment": 2,
                },
                "mergeJaccardThreshold": 0.65,
                "maxThreads": 24,
                "minThreads": 6,
                "threadIdPrefix": "enumerate",
            },
        }
    }
    
    _, threads = build_insight_report.build_cross_insights(data, policy)
    trend_set = set()
    for t in threads:
        trend_set.update(t.get("linkedTrendSignalIds") or [])
    assert len(trend_set) >= 3, (
        f"enumerate mode expected >=3 trends covered, got {len(trend_set)}: {sorted(trend_set)}"
    )


def test_enumerate_pairwise_jaccard_below_threshold() -> None:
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
    
    policy = {
        "crossInsightDiscoveryPolicy": {
            "mode": "enumerate",
            "enumerate": {
                "minIntersectStrength": 0.2,
                "termWeight": 1,
                "evidenceWeight": 3,
                "patternBonus": {
                    "full_chain_thread": 5,
                    "demand_shelf_fit": 3,
                    "demand_trend_alignment": 2,
                },
                "mergeJaccardThreshold": 0.65,
                "maxThreads": 24,
                "minThreads": 6,
                "threadIdPrefix": "enumerate",
            },
        }
    }
    
    _, threads = build_insight_report.build_cross_insights(data, policy)

    def thread_signature(thread):
        sig = set()
        for key in (
            "linkedDemandSignalIds",
            "linkedTrendSignalIds",
            "linkedVisualPromiseIds",
            "linkedShelfSignalIds",
        ):
            sig.update(str(x) for x in (thread.get(key) or []) if str(x))
        sig.update(str(x) for x in (thread.get("supportingEvidenceIds") or []) if str(x))
        return sig

    max_jaccard = 0.0
    max_pair = ("", "")
    for i in range(len(threads)):
        for j in range(i + 1, len(threads)):
            si, sj = thread_signature(threads[i]), thread_signature(threads[j])
            if not si or not sj:
                continue
            jaccard = len(si & sj) / len(si | sj)
            if jaccard > max_jaccard:
                max_jaccard = jaccard
                max_pair = (threads[i].get("threadId"), threads[j].get("threadId"))

    assert max_jaccard <= 0.85, (
        f"enumerate mode pairwise jaccard {max_jaccard:.3f} exceeds 0.85 for pair {max_pair}"
    )


def test_enumerate_non_gap_threads_have_evidence() -> None:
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
    
    policy = {
        "crossInsightDiscoveryPolicy": {
            "mode": "enumerate",
            "enumerate": {
                "minIntersectStrength": 0.2,
                "termWeight": 1,
                "evidenceWeight": 3,
                "patternBonus": {
                    "full_chain_thread": 5,
                    "demand_shelf_fit": 3,
                    "demand_trend_alignment": 2,
                },
                "mergeJaccardThreshold": 0.65,
                "maxThreads": 24,
                "minThreads": 6,
                "threadIdPrefix": "enumerate",
            },
        }
    }
    
    _, threads = build_insight_report.build_cross_insights(data, policy)
    for t in threads:
        if t.get("crossStagePattern") == "gap_or_contradiction":
            continue
        assert t.get("supportingEvidenceIds"), (
            f"non-gap thread {t.get('threadId')} has empty supportingEvidenceIds"
        )


def test_enumerate_thread_id_prefix() -> None:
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
    
    policy = {
        "crossInsightDiscoveryPolicy": {
            "mode": "enumerate",
            "enumerate": {
                "minIntersectStrength": 0.2,
                "termWeight": 1,
                "evidenceWeight": 3,
                "patternBonus": {
                    "full_chain_thread": 5,
                    "demand_shelf_fit": 3,
                    "demand_trend_alignment": 2,
                },
                "mergeJaccardThreshold": 0.65,
                "maxThreads": 24,
                "minThreads": 6,
                "threadIdPrefix": "enumerate",
            },
        }
    }
    
    _, threads = build_insight_report.build_cross_insights(data, policy)
    thread_ids = [t.get("threadId") for t in threads]
    assert all(str(tid).startswith("enumerate_") for tid in thread_ids), (
        f"enumerate mode thread ids must start with 'enumerate_': {thread_ids[:5]}"
    )