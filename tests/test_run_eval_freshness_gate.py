from __future__ import annotations

import json
import time
from pathlib import Path

from skills.shared.contracts.lineage import file_sha256, with_lineage
from skills.shared.eval.scripts.build_run_eval_report import (
    _compute_input_freshness,
    build_report,
)


def _write_json(path: Path, payload: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")


def test_fresh_lineage_passes_for_existing_key_artifact(tmp_path: Path) -> None:
    root = tmp_path / "artifact"
    raw = root / "collection/raw_manifest.json"
    upstream = root / "evidence/evidence_pack.json"
    downstream = root / "opportunity/business_brief.json"
    _write_json(raw, {"raw": True})
    _write_json(
        upstream,
        with_lineage({"evidenceBlocks": []}, [raw], artifact_root=root),
    )
    _write_json(
        downstream,
        with_lineage({"summary": "ok"}, [upstream], artifact_root=root),
    )

    freshness_pass, stale = _compute_input_freshness(root)

    assert freshness_pass is True
    assert stale == []


def test_sha_mismatch_marks_downstream_stale(tmp_path: Path) -> None:
    root = tmp_path / "artifact"
    raw = root / "collection/raw_manifest.json"
    upstream = root / "evidence/evidence_pack.json"
    downstream = root / "opportunity/business_brief.json"
    _write_json(raw, {"raw": True})
    _write_json(upstream, with_lineage({"version": 1}, [raw], artifact_root=root))
    _write_json(
        downstream,
        with_lineage({"summary": "based on v1"}, [upstream], artifact_root=root),
    )
    time.sleep(0.01)
    _write_json(upstream, {"version": 2})

    freshness_pass, stale = _compute_input_freshness(root)

    assert freshness_pass is False
    assert any("business_brief.json:sha_mismatch:evidence/evidence_pack.json" in item for item in stale)


def test_missing_lineage_on_existing_freshness_artifact_fails(tmp_path: Path) -> None:
    root = tmp_path / "artifact"
    _write_json(root / "opportunity/business_brief.json", {"summary": "legacy"})

    freshness_pass, stale = _compute_input_freshness(root)

    assert freshness_pass is False
    assert stale == ["opportunity/business_brief.json:missing_lineage"]


def test_static_strategy_config_missing_upstream_lineage_is_nonblocking(tmp_path: Path) -> None:
    root = tmp_path / "artifact"
    config = root / "strategy/category_profile.json"
    downstream = root / "opportunity/business_brief.json"
    _write_json(
        config,
        {
            "category": {"categoryName": "入户地垫"},
            "lineage": {"sourceDocs": ["docs/specs/category_onboarding_adaptation_task_plan.md"]},
        },
    )
    _write_json(
        downstream,
        with_lineage({"summary": "based on static config"}, [config], artifact_root=root),
    )

    freshness_pass, stale = _compute_input_freshness(root)

    assert freshness_pass is True
    assert stale == []


def test_persona_clean_evidence_feedback_edge_is_nonblocking(tmp_path: Path) -> None:
    root = tmp_path / "artifact"
    clean = root / "insight/social_persona_segments_clean.json"
    evidence = root / "evidence/evidence_pack.json"
    _write_json(
        clean,
        {
            "segments": [],
            "lineage": {
                "upstream": [
                    {
                        "path": "evidence/evidence_pack.json",
                        "sha256": "old-evidence-sha",
                    }
                ]
            },
        },
    )
    _write_json(evidence, with_lineage({"evidenceBlocks": []}, [clean], artifact_root=root))

    freshness_pass, stale = _compute_input_freshness(root)

    assert freshness_pass is True
    assert stale == []


def test_legacy_score_gate_staleness_is_nonblocking_when_e2e_standard_gate_exists(tmp_path: Path) -> None:
    root = tmp_path / "artifact"
    raw = root / "collection/raw.json"
    optimizer = root / "insight/opportunity_optimization_result.json"
    legacy_score_gate = root / "opportunity/score_gate_result.json"
    _write_json(raw, {"ok": True})
    _write_json(optimizer, {"version": 1})
    _write_json(
        legacy_score_gate,
        with_lineage({"legacy": True}, [optimizer], artifact_root=root),
    )
    standard_gate = root / "opportunity/opportunity_standard_gate.json"
    action_quality = root / "opportunity/action_quality_report.json"
    business_brief = root / "opportunity/business_brief.json"
    _write_json(standard_gate, with_lineage({"opportunityGateEntries": []}, [raw], artifact_root=root))
    _write_json(action_quality, with_lineage({"actions": []}, [raw], artifact_root=root))
    _write_json(
        business_brief,
        with_lineage({"briefMode": "e2e_direct_p1_p2"}, [standard_gate, action_quality], artifact_root=root),
    )
    _write_json(optimizer, with_lineage({"version": 2}, [raw], artifact_root=root))

    freshness_pass, stale = _compute_input_freshness(root)

    assert freshness_pass is True
    assert stale == []


def test_missing_future_artifacts_are_skipped(tmp_path: Path) -> None:
    root = tmp_path / "artifact"
    root.mkdir()

    report = build_report(root, "empty_fixture")

    assert report.inputFreshnessPass is True
    assert report.staleArtifactCount == 0
    assert report.staleArtifacts == []


def test_report_exposes_stale_artifact_fields(tmp_path: Path) -> None:
    root = tmp_path / "artifact"
    raw = root / "collection/raw_manifest.json"
    upstream = root / "evidence/evidence_pack.json"
    downstream = root / "opportunity/business_brief.json"
    _write_json(raw, {"raw": True})
    _write_json(upstream, with_lineage({"version": 1}, [raw], artifact_root=root))
    _write_json(
        downstream,
        {
            "summary": "wrong hash",
            "lineage": {
                "upstream": [
                    {
                        "path": "evidence/evidence_pack.json",
                        "sha256": "not-the-real-sha",
                        "generatedAt": "2026-06-10T00:00:00+00:00",
                        "artifactType": "evidence_pack",
                    }
                ]
            },
        },
    )

    report = build_report(root, "stale_fixture")

    assert file_sha256(upstream) != "not-the-real-sha"
    assert report.inputFreshnessPass is False
    assert report.staleArtifactCount == 1
    assert report.staleArtifacts[0].startswith("opportunity/business_brief.json:sha_mismatch")
    assert report.verdicts[0].layer == "Freshness"
    assert report.verdicts[0].passed is False
