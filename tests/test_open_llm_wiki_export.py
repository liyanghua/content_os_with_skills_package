from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
PYTHON = sys.executable
EXPORTER = ROOT / "skills/core/opportunity-reasoning-canvas/scripts/export_open_llm_wiki_project.py"
VALIDATOR = ROOT / "skills/core/opportunity-reasoning-canvas/scripts/validate_open_llm_wiki_export.py"


def write_json(path: Path, payload: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def make_artifact_root(tmp_path: Path) -> Path:
    root = tmp_path / "entryway_export"
    write_json(root / "strategy/category_profile.json", {"category": {"categoryName": "入户地垫", "categoryId": "201829521", "industryName": "家居饰品"}})
    write_json(root / "strategy/lane_taxonomy_resolved.json", {"lanes": []})
    write_json(root / "strategy/trigger_keyword_plan.json", {"keywords": ["入户地垫"]})
    write_json(root / "evidence/evidence_pack.json", {"evidenceBlocks": [{"evidenceId": "ev_1"}], "lineage": {"upstream": []}})
    write_json(root / "insight/normalized_fact_matrix.json", {"factRows": [{"factId": "fact_1"}], "lineage": {"upstream": []}})
    write_json(root / "insight/insight_findings.json", {"demandConcentrations": [], "lineage": {"upstream": []}})
    write_json(root / "opportunity/opportunity_standard_gate.json", {"opportunityGateEntries": [], "lineage": {"upstream": []}})
    write_json(root / "opportunity/opportunity_insight_report.json", {"summary": {}, "lineage": {"upstream": []}})
    write_json(root / "opportunity/action_candidate_matrix.json", {"actions": [], "lineage": {"upstream": []}})
    write_json(root / "opportunity/action_quality_report.json", {"actions": [], "lineage": {"upstream": []}})
    write_json(root / "opportunity/business_brief.json", {"briefMode": "e2e_direct_p1_p2", "lineage": {"upstream": []}})
    (root / "opportunity/business_brief.md").parent.mkdir(parents=True, exist_ok=True)
    (root / "opportunity/business_brief.md").write_text("# 商业洞察简报\n", encoding="utf-8")
    write_json(root / "reasoning/business_object_cards.json", {"cards": [], "lineage": {"upstream": []}})
    write_json(root / "reasoning/reasoning_card_graph.json", {"nodes": [], "edges": [], "lineage": {"upstream": []}})
    write_json(root / "reasoning/card_source_mapping.json", {"mappings": [], "lineage": {"upstream": []}})
    write_json(root / "reasoning/card_reasoning_quality_report.json", {"metrics": {}, "lineage": {"upstream": []}})
    (root / "reasoning/card_reasoning_quality_report.md").parent.mkdir(parents=True, exist_ok=True)
    (root / "reasoning/card_reasoning_quality_report.md").write_text("# Card Reasoning Quality Report\n", encoding="utf-8")
    return root


def test_open_llm_wiki_export_creates_standard_project(tmp_path: Path) -> None:
    artifact_root = make_artifact_root(tmp_path)

    result = subprocess.run(
        [PYTHON, str(EXPORTER), "--artifact-root", str(artifact_root)],
        cwd=ROOT,
        text=True,
        capture_output=True,
        check=False,
    )

    assert result.returncode == 0, result.stdout + result.stderr
    project = artifact_root / "open_llm_wiki_project"
    manifest_path = project / "raw/content_os_artifacts/content_os_export_manifest.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))

    for rel in [
        "purpose.md",
        "schema.md",
        "SchemaProfile.yaml",
        "ExpertGuidanceProfile.yaml",
        "EvaluationProfile.yaml",
        "StrategyProfile.yaml",
        "raw/content_os_artifacts/content_os_export_manifest.json",
        "raw/content_os_artifacts/artifact_index.md",
        "wiki/index.md",
        "wiki/overview.md",
    ]:
        assert (project / rel).exists(), rel
    assert manifest["schemaVersion"] == "0.1.0"
    assert manifest["contentOsProject"]["categoryId"] == "201829521"
    assert manifest["artifactExportCoverageRate"] >= 0.95
    assert manifest["sourceRefCoverageRate"] >= 0.95
    assert manifest["profileGenerationPass"] is True
    assert manifest["privacyRedactionPass"] is True
    assert manifest["contentOsSourceRefUriPass"] is True
    assert all(item["sourceRef"].startswith("content_os://") for item in manifest["artifacts"])

    validator = subprocess.run(
        [PYTHON, str(VALIDATOR), "--artifact-root", str(artifact_root)],
        cwd=ROOT,
        text=True,
        capture_output=True,
        check=False,
    )
    assert validator.returncode == 0, validator.stdout + validator.stderr
