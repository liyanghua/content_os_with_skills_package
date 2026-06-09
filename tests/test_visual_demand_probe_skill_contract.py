from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SKILL_PATH = ROOT / "skills/reasoning/visual-demand-probe/SKILL.md"
TEMPLATE_PATH = ROOT / "skills/reasoning/visual-demand-probe/templates/visual_hypotheses.json"
VALIDATOR_PATH = ROOT / "skills/reasoning/visual-demand-probe/scripts/validate_visual_demand_probe.py"
PYTHON = sys.executable


def write_json(path: Path, data: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def make_visual_artifact_root(tmp_path: Path, *, evidence_type: str = "visual", refs: list[str] | None = None, status: str = "unverified") -> Path:
    artifact_root = tmp_path / "task"
    if evidence_type == "comment":
        block = {
            "evidenceId": "ev_comment",
            "type": "commentEvidence",
            "usableFor": ["demandStrength"],
            "rawExcerpt": "这个刘海片有链接吗？",
            "facts": {"content": "这个刘海片有链接吗？"},
        }
        evidence_refs = ["ev_comment"]
    else:
        block = {
            "evidenceId": "ev_visual",
            "type": "contentEvidence",
            "subType": "platform_content",
            "usableFor": ["contentPotential", "visualConsistency"],
            "rawExcerpt": "告别扁塌头补发片才是第一步#高颅顶假发片#增加发量",
            "facts": {
                "title": "告别扁塌头补发片才是第一步",
                "desc": "展示高颅顶、遮发缝、补发量的前后效果。",
                "coverUrl": "https://example.com/cover.jpg",
            },
        }
        evidence_refs = ["ev_visual"]
    if refs is not None:
        evidence_refs = refs

    write_json(artifact_root / "evidence/evidence_pack.json", {"evidenceBlocks": [block]})
    write_json(
        artifact_root / "strategy/resolved_parameter_pack.json",
        {
            "resolvedPackId": "resolved_1",
            "resolvedDimensionWeights": {"visualConsistency": 0.08},
            "resolvedFactWeights": {"visualPromise": 0.35, "proofAssetCapability": 0.7},
            "activeGates": ["visualOnlyClaim", "promiseProofGap"],
        },
    )
    write_json(
        artifact_root / "reasoning/visual_hypotheses.json",
        {
            "taskId": "task_1",
            "inputRefs": {},
            "preflight": {"status": "passed", "issues": []},
            "evidenceCoverage": {"visualConsistencyCount": 1, "visualEvidenceCount": 1},
            "appliedDimensionWeights": {"visualConsistency": 0.08},
            "appliedFactWeights": {"visualPromise": 0.35},
            "activeGates": ["visualOnlyClaim", "promiseProofGap"],
            "visualPromises": [
                {
                    "promiseId": "vp_1",
                    "promise": "高颅顶和遮发缝能被即时看见",
                    "businessMeaning": "视觉内容正在强调补发片对头顶蓬松和遮白发的即时效果。",
                    "visualElements": ["高颅顶", "遮发缝", "前后对比"],
                    "proofPattern": "before_after",
                    "supportingEvidenceIds": evidence_refs,
                    "counterEvidenceIds": [],
                    "proofGapIds": ["缺少真实佩戴近景"],
                    "missingEvidence": ["缺少评论或评价证明用户确实为此购买"],
                    "appliedRules": ["visualConsistency proof only"],
                    "sourceEvidenceTypes": ["contentEvidence"],
                    "classificationRisk": [],
                    "whyThisIsVisualPromise": "内容标题和描述展示了高颅顶与遮发缝效果。",
                    "whyThisIsNotDemand": "这是视觉承诺，不是用户显式需求。",
                    "confidence": "medium",
                }
            ],
            "visualDemandHypotheses": [
                {
                    "hypothesisId": "vh_1",
                    "hypothesis": "用户可能希望用补发片快速获得高颅顶和遮发缝效果",
                    "relatedPromiseIds": ["vp_1"],
                    "requiredDemandEvidence": ["评论购买意图", "评价痛点"],
                    "status": status,
                }
            ],
            "contentShelfVisualConsistency": [],
            "visualConsistencyReport": [],
            "qualityEval": {"overallPass": True, "score": 90, "issues": []},
        },
    )
    write_json(artifact_root / "reasoning/visual_consistency_report.json", {"items": []})
    return artifact_root


def test_skill_documents_runtime_contract_and_card_handoff() -> None:
    text = SKILL_PATH.read_text(encoding="utf-8")
    for required in (
        "Input Discovery",
        "Preflight",
        "Output Contract",
        "Effect Evaluation",
        "validate_visual_demand_probe.py",
        "analysis-card-visualization",
        "{artifactRoot}/reasoning/visual_hypotheses.json",
    ):
        assert required in text


def test_visual_template_contains_self_validation_and_card_fields() -> None:
    template = json.loads(TEMPLATE_PATH.read_text(encoding="utf-8"))
    promise = template["visualPromises"][0]
    hypothesis = template["visualDemandHypotheses"][0]

    for required in ("inputRefs", "preflight", "evidenceCoverage", "appliedDimensionWeights", "appliedFactWeights", "qualityEval"):
        assert required in template
    assert "visualMediaAssetCount" in template["evidenceCoverage"]
    for required in ("businessMeaning", "sourceEvidenceTypes", "classificationRisk", "whyThisIsVisualPromise", "whyThisIsNotDemand"):
        assert required in promise
    assert "visualEvidenceAssets" in promise
    for required in ("requiredDemandEvidence", "status"):
        assert required in hypothesis


def test_validator_accepts_valid_visual_probe(tmp_path: Path) -> None:
    artifact_root = make_visual_artifact_root(tmp_path)

    result = subprocess.run(
        [str(PYTHON), "-B", str(VALIDATOR_PATH), "--artifact-root", str(artifact_root)],
        cwd=ROOT,
        text=True,
        capture_output=True,
        check=False,
    )

    assert result.returncode == 0, result.stdout + result.stderr
    assert "overallPass=True" in result.stdout


def test_validator_accepts_traceable_visual_media_asset(tmp_path: Path) -> None:
    artifact_root = make_visual_artifact_root(tmp_path)
    visual_path = artifact_root / "reasoning/visual_hypotheses.json"
    visual = json.loads(visual_path.read_text(encoding="utf-8"))
    visual["visualPromises"][0]["visualEvidenceAssets"] = [
        {
            "assetId": "asset_1",
            "assetType": "cover",
            "url": "https://example.com/cover.jpg",
            "sourceEvidenceId": "ev_visual",
            "displayRole": "primary",
            "caption": "视频封面展示高颅顶和遮发缝效果",
            "traceStatus": "found",
        }
    ]
    write_json(visual_path, visual)

    result = subprocess.run(
        [str(PYTHON), "-B", str(VALIDATOR_PATH), "--artifact-root", str(artifact_root)],
        cwd=ROOT,
        text=True,
        capture_output=True,
        check=False,
    )

    assert result.returncode == 0, result.stdout + result.stderr
    assert "visualMediaAssetCount=1" in result.stdout


def test_validator_rejects_fabricated_visual_media_asset_url(tmp_path: Path) -> None:
    artifact_root = make_visual_artifact_root(tmp_path)
    visual_path = artifact_root / "reasoning/visual_hypotheses.json"
    visual = json.loads(visual_path.read_text(encoding="utf-8"))
    visual["visualPromises"][0]["visualEvidenceAssets"] = [
        {
            "assetId": "asset_1",
            "assetType": "cover",
            "url": "https://example.com/fabricated.jpg",
            "sourceEvidenceId": "ev_visual",
            "displayRole": "primary",
            "caption": "伪造图片",
            "traceStatus": "found",
        }
    ]
    write_json(visual_path, visual)

    result = subprocess.run(
        [str(PYTHON), "-B", str(VALIDATOR_PATH), "--artifact-root", str(artifact_root)],
        cwd=ROOT,
        text=True,
        capture_output=True,
        check=False,
    )

    assert result.returncode != 0
    assert "not found in EvidenceBlock media fields" in result.stdout


def test_validator_warns_when_visual_media_exists_but_output_does_not_reference_it(tmp_path: Path) -> None:
    artifact_root = make_visual_artifact_root(tmp_path)

    result = subprocess.run(
        [str(PYTHON), "-B", str(VALIDATOR_PATH), "--artifact-root", str(artifact_root)],
        cwd=ROOT,
        text=True,
        capture_output=True,
        check=False,
    )

    assert result.returncode == 0, result.stdout + result.stderr
    assert "WARNING:" in result.stdout
    assert "has visual media fields but visualEvidenceAssets does not reference them" in result.stdout


def test_validator_rejects_visual_hypothesis_marked_as_verified_demand(tmp_path: Path) -> None:
    artifact_root = make_visual_artifact_root(tmp_path, status="verified_demand")

    result = subprocess.run(
        [str(PYTHON), "-B", str(VALIDATOR_PATH), "--artifact-root", str(artifact_root)],
        cwd=ROOT,
        text=True,
        capture_output=True,
        check=False,
    )

    assert result.returncode != 0
    assert "must not be verified demand" in result.stdout


def test_validator_rejects_comment_only_visual_probe(tmp_path: Path) -> None:
    artifact_root = make_visual_artifact_root(tmp_path, evidence_type="comment")

    result = subprocess.run(
        [str(PYTHON), "-B", str(VALIDATOR_PATH), "--artifact-root", str(artifact_root)],
        cwd=ROOT,
        text=True,
        capture_output=True,
        check=False,
    )

    assert result.returncode != 0
    assert "not visual evidence" in result.stdout


def test_validator_rejects_missing_visual_evidence_id(tmp_path: Path) -> None:
    artifact_root = make_visual_artifact_root(tmp_path, refs=["missing_ev"])

    result = subprocess.run(
        [str(PYTHON), "-B", str(VALIDATOR_PATH), "--artifact-root", str(artifact_root)],
        cwd=ROOT,
        text=True,
        capture_output=True,
        check=False,
    )

    assert result.returncode != 0
    assert "not found" in result.stdout
