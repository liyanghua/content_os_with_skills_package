from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SKILL_PATH = ROOT / "skills/reasoning/trend-insight/SKILL.md"
TEMPLATE_PATH = ROOT / "skills/reasoning/trend-insight/templates/trend_signals.json"
VALIDATOR_PATH = ROOT / "skills/reasoning/trend-insight/scripts/validate_trend_insight.py"
PYTHON = sys.executable


def write_json(path: Path, data: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def make_trend_artifact_root(tmp_path: Path, *, evidence_type: str = "speed", refs: list[str] | None = None) -> Path:
    artifact_root = tmp_path / "task"
    if evidence_type == "comment":
        evidence_block = {
            "evidenceId": "ev_comment",
            "type": "commentEvidence",
            "subType": "platform_comment",
            "usableFor": ["demandStrength"],
            "rawExcerpt": "这个刘海片有链接吗？",
            "facts": {"content": "这个刘海片有链接吗？"},
        }
        supporting_refs = ["ev_comment"]
    elif evidence_type == "keyword_proxy":
        evidence_block = {
            "evidenceId": "ev_proxy",
            "type": "engagementEvidence",
            "subType": "keyword_price_demand_proxy",
            "usableFor": ["contentPotential", "trendStrength"],
            "rawExcerpt": "关键词“白发”价格带成交上升",
            "facts": {"keyword": "白发", "aggregateRevenue": 4943944.33},
        }
        supporting_refs = ["ev_proxy"]
    else:
        evidence_block = {
            "evidenceId": "ev_speed",
            "type": "shelfEvidence",
            "subType": "monthly_speed_goods",
            "usableFor": ["shelfFit", "trendStrength"],
            "rawExcerpt": "月增速商品：轻薄高颅顶遮白发补发片",
            "facts": {
                "goodsName": "刘海假发女片头顶自然真发蓬松增发量无痕轻薄高颅顶遮白发补发片",
                "sellingPoint": "轻薄透气、高颅顶蓬松、遮白发。",
                "salesRevenueMoM": "91.7867",
            },
        }
        supporting_refs = ["ev_speed"]
    if refs is not None:
        supporting_refs = refs

    write_json(
        artifact_root / "evidence/evidence_pack.json",
        {
            "evidencePackId": "pack_1",
            "taskId": "task_1",
            "evidenceBlocks": [evidence_block],
        },
    )
    write_json(
        artifact_root / "strategy/resolved_parameter_pack.json",
        {
            "resolvedPackId": "resolved_1",
            "resolvedDimensionWeights": {"trendStrength": 0.12},
            "resolvedFactWeights": {"priceBandMovement": 0.8, "lifecycleEvidence": 0.8},
            "activeGates": ["weakDataQuality"],
        },
    )
    write_json(
        artifact_root / "reasoning/trend_signals.json",
        {
            "taskId": "task_1",
            "inputRefs": {},
            "preflight": {"status": "passed", "issues": []},
            "evidenceCoverage": {"trendStrengthCount": 1, "latentTrendEvidenceCount": 1},
            "appliedDimensionWeights": {"trendStrength": 0.12},
            "appliedFactWeights": {"lifecycleEvidence": 0.8},
            "activeGates": ["weakDataQuality"],
            "trendSignals": [
                {
                    "signalId": "ts_1",
                    "trendName": "轻薄高颅顶遮白发补发片加速",
                    "trendType": "lifecycleSignal",
                    "businessMeaning": "头顶蓬松、遮白发和轻薄无痕正在形成增长方向。",
                    "trendDirection": "growing",
                    "description": "月增速商品显示轻薄高颅顶遮白发方向增长。",
                    "lifecycle": "growing",
                    "strength": "medium",
                    "supportingEvidenceIds": supporting_refs,
                    "counterEvidenceIds": [],
                    "lifecycleEvidenceIds": supporting_refs,
                    "saturationEvidenceIds": [],
                    "missingEvidence": ["缺少连续多月增速验证"],
                    "appliedRules": ["speed goods trend evidence"],
                    "sourceEvidenceTypes": ["shelfEvidence"],
                    "classificationRisk": [],
                    "whyThisIsTrend": "月增速商品出现明确 MoM 增长，说明供给和成交方向正在变化。",
                    "whyThisIsNotDemand": "这是速度和货架变化信号，不是用户显式购买需求。",
                    "confidence": "medium",
                }
            ],
            "trendLifecycleReport": [],
            "qualityEval": {"overallPass": True, "score": 90, "issues": []},
        },
    )
    write_json(artifact_root / "reasoning/trend_lifecycle_report.json", {"items": []})
    return artifact_root


def test_skill_documents_runtime_contract_and_card_handoff() -> None:
    text = SKILL_PATH.read_text(encoding="utf-8")

    for required in (
        "Input Discovery",
        "Preflight",
        "Output Contract",
        "Effect Evaluation",
        "validate_trend_insight.py",
        "analysis-card-visualization",
        "{artifactRoot}/reasoning/trend_signals.json",
    ):
        assert required in text


def test_trend_template_contains_self_validation_and_card_fields() -> None:
    template = json.loads(TEMPLATE_PATH.read_text(encoding="utf-8"))
    signal = template["trendSignals"][0]

    for required in ("inputRefs", "preflight", "evidenceCoverage", "appliedDimensionWeights", "qualityEval"):
        assert required in template

    for required in (
        "trendName",
        "businessMeaning",
        "trendDirection",
        "sourceEvidenceTypes",
        "classificationRisk",
        "whyThisIsTrend",
        "whyThisIsNotDemand",
    ):
        assert required in signal


def test_validator_accepts_speed_goods_trend(tmp_path: Path) -> None:
    artifact_root = make_trend_artifact_root(tmp_path)

    result = subprocess.run(
        [str(PYTHON), "-B", str(VALIDATOR_PATH), "--artifact-root", str(artifact_root)],
        cwd=ROOT,
        text=True,
        capture_output=True,
        check=False,
    )

    assert result.returncode == 0, result.stdout + result.stderr
    assert "overallPass=True" in result.stdout


def test_validator_accepts_keyword_proxy_when_marked_as_proxy(tmp_path: Path) -> None:
    artifact_root = make_trend_artifact_root(tmp_path, evidence_type="keyword_proxy")
    data = json.loads((artifact_root / "reasoning/trend_signals.json").read_text(encoding="utf-8"))
    data["trendSignals"][0]["trendType"] = "priceBandTrend"
    data["trendSignals"][0]["appliedRules"] = ["keyword_price_demand_proxy trend proxy"]
    write_json(artifact_root / "reasoning/trend_signals.json", data)

    result = subprocess.run(
        [str(PYTHON), "-B", str(VALIDATOR_PATH), "--artifact-root", str(artifact_root)],
        cwd=ROOT,
        text=True,
        capture_output=True,
        check=False,
    )

    assert result.returncode == 0, result.stdout + result.stderr


def test_validator_rejects_comment_only_trend(tmp_path: Path) -> None:
    artifact_root = make_trend_artifact_root(tmp_path, evidence_type="comment")

    result = subprocess.run(
        [str(PYTHON), "-B", str(VALIDATOR_PATH), "--artifact-root", str(artifact_root)],
        cwd=ROOT,
        text=True,
        capture_output=True,
        check=False,
    )

    assert result.returncode != 0
    assert "commentEvidence" in result.stdout


def test_validator_rejects_missing_evidence_id(tmp_path: Path) -> None:
    artifact_root = make_trend_artifact_root(tmp_path, refs=["missing_ev"])

    result = subprocess.run(
        [str(PYTHON), "-B", str(VALIDATOR_PATH), "--artifact-root", str(artifact_root)],
        cwd=ROOT,
        text=True,
        capture_output=True,
        check=False,
    )

    assert result.returncode != 0
    assert "not found" in result.stdout
