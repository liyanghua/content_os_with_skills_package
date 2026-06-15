from __future__ import annotations

import json
from pathlib import Path

from skills.shared.eval.reverse_coverage import compute_reverse_coverage
from skills.shared.eval.scripts.diff_against_baseline import build_diff
from skills.shared.eval.scripts.build_run_eval_report import build_report


def test_reverse_coverage_counts_should_have_reverse_set_and_attached_refs() -> None:
    vectors = [
        {
            "opportunityId": "own-covered",
            "optimizationScore": 0.8,
            "dimensions": {
                "ownCoverage": {"value": {"coveredTerms": ["高颅顶"]}},
                "keywordDemand": {"score": 0.4},
                "demandCluster": {"score": 0.8},
                "reverseEvidence": {"value": ["自有已覆盖：高颅顶"]},
            },
        },
        {
            "opportunityId": "proxy-only-missing-reverse",
            "optimizationScore": 0.62,
            "dimensions": {
                "ownCoverage": {"value": {}},
                "keywordDemand": {"score": 0.7},
                "demandCluster": {"score": 0.2},
                "reverseEvidence": {"value": []},
            },
        },
        {
            "opportunityId": "validated-no-reverse-needed",
            "optimizationScore": 0.72,
            "dimensions": {
                "ownCoverage": {"value": {}},
                "keywordDemand": {"score": 0.0},
                "demandCluster": {"score": 0.9},
                "reverseEvidence": {"value": []},
            },
        },
    ]

    result = compute_reverse_coverage(vectors)

    assert result.rate == 0.5
    assert result.should_have_count == 2
    assert result.attached_count == 1
    assert result.should_have_ids == ["own-covered", "proxy-only-missing-reverse"]
    assert result.attached_ids == ["own-covered"]
    assert result.missing_ids == ["proxy-only-missing-reverse"]


def test_reverse_coverage_treats_reverse_refs_and_action_scale_as_coverage_inputs() -> None:
    vectors = [
        {
            "opportunityId": "new-product-scale",
            "optimizationScore": 0.86,
            "dimensions": {
                "ownCoverage": {"value": {}},
                "keywordDemand": {"score": 0.0},
                "demandCluster": {"score": 0.9},
                "verifiableAction": {"value": "新品/改品验证"},
                "reverseEvidence": {"supportingEvidenceRefs": ["rev_001"], "value": []},
            },
        },
        {
            "opportunityId": "link-fission-scale",
            "optimizationScore": 0.78,
            "dimensions": {
                "ownCoverage": {"value": {}},
                "keywordDemand": {"score": 0.0},
                "demandCluster": {"score": 0.9},
                "verifiableAction": {"value": "链接裂变放大"},
                "reverseEvidence": {"counterEvidenceRefs": ["rev_002"], "value": []},
            },
        },
    ]

    result = compute_reverse_coverage(vectors)

    assert result.rate == 1.0
    assert result.should_have_count == 2
    assert result.attached_count == 2
    assert result.attached_ids == ["new-product-scale", "link-fission-scale"]


def test_run_eval_report_uses_canonical_reverse_coverage(tmp_path: Path) -> None:
    root = tmp_path / "artifact"
    vector_matrix = {
        "schemaVersion": "0.1.0",
        "taskId": "artifact",
        "skillName": "opportunity-vector-optimizer",
        "opportunityVectors": [
            {
                "opportunityId": "covered",
                "optimizationScore": 0.8,
                "dimensions": {
                    "ownCoverage": {"value": {"coveredTerms": ["高颅顶"]}},
                    "keywordDemand": {"score": 0.0},
                    "demandCluster": {"score": 0.9},
                    "reverseEvidence": {"value": ["自有已覆盖：高颅顶"]},
                },
            },
            {
                "opportunityId": "missing",
                "optimizationScore": 0.2,
                "dimensions": {
                    "ownCoverage": {"value": {}},
                    "keywordDemand": {"score": 0.8},
                    "demandCluster": {"score": 0.1},
                    "reverseEvidence": {"value": []},
                },
            },
        ],
    }
    path = root / "insight/opportunity_vector_matrix.json"
    path.parent.mkdir(parents=True)
    path.write_text(json.dumps(vector_matrix), encoding="utf-8")

    report = build_report(root, "reverse_fixture")

    assert report.L2.opportunityQuality.reverseEvidenceCoverageRate == 0.5
    assert report.L2.opportunityQuality.reverseEvidenceAttachedRate == 0.5
    assert report.L2.opportunityQuality.reverseCoverageConsistencyPass is True


def test_baseline_diff_reports_reverse_coverage_consistency(tmp_path: Path) -> None:
    baseline = tmp_path / "baseline"
    baseline.mkdir()
    (baseline / "L0_metrics.json").write_text("{}", encoding="utf-8")
    (baseline / "L1_metrics.json").write_text("{}", encoding="utf-8")
    (baseline / "L2_metrics.json").write_text(
        json.dumps({"opportunityQuality": {"visibleOpportunityCount": 1, "validatedOpportunityCount": 1}}),
        encoding="utf-8",
    )
    (baseline / "artifacts_digest.json").write_text("{}", encoding="utf-8")
    current = tmp_path / "run_eval_report.json"
    current.write_text(
        json.dumps({
            "fixtureId": "reverse_fixture",
            "L2": {
                "opportunityQuality": {
                    "visibleOpportunityCount": 1,
                    "validatedOpportunityCount": 1,
                    "reverseCoverageConsistencyPass": True,
                }
            },
        }),
        encoding="utf-8",
    )

    report = build_diff(current, baseline)

    assert report.reverseCoverageConsistencyPass is True
