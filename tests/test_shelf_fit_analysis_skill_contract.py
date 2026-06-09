from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SKILL_PATH = ROOT / "skills/reasoning/shelf-fit-analysis/SKILL.md"
TEMPLATE_PATH = ROOT / "skills/reasoning/shelf-fit-analysis/templates/shelf_fit_report.json"
VALIDATOR_PATH = ROOT / "skills/reasoning/shelf-fit-analysis/scripts/validate_shelf_fit_analysis.py"
PYTHON = sys.executable


def write_json(path: Path, data: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def make_shelf_artifact_root(
    tmp_path: Path,
    *,
    refs: list[str] | None = None,
    own_fit: str = "unknown",
    enterprise_gap: list[str] | None = None,
    differentiation_angles: list[str] | None = None,
    parity_risk: str = "medium",
    include_competitive: bool = True,
    evidence_type: str = "shelf",
    own_identity: bool = False,
    bad_business_text: bool = False,
    include_ownership_resolution: bool = False,
) -> Path:
    artifact_root = tmp_path / "task"
    if evidence_type == "comment":
        block = {
            "evidenceId": "ev_comment",
            "type": "commentEvidence",
            "usableFor": ["demandStrength"],
            "rawExcerpt": "这个刘海片有链接吗？",
        }
        evidence_refs = ["ev_comment"]
    else:
        block = {
            "evidenceId": "ev_shelf",
            "type": "shelfEvidence",
            "subType": "monthly_speed_goods",
            "usableFor": ["shelfFit", "trendStrength"],
            "rawExcerpt": "刘海假发女片头顶自然真发蓬松增发量无痕轻薄高颅顶遮白发补发片",
            "facts": {
                "goodsName": "刘海假发女片头顶自然真发蓬松增发量无痕轻薄高颅顶遮白发补发片",
                "sellingPoint": "全真发、无边网、轻薄透气、高颅顶遮白发。",
                "priceBand": "59-129",
                "salesRevenueMoM": "91.7867",
                "brandName": "天空树" if own_identity else "君知否",
                "shopName": "天空树旗舰店" if own_identity else "君知否假发旗舰店",
                "shopId": "369140217" if own_identity else "competitor_shop_1",
            },
        }
        evidence_refs = ["ev_shelf"]
    if refs is not None:
        evidence_refs = refs

    enterprise_gap = ["缺少自有 SKU 数据"] if enterprise_gap is None else enterprise_gap
    differentiation_angles = ["更轻薄网底和真实近景证明"] if differentiation_angles is None else differentiation_angles

    competitive = {
        "competitorAlreadyCovers": True,
        "competitorProofLevel": "strong",
        "competitorWeaknesses": ["主图证明强但评价证明不足"],
        "parityRisk": parity_risk,
        "differentiationAngles": differentiation_angles,
        "ownDifferentiationReadiness": "weak" if not differentiation_angles else "medium",
        "requiredShelfChanges": ["补齐近景主图和评价证明"],
        "supportingCompetitorEvidenceIds": evidence_refs,
    }

    signal = {
        "signalId": "sf_1",
        "opportunityDirectionRef": "高颅顶遮白发补发片",
        "businessMeaning": "竞品天空树已经用高颅顶、遮白发和轻薄无痕承接该方向，自有货架需要找到差异化证明。" if bad_business_text else "竞品已经用高颅顶、遮白发和轻薄无痕承接该方向，自有货架需要找到差异化证明。",
        "competitorShelfFit": "strong",
        "ownShelfFit": own_fit,
        "priceBandFit": "medium",
        "skuFit": "unknown",
        "mainImageProof": "medium",
        "reviewProof": "weak",
        "linkStructureFit": "unknown",
        "supportingEvidenceIds": evidence_refs,
        "counterEvidenceIds": [],
        "enterpriseGap": enterprise_gap,
        "shelfGaps": ["缺少自有商品链接和评价证明"],
        "recommendedFixes": ["补齐高颅顶遮白发 SKU 与近景证明"],
        "appliedRules": ["competitor shelf fit requires differentiation"],
        "sourceEvidenceTypes": ["shelfEvidence"],
        "classificationRisk": [],
    }
    if include_competitive:
        signal["competitiveDifferentiation"] = competitive
    if include_ownership_resolution:
        signal["ownMarketPerformance"] = {
            "hasOwnMarketProof": own_identity,
            "supportingOwnMarketEvidenceIds": evidence_refs if own_identity else [],
            "businessMeaning": "自有品牌已在市场榜单验证该方向" if own_identity else "",
        }
        signal["competitorComparison"] = {
            "trueCompetitorEvidenceIds": [] if own_identity else evidence_refs,
            "competitorBrands": [] if own_identity else ["君知否"],
            "competitorAlreadyCovers": not own_identity,
            "differentiationRequired": not own_identity,
        }

    write_json(artifact_root / "evidence/evidence_pack.json", {"evidenceBlocks": [block]})
    write_json(
        artifact_root / "strategy/resolved_parameter_pack.json",
        {
            "resolvedPackId": "resolved_1",
            "resolvedDimensionWeights": {"shelfFit": 0.12, "ownProductFit": 0.12, "competitionGap": 0.1},
            "resolvedFactWeights": {"priceBandCapability": 0.7, "reviewProof": 0.7, "competitorPattern": 0.6},
            "activeGates": ["noShelfFit", "noEnterpriseFit"],
            "enterpriseIdentity": {
                "ownBrandNames": ["天空树"],
                "ownBrandAliases": ["Sky Tree"],
                "ownShopNames": ["天空树旗舰店", "沐妍假发旗舰店"],
                "ownShopIds": ["369140217"],
                "matchPolicy": "exact_or_alias",
            } if own_identity or bad_business_text or include_ownership_resolution else {},
        },
    )
    ownership_resolution = {
        "identitySource": "resolved_parameter_pack.enterpriseIdentity",
        "ownBrandNames": ["天空树"] if (own_identity or bad_business_text or include_ownership_resolution) else [],
        "ownShopNames": ["天空树旗舰店", "沐妍假发旗舰店"] if (own_identity or bad_business_text or include_ownership_resolution) else [],
        "ownShopIds": ["369140217"] if (own_identity or bad_business_text or include_ownership_resolution) else [],
        "ownMarketEvidenceIds": evidence_refs if own_identity else [],
        "ownEnterpriseEvidenceIds": [],
        "competitorEvidenceIds": [] if own_identity else evidence_refs,
        "excludedOwnEvidenceIds": evidence_refs if own_identity else [],
        "ownershipWarnings": [],
    }
    write_json(
        artifact_root / "reasoning/shelf_fit_report.json",
        {
            "taskId": "task_1",
            "inputRefs": {},
            "preflight": {"status": "passed", "issues": []},
            "evidenceCoverage": {"shelfFitCount": 1, "productEvidenceCount": 0, "competitorEvidenceCount": 1},
            "appliedDimensionWeights": {"shelfFit": 0.12, "competitionGap": 0.1},
            "appliedFactWeights": {"priceBandCapability": 0.7, "competitorPattern": 0.6},
            "activeGates": ["noShelfFit", "noEnterpriseFit"],
            **({"ownershipResolution": ownership_resolution} if include_ownership_resolution else {}),
            "shelfFitSignals": [signal],
            "qualityEval": {"overallPass": True, "score": 90, "issues": []},
        },
    )
    return artifact_root


def test_skill_documents_runtime_contract_and_card_handoff() -> None:
    text = SKILL_PATH.read_text(encoding="utf-8")
    for required in (
        "Input Discovery",
        "Preflight",
        "Output Contract",
        "Effect Evaluation",
        "validate_shelf_fit_analysis.py",
        "analysis-card-visualization",
        "{artifactRoot}/reasoning/shelf_fit_report.json",
        "competitiveDifferentiation",
    ):
        assert required in text


def test_shelf_template_contains_self_validation_and_competitive_fields() -> None:
    template = json.loads(TEMPLATE_PATH.read_text(encoding="utf-8"))
    signal = template["shelfFitSignals"][0]

    for required in ("inputRefs", "preflight", "evidenceCoverage", "appliedDimensionWeights", "appliedFactWeights", "activeGates", "ownershipResolution", "qualityEval"):
        assert required in template
    for required in ("businessMeaning", "sourceEvidenceTypes", "classificationRisk", "competitiveDifferentiation", "ownMarketPerformance", "competitorComparison"):
        assert required in signal
    for required in (
        "competitorAlreadyCovers",
        "competitorProofLevel",
        "competitorWeaknesses",
        "parityRisk",
        "differentiationAngles",
        "ownDifferentiationReadiness",
        "requiredShelfChanges",
        "supportingCompetitorEvidenceIds",
    ):
        assert required in signal["competitiveDifferentiation"]
    for required in ("ownBrandNames", "ownShopNames", "ownShopIds", "ownMarketEvidenceIds", "competitorEvidenceIds", "excludedOwnEvidenceIds"):
        assert required in template["ownershipResolution"]


def test_validator_accepts_valid_shelf_fit_with_competitive_differentiation(tmp_path: Path) -> None:
    artifact_root = make_shelf_artifact_root(tmp_path)

    result = subprocess.run(
        [str(PYTHON), "-B", str(VALIDATOR_PATH), "--artifact-root", str(artifact_root)],
        cwd=ROOT,
        text=True,
        capture_output=True,
        check=False,
    )

    assert result.returncode == 0, result.stdout + result.stderr
    assert "overallPass=True" in result.stdout


def test_validator_requires_competitive_differentiation_when_competitor_fit_is_strong(tmp_path: Path) -> None:
    artifact_root = make_shelf_artifact_root(tmp_path, include_competitive=False)

    result = subprocess.run(
        [str(PYTHON), "-B", str(VALIDATOR_PATH), "--artifact-root", str(artifact_root)],
        cwd=ROOT,
        text=True,
        capture_output=True,
        check=False,
    )

    assert result.returncode != 0
    assert "competitiveDifferentiation" in result.stdout


def test_validator_requires_differentiation_or_high_parity_risk(tmp_path: Path) -> None:
    artifact_root = make_shelf_artifact_root(tmp_path, differentiation_angles=[], parity_risk="medium")

    result = subprocess.run(
        [str(PYTHON), "-B", str(VALIDATOR_PATH), "--artifact-root", str(artifact_root)],
        cwd=ROOT,
        text=True,
        capture_output=True,
        check=False,
    )

    assert result.returncode != 0
    assert "parityRisk=high" in result.stdout


def test_validator_rejects_assumed_own_fit_without_enterprise_data(tmp_path: Path) -> None:
    artifact_root = make_shelf_artifact_root(tmp_path, own_fit="medium", enterprise_gap=[])

    result = subprocess.run(
        [str(PYTHON), "-B", str(VALIDATOR_PATH), "--artifact-root", str(artifact_root)],
        cwd=ROOT,
        text=True,
        capture_output=True,
        check=False,
    )

    assert result.returncode != 0
    assert "ownShelfFit" in result.stdout


def test_validator_rejects_comment_only_shelf_fit(tmp_path: Path) -> None:
    artifact_root = make_shelf_artifact_root(tmp_path, evidence_type="comment")

    result = subprocess.run(
        [str(PYTHON), "-B", str(VALIDATOR_PATH), "--artifact-root", str(artifact_root)],
        cwd=ROOT,
        text=True,
        capture_output=True,
        check=False,
    )

    assert result.returncode != 0
    assert "not shelf/product evidence" in result.stdout


def test_validator_rejects_own_brand_in_competitor_evidence_refs(tmp_path: Path) -> None:
    artifact_root = make_shelf_artifact_root(tmp_path, own_identity=True, include_ownership_resolution=True)

    result = subprocess.run(
        [str(PYTHON), "-B", str(VALIDATOR_PATH), "--artifact-root", str(artifact_root)],
        cwd=ROOT,
        text=True,
        capture_output=True,
        check=False,
    )

    assert result.returncode != 0
    assert "own brand/shop evidence cannot be competitor evidence" in result.stdout


def test_validator_rejects_business_copy_that_labels_own_brand_as_competitor(tmp_path: Path) -> None:
    artifact_root = make_shelf_artifact_root(tmp_path, bad_business_text=True, include_ownership_resolution=True)

    result = subprocess.run(
        [str(PYTHON), "-B", str(VALIDATOR_PATH), "--artifact-root", str(artifact_root)],
        cwd=ROOT,
        text=True,
        capture_output=True,
        check=False,
    )

    assert result.returncode != 0
    assert "own brand cannot be labeled as competitor" in result.stdout


def test_validator_accepts_own_market_proof_when_excluded_from_competitor_refs(tmp_path: Path) -> None:
    artifact_root = make_shelf_artifact_root(
        tmp_path,
        refs=[],
        own_identity=True,
        include_ownership_resolution=True,
    )
    shelf_path = artifact_root / "reasoning/shelf_fit_report.json"
    shelf = json.loads(shelf_path.read_text(encoding="utf-8"))
    signal = shelf["shelfFitSignals"][0]
    signal["supportingEvidenceIds"] = ["ev_shelf"]
    signal["competitorShelfFit"] = "unknown"
    signal["businessMeaning"] = "自有品牌已在市场榜单验证高颅顶遮白发方向，真实竞品对比仍需补充。"
    signal["competitiveDifferentiation"]["competitorAlreadyCovers"] = False
    signal["competitiveDifferentiation"]["competitorProofLevel"] = "unknown"
    signal["competitiveDifferentiation"]["supportingCompetitorEvidenceIds"] = []
    signal["competitiveDifferentiation"]["differentiationAngles"] = []
    signal["competitiveDifferentiation"]["parityRisk"] = "high"
    signal["competitiveDifferentiation"]["ownDifferentiationReadiness"] = "unknown"
    signal["ownMarketPerformance"]["hasOwnMarketProof"] = True
    signal["ownMarketPerformance"]["supportingOwnMarketEvidenceIds"] = ["ev_shelf"]
    signal["competitorComparison"]["trueCompetitorEvidenceIds"] = []
    shelf["ownershipResolution"]["ownMarketEvidenceIds"] = ["ev_shelf"]
    shelf["ownershipResolution"]["competitorEvidenceIds"] = []
    shelf["ownershipResolution"]["excludedOwnEvidenceIds"] = ["ev_shelf"]
    write_json(shelf_path, shelf)

    result = subprocess.run(
        [str(PYTHON), "-B", str(VALIDATOR_PATH), "--artifact-root", str(artifact_root)],
        cwd=ROOT,
        text=True,
        capture_output=True,
        check=False,
    )

    assert result.returncode == 0, result.stdout + result.stderr
    assert "overallPass=True" in result.stdout
