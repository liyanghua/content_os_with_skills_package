from __future__ import annotations

import json
from pathlib import Path

from skills.shared.contracts.lineage import build_lineage, file_sha256, with_lineage

ROOT = Path(__file__).resolve().parents[1]


def test_build_lineage_records_existing_upstream_with_relative_path(tmp_path: Path) -> None:
    root = tmp_path / "artifact"
    source = root / "insight/input.json"
    source.parent.mkdir(parents=True)
    source.write_text(json.dumps({"ok": True}) + "\n", encoding="utf-8")

    lineage = build_lineage([source, root / "missing.json", source], artifact_root=root)

    assert len(lineage["upstream"]) == 1
    ref = lineage["upstream"][0]
    assert ref["path"] == "insight/input.json"
    assert ref["sha256"] == file_sha256(source)
    assert ref["artifactType"] == "input"
    assert ref["generatedAt"]


def test_with_lineage_attaches_lineage_without_changing_payload_content(tmp_path: Path) -> None:
    source = tmp_path / "raw.json"
    source.write_text("{}\n", encoding="utf-8")
    payload = {"skillName": "test-skill", "items": [1, 2]}

    result = with_lineage(payload, [source], artifact_root=tmp_path)

    assert result["skillName"] == "test-skill"
    assert result["items"] == [1, 2]
    assert result["lineage"]["upstream"][0]["path"] == "raw.json"


def test_tp_p0_1_builders_import_lineage_helper() -> None:
    builder_paths = [
        ROOT / "skills/core/evidence-pack/scripts/build_evidence_pack.py",
        ROOT / "skills/core/social-persona-segments/scripts/build_social_persona_segments.py",
        ROOT / "skills/core/opportunity-vector-optimizer/scripts/build_opportunity_vector_optimizer.py",
        ROOT / "skills/core/opportunity-score-gate/scripts/build_score_gate_result.py",
        ROOT / "skills/reasoning/opportunity-execution-blueprint/scripts/build_execution_blueprint.py",
        ROOT / "skills/core/opportunity-action-plan/scripts/build_opportunity_action_plan.py",
        ROOT / "skills/core/opportunity-reasoning-report/scripts/build_business_brief.py",
    ]

    for path in builder_paths:
        text = path.read_text(encoding="utf-8")
        assert "from skills.shared.contracts.lineage import with_lineage" in text, path
        assert "with_lineage(" in text, path
