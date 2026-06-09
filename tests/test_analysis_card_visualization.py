from __future__ import annotations

import importlib.util
import json
import subprocess
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SKILL_PATH = ROOT / "skills/core/analysis-card-visualization/SKILL.md"
TEMPLATE_PATH = ROOT / "skills/core/analysis-card-visualization/templates/analysis_signal_cards.json"
I18N_PATH = ROOT / "skills/core/analysis-card-visualization/templates/i18n/zh-CN.json"
SCRIPT_PATH = ROOT / "skills/core/analysis-card-visualization/scripts/build_analysis_signal_cards.py"
PYTHON = sys.executable


def load_builder():
    spec = importlib.util.spec_from_file_location("build_analysis_signal_cards", SCRIPT_PATH)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def write_json(path: Path, data: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def make_artifact_root(
    tmp_path: Path,
    *,
    quality_pass: bool = True,
    signal_strength: str = "strong",
    evidence_refs: list[str] | None = None,
) -> Path:
    artifact_root = tmp_path / "task"
    refs = evidence_refs if evidence_refs is not None else ["ev_1"]
    write_json(
        artifact_root / "evidence/evidence_pack.json",
        {
            "evidencePackId": "pack_1",
            "taskId": "task_1",
            "categoryProfile": {"categoryId": "50023285", "categoryName": "刘海片"},
            "evidenceBlocks": [
                {
                    "evidenceId": "ev_1",
                    "type": "commentEvidence",
                    "usableFor": ["demandStrength"],
                    "rawExcerpt": "这个刘海片有链接吗，想买自然一点的。",
                    "facts": {
                        "content": "这个刘海片有链接吗，想买自然一点的。",
                        "authorNickname": "用户A",
                    },
                },
                {
                    "evidenceId": "ev_2",
                    "type": "engagementEvidence",
                    "usableFor": ["contentPotential"],
                    "rawExcerpt": "点赞很多",
                    "facts": {"likedCount": 1000},
                },
            ],
        },
    )
    write_json(
        artifact_root / "strategy/resolved_parameter_pack.json",
        {
            "resolvedPackId": "resolved_1",
            "resolvedFactWeights": {"explicitPain": 1.0, "purchaseIntent": 1.0},
            "activeGates": ["visualOnlyClaim", "promiseProofGap"],
        },
    )
    write_json(
        artifact_root / "reasoning/demand_signals.json",
        {
            "taskId": "task_1",
            "inputRefs": {"artifactRoot": str(artifact_root)},
            "preflight": {"status": "passed", "issues": []},
            "evidenceCoverage": {"demandStrengthCount": 1},
            "appliedFactWeights": {"explicitPain": 1.0, "purchaseIntent": 1.0},
            "activeGates": ["visualOnlyClaim"],
            "demandSignals": [
                {
                    "signalId": "ds_1",
                    "customer": "想尝试刘海但不想剪发的女性用户",
                    "scenario": "在刷到刘海片内容后询问购买链接",
                    "painOrJob": "想买到自然、轻薄、适配发色的刘海片",
                    "desiredOutcome": "不用剪发也能快速获得自然刘海效果",
                    "objections": ["担心佩戴痕迹明显"],
                    "strength": signal_strength,
                    "supportingEvidenceIds": refs,
                    "counterEvidenceIds": [],
                    "missingEvidence": ["缺少复购和评价数据"],
                    "appliedRules": ["commentEvidence only"],
                    "sourceEvidenceTypes": ["commentEvidence"],
                    "classificationRisk": [],
                    "whyThisIsDemand": "用户直接询问购买链接并表达购买意图。",
                    "confidence": "high",
                }
            ],
            "demandGapReport": ["缺少复购和评价数据"],
            "qualityEval": {
                "overallPass": quality_pass,
                "score": 90 if quality_pass else 60,
                "issues": [] if quality_pass else ["quality gate failed"],
            },
        },
    )
    write_json(artifact_root / "reasoning/demand_gap_report.json", {"gaps": []})
    return artifact_root


def make_trend_artifact_root(tmp_path: Path, *, refs: list[str] | None = None) -> Path:
    artifact_root = tmp_path / "trend_task"
    evidence_refs = refs if refs is not None else ["ev_trend"]
    write_json(
        artifact_root / "evidence/evidence_pack.json",
        {
            "evidencePackId": "pack_trend",
            "taskId": "trend_task",
            "evidenceBlocks": [
                {
                    "evidenceId": "ev_trend",
                    "type": "shelfEvidence",
                    "subType": "monthly_speed_goods",
                    "usableFor": ["shelfFit", "trendStrength"],
                    "rawExcerpt": "月增速商品：高颅顶遮白发补发片增长",
                    "facts": {
                        "goodsName": "刘海假发女片头顶自然真发蓬松增发量无痕轻薄高颅顶遮白发补发片",
                        "sellingPoint": "轻薄透气、高颅顶蓬松、遮白发。",
                        "salesRevenueMoM": "91.7867",
                    },
                }
            ],
        },
    )
    write_json(
        artifact_root / "strategy/resolved_parameter_pack.json",
        {
            "resolvedPackId": "resolved_trend",
            "resolvedDimensionWeights": {"trendStrength": 0.12},
            "resolvedFactWeights": {"lifecycleEvidence": 0.8},
            "activeGates": ["weakDataQuality"],
        },
    )
    write_json(
        artifact_root / "reasoning/trend_signals.json",
        {
            "taskId": "trend_task",
            "inputRefs": {},
            "preflight": {"status": "passed", "issues": []},
            "evidenceCoverage": {"trendStrengthCount": 1, "latentTrendEvidenceCount": 1},
            "appliedDimensionWeights": {"trendStrength": 0.12},
            "appliedFactWeights": {"lifecycleEvidence": 0.8},
            "activeGates": ["weakDataQuality"],
            "trendSignals": [
                {
                    "signalId": "ts_1",
                    "trendName": "高颅顶遮白发补发片加速",
                    "trendType": "lifecycleSignal",
                    "businessMeaning": "轻薄、高颅顶和遮白发组合正在形成增长方向。",
                    "trendDirection": "growing",
                    "description": "月增速商品显示高颅顶遮白发方向加速。",
                    "lifecycle": "growing",
                    "strength": "medium",
                    "supportingEvidenceIds": evidence_refs,
                    "counterEvidenceIds": [],
                    "lifecycleEvidenceIds": evidence_refs,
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


def make_visual_artifact_root(tmp_path: Path, *, refs: list[str] | None = None) -> Path:
    artifact_root = tmp_path / "visual_task"
    evidence_refs = refs if refs is not None else ["ev_visual"]
    write_json(
        artifact_root / "evidence/evidence_pack.json",
        {
            "evidenceBlocks": [
                {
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
            ],
        },
    )
    write_json(
        artifact_root / "strategy/resolved_parameter_pack.json",
        {
            "resolvedPackId": "resolved_visual",
            "resolvedDimensionWeights": {"visualConsistency": 0.08},
            "resolvedFactWeights": {"visualPromise": 0.35},
            "activeGates": ["visualOnlyClaim", "promiseProofGap"],
        },
    )
    write_json(
        artifact_root / "reasoning/visual_hypotheses.json",
        {
            "taskId": "visual_task",
            "inputRefs": {},
            "preflight": {"status": "passed", "issues": []},
            "evidenceCoverage": {"visualConsistencyCount": 1},
            "appliedDimensionWeights": {"visualConsistency": 0.08},
            "appliedFactWeights": {"visualPromise": 0.35},
            "activeGates": ["visualOnlyClaim"],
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
                    "appliedRules": ["visual proof only"],
                    "sourceEvidenceTypes": ["contentEvidence"],
                    "classificationRisk": [],
                    "whyThisIsVisualPromise": "标题和描述展示了高颅顶与遮发缝效果。",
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
                    "status": "unverified",
                }
            ],
            "contentShelfVisualConsistency": [],
            "visualConsistencyReport": [],
            "qualityEval": {"overallPass": True, "score": 90, "issues": []},
        },
    )
    write_json(artifact_root / "reasoning/visual_consistency_report.json", {"items": []})
    return artifact_root


def make_shelf_artifact_root(tmp_path: Path, *, refs: list[str] | None = None) -> Path:
    artifact_root = tmp_path / "shelf_task"
    evidence_refs = refs if refs is not None else ["ev_shelf"]
    write_json(
        artifact_root / "evidence/evidence_pack.json",
        {
            "evidenceBlocks": [
                {
                    "evidenceId": "ev_shelf",
                    "type": "shelfEvidence",
                    "subType": "monthly_speed_goods",
                    "usableFor": ["shelfFit", "trendStrength"],
                    "rawExcerpt": "刘海假发女片头顶自然真发蓬松增发量无痕轻薄高颅顶遮白发补发片",
                    "facts": {
                        "goodsName": "刘海假发女片头顶自然真发蓬松增发量无痕轻薄高颅顶遮白发补发片",
                        "sellingPoint": "全真发、无边网、轻薄透气、高颅顶遮白发。",
                        "priceBand": "59-129",
                    },
                }
            ],
        },
    )
    write_json(
        artifact_root / "strategy/resolved_parameter_pack.json",
        {
            "resolvedPackId": "resolved_shelf",
            "resolvedDimensionWeights": {"shelfFit": 0.12, "competitionGap": 0.1},
            "resolvedFactWeights": {"priceBandCapability": 0.7, "competitorPattern": 0.6},
            "activeGates": ["noShelfFit", "noEnterpriseFit"],
            "enterpriseIdentity": {
                "ownBrandNames": ["天空树"],
                "ownShopNames": ["天空树旗舰店", "沐妍假发旗舰店"],
                "ownShopIds": ["369140217"],
                "matchPolicy": "exact_or_alias",
            },
        },
    )
    write_json(
        artifact_root / "reasoning/shelf_fit_report.json",
        {
            "taskId": "shelf_task",
            "inputRefs": {},
            "preflight": {"status": "passed", "issues": []},
            "evidenceCoverage": {"shelfFitCount": 1, "competitorEvidenceCount": 1},
            "appliedDimensionWeights": {"shelfFit": 0.12, "competitionGap": 0.1},
            "appliedFactWeights": {"priceBandCapability": 0.7, "competitorPattern": 0.6},
            "activeGates": ["noShelfFit"],
            "ownershipResolution": {
                "identitySource": "resolved_parameter_pack.enterpriseIdentity",
                "ownBrandNames": ["天空树"],
                "ownShopNames": ["天空树旗舰店", "沐妍假发旗舰店"],
                "ownShopIds": ["369140217"],
                "ownMarketEvidenceIds": [],
                "ownEnterpriseEvidenceIds": [],
                "competitorEvidenceIds": evidence_refs,
                "excludedOwnEvidenceIds": [],
                "ownershipWarnings": [],
            },
            "shelfFitSignals": [
                {
                    "signalId": "sf_1",
                    "opportunityDirectionRef": "高颅顶遮白发补发片",
                    "businessMeaning": "竞品已经用高颅顶、遮白发和轻薄无痕承接该方向，自有货架需要找到差异化证明。",
                    "competitorShelfFit": "strong",
                    "ownShelfFit": "unknown",
                    "priceBandFit": "medium",
                    "skuFit": "unknown",
                    "mainImageProof": "medium",
                    "reviewProof": "weak",
                    "linkStructureFit": "unknown",
                    "supportingEvidenceIds": evidence_refs,
                    "counterEvidenceIds": [],
                    "enterpriseGap": ["缺少自有 SKU 数据"],
                    "shelfGaps": ["缺少自有商品链接和评价证明"],
                    "recommendedFixes": ["补齐高颅顶遮白发 SKU 与近景证明"],
                    "appliedRules": ["competitor shelf fit requires differentiation"],
                    "sourceEvidenceTypes": ["shelfEvidence"],
                    "classificationRisk": [],
                    "competitiveDifferentiation": {
                        "competitorAlreadyCovers": True,
                        "competitorProofLevel": "strong",
                        "competitorWeaknesses": ["主图证明强但评价证明不足"],
                        "parityRisk": "medium",
                        "differentiationAngles": ["更轻薄网底和真实近景证明"],
                        "ownDifferentiationReadiness": "medium",
                        "requiredShelfChanges": ["补齐近景主图和评价证明"],
                        "supportingCompetitorEvidenceIds": evidence_refs,
                    },
                    "ownMarketPerformance": {
                        "hasOwnMarketProof": False,
                        "supportingOwnMarketEvidenceIds": [],
                        "businessMeaning": "",
                    },
                    "competitorComparison": {
                        "trueCompetitorEvidenceIds": evidence_refs,
                        "competitorBrands": ["君知否"],
                        "competitorAlreadyCovers": True,
                        "differentiationRequired": True,
                    },
                }
            ],
            "qualityEval": {"overallPass": True, "score": 90, "issues": []},
        },
    )
    return artifact_root


def test_skill_documents_analysis_card_contract() -> None:
    text = SKILL_PATH.read_text(encoding="utf-8")

    for required in (
        "Input Discovery",
        "Preflight",
        "Output Contract",
        "Business Display Contract",
        "Evidence Snippet Contract",
        "I18n Contract",
        "LLM 修饰边界",
        "Effect Evaluation",
        "build_analysis_signal_cards.py",
        "{artifactRoot}/visualization/analysis_signal_cards.html",
        "不得生成机会评分、排序、最终商业决策",
    ):
        assert required in text


def test_template_contains_traceable_card_fields() -> None:
    template = json.loads(TEMPLATE_PATH.read_text(encoding="utf-8"))
    card = template["cards"][0]

    for required in ("inputRefs", "preflight", "analysisType", "styleProfile", "cards", "evidenceTrace", "qualityEval"):
        assert required in template

    for required in (
        "cardId",
        "analysisType",
        "sourceSignalId",
        "headline",
        "subheadline",
        "supportingEvidenceIds",
        "evidenceBadges",
        "evidenceQuotes",
        "displayCopy",
        "voiceOfCustomer",
        "mediaAssets",
        "guardrailWarnings",
        "sourceArtifactRefs",
    ):
        assert required in card


def test_i18n_template_contains_business_labels() -> None:
    labels = json.loads(I18N_PATH.read_text(encoding="utf-8"))

    for required in (
        "pageTitle",
        "coreFinding",
        "who",
        "typicalScene",
        "realPain",
        "desiredOutcome",
        "purchaseObjections",
        "voiceOfCustomer",
        "missingEvidence",
        "auditTrail",
        "trendPageTitle",
        "coreTrend",
        "businessMeaning",
        "trendDirection",
        "lifecycle",
        "trendEvidence",
        "counterOrSaturation",
        "trendDirection.growing",
        "lifecycle.growing",
        "trendEvidenceSource.monthly_speed_goods",
        "visualPageTitle",
        "visualPromise",
        "whyNotDemand",
        "visualEvidence",
        "visualEvidenceImages",
        "coverImage",
        "mainImage",
        "videoFirstFrame",
        "supportingImage",
        "imageUnavailable",
        "shelfPageTitle",
        "shelfFitJudgment",
        "ownMarketPerformance",
        "trueCompetitorComparison",
        "competitorAlreadyDoes",
        "differentiationOpportunity",
        "parityRisk",
    ):
        assert labels[required]


def test_builder_generates_demand_cards_and_html(tmp_path: Path) -> None:
    builder = load_builder()
    artifact_root = make_artifact_root(tmp_path)

    output = builder.build_analysis_signal_cards(artifact_root=artifact_root, stage="auto", style="xiaohongshu", strict=True, locale="zh-CN")

    assert output["analysisType"] == "demand"
    assert output["preflight"]["status"] == "passed"
    assert output["qualityEval"]["overallPass"] is True
    assert len(output["cards"]) == 1
    card = output["cards"][0]
    assert card["sourceSignalId"] == "ds_1"
    assert card["supportingEvidenceIds"] == ["ev_1"]
    assert card["evidenceBadges"][0]["evidenceId"] == "ev_1"
    assert card["evidenceQuotes"][0]["quote"] == "这个刘海片有链接吗，想买自然一点的。"
    assert card["voiceOfCustomer"][0]["quote"] == "这个刘海片有链接吗，想买自然一点的。"
    assert "核心发现" not in card["displayCopy"]["headline"]
    assert card["displayCopy"]["summary"]
    assert "在在" not in card["displayCopy"]["summary"]
    assert card["displayCopy"]["insightExplanation"]
    assert card["qualityStatus"] == "verified"

    json_path = artifact_root / "visualization/analysis_signal_cards.json"
    html_path = artifact_root / "visualization/analysis_signal_cards.html"
    report_path = artifact_root / "visualization/analysis_signal_cards_report.md"
    assert json_path.exists()
    assert html_path.exists()
    assert report_path.exists()
    html = html_path.read_text(encoding="utf-8")
    assert "需求洞察卡片" in html
    assert "核心发现" in html
    assert "用户原声" in html
    assert "待补证据" in html
    assert "ev_1" in html
    assert "supportingEvidenceIds" not in html
    assert "sourceSignalId" not in html
    assert "signalStrength" not in html
    assert "opportunityScore" not in html
    assert "ranking" not in html


def test_html_layout_uses_two_columns_without_fixed_card_cropping(tmp_path: Path) -> None:
    builder = load_builder()
    artifact_root = make_artifact_root(tmp_path)

    builder.build_analysis_signal_cards(artifact_root=artifact_root, stage="demand", style="xiaohongshu", strict=True)
    html = (artifact_root / "visualization/analysis_signal_cards.html").read_text(encoding="utf-8")

    assert ".cards { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr));" in html
    assert "@media (max-width: 820px)" in html
    assert ".cards { grid-template-columns: minmax(0, 1fr);" in html
    assert "aspect-ratio: 4 / 5" not in html
    assert "overflow: hidden;" not in html


def test_strict_mode_fails_when_demand_output_missing(tmp_path: Path) -> None:
    artifact_root = tmp_path / "task"
    write_json(artifact_root / "evidence/evidence_pack.json", {"evidenceBlocks": []})

    result = subprocess.run(
        [str(PYTHON), "-B", str(SCRIPT_PATH), "--artifact-root", str(artifact_root), "--strict"],
        cwd=ROOT,
        text=True,
        capture_output=True,
        check=False,
    )

    assert result.returncode != 0
    assert "run demand-analysis" in result.stdout + result.stderr


def test_missing_evidence_ref_is_flagged_without_fabricating_quote(tmp_path: Path) -> None:
    builder = load_builder()
    artifact_root = make_artifact_root(tmp_path, evidence_refs=["missing_ev"])

    output = builder.build_analysis_signal_cards(artifact_root=artifact_root, stage="demand", style="audit", strict=False)

    card = output["cards"][0]
    assert output["preflight"]["status"] == "warning"
    assert card["qualityStatus"] == "needs_review"
    assert "evidenceTraceFailed" in card["guardrailWarnings"]
    assert card["evidenceQuotes"] == []
    assert card["voiceOfCustomer"] == []
    assert output["evidenceTrace"]["missingEvidenceIds"] == ["missing_ev"]


def test_weak_or_hypothesis_signal_renders_as_unverified(tmp_path: Path) -> None:
    builder = load_builder()
    artifact_root = make_artifact_root(tmp_path, signal_strength="hypothesis", quality_pass=False)

    output = builder.build_analysis_signal_cards(artifact_root=artifact_root, stage="demand", style="xiaohongshu", strict=False)

    card = output["cards"][0]
    assert card["signalStrength"] == "hypothesis"
    assert card["qualityStatus"] == "unverified"
    assert "待验证" in card["headline"]
    assert "qualityEvalFailed" in card["guardrailWarnings"]


def test_cli_accepts_locale_and_falls_back_to_zh_cn(tmp_path: Path) -> None:
    artifact_root = make_artifact_root(tmp_path)

    result = subprocess.run(
        [
            str(PYTHON),
            "-B",
            str(SCRIPT_PATH),
            "--artifact-root",
            str(artifact_root),
            "--stage",
            "demand",
            "--locale",
            "missing-locale",
        ],
        cwd=ROOT,
        text=True,
        capture_output=True,
        check=False,
    )

    assert result.returncode == 0, result.stdout + result.stderr
    data = json.loads((artifact_root / "visualization/analysis_signal_cards.json").read_text(encoding="utf-8"))
    assert data["styleProfile"]["locale"] == "zh-CN"


def test_builder_generates_trend_cards_and_html(tmp_path: Path) -> None:
    builder = load_builder()
    artifact_root = make_trend_artifact_root(tmp_path)

    output = builder.build_analysis_signal_cards(
        artifact_root=artifact_root,
        stage="trend",
        style="xiaohongshu",
        strict=True,
        locale="zh-CN",
    )

    assert output["analysisType"] == "trend"
    assert output["preflight"]["status"] == "passed"
    assert output["qualityEval"]["overallPass"] is True
    card = output["cards"][0]
    assert card["trendDisplay"]["trendName"] == "高颅顶遮白发补发片加速"
    assert card["trendDisplay"]["trendDirection"] == "growing"
    assert card["trendEvidence"][0]["snippet"]
    assert card["trendEvidence"][0]["evidenceId"] == "ev_trend"

    html = (artifact_root / "visualization/analysis_signal_cards.html").read_text(encoding="utf-8")
    for text in ("趋势洞察卡片", "核心趋势", "业务含义", "变化方向", "生命周期", "趋势证据片段", "待补证据"):
        assert text in html
    for text in ("持续增长", "增长期", "月度增长商品"):
        assert text in html
    for forbidden in ("supportingEvidenceIds", "sourceSignalId", "trendStrength"):
        assert forbidden not in html
    assert "<p>growing</p>" not in html
    assert "变化方向：growing" not in html


def test_trend_display_copy_keeps_summary_business_readable(tmp_path: Path) -> None:
    builder = load_builder()
    artifact_root = make_trend_artifact_root(tmp_path)
    data = json.loads((artifact_root / "reasoning/trend_signals.json").read_text(encoding="utf-8"))
    signal = data["trendSignals"][0]
    signal["businessMeaning"] = "补发片的竞争点正在从外观自然度延伸到佩戴便利性，魔术贴、极窄长条等固定方式值得继续观察。"

    display_copy = builder.display_copy_for_trend(signal, quality_ok=True)

    assert len(display_copy["summary"]) <= 60
    assert "growing；growing" not in display_copy["summary"]


def test_trend_evidence_snippet_deduplicates_source_and_localizes_velocity() -> None:
    builder = load_builder()
    snippet = builder.trend_evidence_snippet(
        {
            "rawExcerpt": "高颅顶遮白发补发片",
            "facts": {
                "goodsName": "高颅顶遮白发补发片",
                "sellingPoint": "轻薄透气",
                "salesRevenueMoM": "91.7867",
            },
        }
    )

    assert snippet.count("高颅顶遮白发补发片") == 1
    assert "销售额月环比: 91.7867" in snippet
    assert "salesRevenueMoM" not in snippet


def test_trend_card_missing_evidence_does_not_fabricate_snippet(tmp_path: Path) -> None:
    builder = load_builder()
    artifact_root = make_trend_artifact_root(tmp_path, refs=["missing_ev"])

    output = builder.build_analysis_signal_cards(
        artifact_root=artifact_root,
        stage="trend",
        style="xiaohongshu",
        strict=False,
    )

    card = output["cards"][0]
    assert output["preflight"]["status"] == "warning"
    assert "evidenceTraceFailed" in card["guardrailWarnings"]
    assert card["trendEvidence"] == []


def test_trend_card_strict_mode_blocks_invalid_validator_result(tmp_path: Path) -> None:
    artifact_root = make_trend_artifact_root(tmp_path, refs=["missing_ev"])

    result = subprocess.run(
        [
            str(PYTHON),
            "-B",
            str(SCRIPT_PATH),
            "--artifact-root",
            str(artifact_root),
            "--stage",
            "trend",
            "--strict",
        ],
        cwd=ROOT,
        text=True,
        capture_output=True,
        check=False,
    )

    assert result.returncode != 0
    assert "not found" in result.stdout + result.stderr


def test_builder_generates_visual_cards_and_html(tmp_path: Path) -> None:
    builder = load_builder()
    artifact_root = make_visual_artifact_root(tmp_path)

    output = builder.build_analysis_signal_cards(
        artifact_root=artifact_root,
        stage="visual",
        style="xiaohongshu",
        strict=True,
        locale="zh-CN",
    )

    assert output["analysisType"] == "visual"
    assert output["preflight"]["status"] == "passed"
    assert output["qualityEval"]["overallPass"] is True
    card = output["cards"][0]
    assert card["visualDisplay"]["promise"] == "高颅顶和遮发缝能被即时看见"
    assert card["visualEvidence"][0]["evidenceId"] == "ev_visual"
    assert card["mediaAssets"][0]["url"] == "https://example.com/cover.jpg"
    assert card["mediaAssets"][0]["assetType"] == "cover"
    assert card["mediaAssets"][0]["sourceEvidenceId"] == "ev_visual"

    html = (artifact_root / "visualization/analysis_signal_cards.html").read_text(encoding="utf-8")
    for text in ("视觉洞察卡片", "视觉承诺", "看见了什么", "证明方式", "为什么还不是需求", "视觉证据图", "视觉证据片段", "证明缺口"):
        assert text in html
    assert '<img src="https://example.com/cover.jpg"' in html
    assert 'loading="lazy"' in html
    assert "视频封面" in html
    assert "图片暂不可访问，证据 URL 已保留" in html
    for forbidden in ("supportingEvidenceIds", "sourceSignalId", "visualConsistency"):
        assert forbidden not in html


def test_visual_card_does_not_fabricate_media_when_evidence_ref_missing(tmp_path: Path) -> None:
    builder = load_builder()
    artifact_root = make_visual_artifact_root(tmp_path, refs=["missing_ev"])

    output = builder.build_analysis_signal_cards(
        artifact_root=artifact_root,
        stage="visual",
        style="xiaohongshu",
        strict=False,
        locale="zh-CN",
    )

    card = output["cards"][0]
    assert "evidenceTraceFailed" in card["guardrailWarnings"]
    assert card["mediaAssets"] == []


def test_builder_generates_shelf_cards_with_competitive_differentiation(tmp_path: Path) -> None:
    builder = load_builder()
    artifact_root = make_shelf_artifact_root(tmp_path)

    output = builder.build_analysis_signal_cards(
        artifact_root=artifact_root,
        stage="shelf",
        style="xiaohongshu",
        strict=True,
        locale="zh-CN",
    )

    assert output["analysisType"] == "shelf"
    assert output["preflight"]["status"] == "passed"
    assert output["qualityEval"]["overallPass"] is True
    card = output["cards"][0]
    assert card["shelfDisplay"]["competitiveDifferentiation"]["differentiationAngles"]
    assert card["shelfEvidence"][0]["evidenceId"] == "ev_shelf"

    html = (artifact_root / "visualization/analysis_signal_cards.html").read_text(encoding="utf-8")
    for text in ("货架适配卡片", "货架承接判断", "自有市场表现", "真实竞品对比", "差异化机会", "同质化风险", "货架证据片段", "修复建议"):
        assert text in html
    for forbidden in ("supportingEvidenceIds", "sourceSignalId", "shelfFit", "competitionGap"):
        assert forbidden not in html


def test_shelf_card_renders_own_market_performance_without_own_brand_as_competitor(tmp_path: Path) -> None:
    builder = load_builder()
    artifact_root = make_shelf_artifact_root(tmp_path)
    shelf_path = artifact_root / "reasoning/shelf_fit_report.json"
    shelf = json.loads(shelf_path.read_text(encoding="utf-8"))
    signal = shelf["shelfFitSignals"][0]
    evidence_path = artifact_root / "evidence/evidence_pack.json"
    evidence = json.loads(evidence_path.read_text(encoding="utf-8"))
    evidence["evidenceBlocks"][0]["facts"]["brandName"] = "天空树"
    evidence["evidenceBlocks"][0]["facts"]["shopName"] = "天空树旗舰店"
    evidence["evidenceBlocks"][0]["facts"]["shopId"] = "369140217"
    write_json(evidence_path, evidence)
    signal["businessMeaning"] = "自有品牌天空树已在市场榜单验证裸感无边方向，真实竞品对比需要看君知否。"
    signal["competitorShelfFit"] = "unknown"
    signal["ownMarketPerformance"] = {
        "hasOwnMarketProof": True,
        "supportingOwnMarketEvidenceIds": ["ev_shelf"],
        "businessMeaning": "自有品牌已在市场榜单验证裸感无边方向。",
    }
    signal["competitorComparison"] = {
        "trueCompetitorEvidenceIds": [],
        "competitorBrands": ["君知否"],
        "competitorAlreadyCovers": True,
        "differentiationRequired": True,
    }
    signal["competitiveDifferentiation"]["competitorAlreadyCovers"] = False
    signal["competitiveDifferentiation"]["competitorProofLevel"] = "unknown"
    signal["competitiveDifferentiation"]["supportingCompetitorEvidenceIds"] = []
    shelf["ownershipResolution"]["ownMarketEvidenceIds"] = ["ev_shelf"]
    shelf["ownershipResolution"]["competitorEvidenceIds"] = []
    shelf["ownershipResolution"]["excludedOwnEvidenceIds"] = ["ev_shelf"]
    write_json(shelf_path, shelf)

    output = builder.build_analysis_signal_cards(
        artifact_root=artifact_root,
        stage="shelf",
        style="xiaohongshu",
        strict=True,
        locale="zh-CN",
    )

    card = output["cards"][0]
    html = (artifact_root / "visualization/analysis_signal_cards.html").read_text(encoding="utf-8")
    assert card["shelfDisplay"]["ownMarketPerformance"]["hasOwnMarketProof"] is True
    assert card["shelfDisplay"]["competitorComparison"]["competitorBrands"] == ["君知否"]
    assert card["signalStrength"] == "unknown"
    assert card["qualityStatus"] == "unverified"
    assert output["qualityEval"]["overallPass"] is True
    assert "自有市场表现" in html
    assert "真实竞品对比" in html
    assert "竞品天空树" not in html
