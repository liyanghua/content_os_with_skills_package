from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SKILL_PATH = ROOT / "skills/reasoning/demand-analysis/SKILL.md"
TEMPLATE_PATH = ROOT / "skills/reasoning/demand-analysis/templates/demand_signals.json"
VALIDATOR_PATH = ROOT / "skills/reasoning/demand-analysis/scripts/validate_demand_analysis.py"
PYTHON = sys.executable


def test_skill_documents_runtime_discovery_and_preflight_contract() -> None:
    text = SKILL_PATH.read_text(encoding="utf-8")

    for required in (
        "Input Discovery",
        "{artifactRoot}/evidence/evidence_pack.json",
        "{artifactRoot}/strategy/resolved_parameter_pack.json",
        "{artifactRoot}/strategy/analysis_strategy_trace.json",
        "Preflight",
        "Output Contract",
        "Effect Evaluation",
        "validate_demand_analysis.py",
    ):
        assert required in text


def test_demand_signals_template_contains_self_validation_fields() -> None:
    template = json.loads(TEMPLATE_PATH.read_text(encoding="utf-8"))
    signal = template["demandSignals"][0]

    for required in ("inputRefs", "preflight", "evidenceCoverage", "qualityEval"):
        assert required in template

    for required in ("sourceEvidenceTypes", "classificationRisk", "whyThisIsDemand"):
        assert required in signal


def write_json(path: Path, data: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def make_artifact_root(tmp_path: Path, *, include_strategy: bool = True) -> Path:
    artifact_root = tmp_path / "task"
    evidence_pack = {
        "evidencePackId": "pack_1",
        "taskId": "task_1",
        "categoryProfile": {"categoryId": "50023285", "categoryName": "刘海片"},
        "evidenceBlocks": [
            {
                "evidenceId": "ev_1",
                "type": "commentEvidence",
                "usableFor": ["demandStrength"],
            },
            {
                "evidenceId": "ev_2",
                "type": "engagementEvidence",
                "usableFor": ["contentPotential"],
            },
        ],
    }
    write_json(artifact_root / "evidence/evidence_pack.json", evidence_pack)
    if include_strategy:
        write_json(
            artifact_root / "strategy/resolved_parameter_pack.json",
            {
                "resolvedPackId": "resolved_1",
                "resolvedFactWeights": {"explicitPain": 1.0},
                "activeGates": ["visualOnlyClaim"],
            },
        )
        write_json(
            artifact_root / "strategy/analysis_strategy_trace.json",
            {"resolvedPackId": "resolved_1", "fallbackFlags": {}},
        )
    return artifact_root


def test_validator_accepts_valid_demand_analysis_output(tmp_path: Path) -> None:
    artifact_root = make_artifact_root(tmp_path)
    write_json(
        artifact_root / "reasoning/demand_signals.json",
        {
            "taskId": "task_1",
            "inputRefs": {},
            "preflight": {"status": "passed", "issues": []},
            "evidenceCoverage": {"demandStrengthCount": 1},
            "appliedFactWeights": {"explicitPain": 1.0},
            "activeGates": ["visualOnlyClaim"],
            "demandSignals": [
                {
                    "signalId": "ds_1",
                    "customer": "年轻女性",
                    "scenario": "想换刘海但不想剪发",
                    "painOrJob": "担心剪坏或不自然",
                    "desiredOutcome": "快速试出自然刘海效果",
                    "objections": ["担心佩戴痕迹"],
                    "strength": "medium",
                    "supportingEvidenceIds": ["ev_1"],
                    "counterEvidenceIds": [],
                    "missingEvidence": ["缺少购买转化证据"],
                    "appliedRules": ["commentEvidence only"],
                    "confidence": "medium",
                    "sourceEvidenceTypes": ["commentEvidence"],
                    "classificationRisk": [],
                    "whyThisIsDemand": "用户评论直接表达了想试刘海但担心不自然的任务。",
                }
            ],
            "demandGapReport": ["缺少购买转化证据"],
            "qualityEval": {"overallPass": True, "score": 90, "issues": []},
        },
    )
    write_json(artifact_root / "reasoning/demand_gap_report.json", {"gaps": []})

    result = subprocess.run(
        [str(PYTHON), "-B", str(VALIDATOR_PATH), "--artifact-root", str(artifact_root)],
        cwd=ROOT,
        text=True,
        capture_output=True,
        check=False,
    )

    assert result.returncode == 0, result.stdout + result.stderr
    assert "overallPass=True" in result.stdout


def test_validator_rejects_non_demand_supporting_evidence(tmp_path: Path) -> None:
    artifact_root = make_artifact_root(tmp_path)
    write_json(
        artifact_root / "reasoning/demand_signals.json",
        {
            "taskId": "task_1",
            "inputRefs": {},
            "preflight": {"status": "passed", "issues": []},
            "evidenceCoverage": {"demandStrengthCount": 1},
            "appliedFactWeights": {"explicitPain": 1.0},
            "activeGates": [],
            "demandSignals": [
                {
                    "signalId": "ds_1",
                    "strength": "strong",
                    "supportingEvidenceIds": ["ev_2"],
                    "sourceEvidenceTypes": ["engagementEvidence"],
                    "classificationRisk": [],
                    "whyThisIsDemand": "互动高。",
                }
            ],
            "demandGapReport": [],
            "qualityEval": {"overallPass": True, "score": 90, "issues": []},
        },
    )
    write_json(artifact_root / "reasoning/demand_gap_report.json", {"gaps": []})

    result = subprocess.run(
        [str(PYTHON), "-B", str(VALIDATOR_PATH), "--artifact-root", str(artifact_root)],
        cwd=ROOT,
        text=True,
        capture_output=True,
        check=False,
    )

    assert result.returncode != 0
    assert "not demandStrength/commentEvidence" in result.stdout


def test_validator_reports_missing_resolved_pack(tmp_path: Path) -> None:
    artifact_root = make_artifact_root(tmp_path, include_strategy=False)

    result = subprocess.run(
        [str(PYTHON), "-B", str(VALIDATOR_PATH), "--artifact-root", str(artifact_root)],
        cwd=ROOT,
        text=True,
        capture_output=True,
        check=False,
    )

    assert result.returncode != 0
    assert "run parameter-pack-management" in result.stdout
