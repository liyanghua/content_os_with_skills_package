from __future__ import annotations

import json
import shutil
import subprocess
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
PYTHON = sys.executable
UPSTREAM = ROOT / "projects/wig_bangs_validation/opportunity_tasks/g1_insight_validation"
BUSINESS_BUILDER = ROOT / "skills/core/opportunity-reasoning-report/scripts/build_business_brief.py"
BUSINESS_VALIDATOR = ROOT / "skills/core/opportunity-reasoning-report/scripts/validate_business_brief.py"
OPTIMIZER = ROOT / "skills/core/opportunity-vector-optimizer/scripts/build_opportunity_vector_optimizer.py"
MULTI_OPPORTUNITY_PIPELINE = (
    ROOT / "skills/core/insight-report/scripts/build_insight_report.py",
    ROOT / "skills/core/opportunity-score-gate/scripts/build_score_gate_result.py",
    ROOT / "skills/reasoning/opportunity-execution-blueprint/scripts/build_execution_blueprint.py",
    ROOT / "skills/core/opportunity-action-plan/scripts/build_opportunity_action_plan.py",
    ROOT / "skills/execution/title-optimizer/scripts/build_title_optimizer_brief.py",
    ROOT / "skills/execution/main-image-spec/scripts/build_main_image_spec_brief.py",
    ROOT / "skills/execution/detail-page-builder/scripts/build_detail_page_builder_brief.py",
    ROOT / "skills/execution/video-storyboard/scripts/build_video_storyboard_brief.py",
    ROOT / "skills/execution/content-script/scripts/build_content_script_brief.py",
    ROOT / "skills/execution/link-fission-planner/scripts/build_link_fission_planner_brief.py",
    ROOT / "skills/execution/new-product-validation/scripts/build_new_product_validation_brief.py",
    ROOT / "skills/core/opportunity-expression/scripts/build_opportunity_expression.py",
    ROOT / "skills/core/opportunity-reasoning-report/scripts/build_opportunity_reasoning_report.py",
    ROOT / "skills/core/opportunity-reasoning-canvas/scripts/build_reasoning_canvas.py",
    OPTIMIZER,
    BUSINESS_BUILDER,
)

FORBIDDEN_VISIBLE_TOKENS = (
    "handoffId",
    "gapId",
    "sourceRef",
    "scenarioRef",
    "signalIds",
    "scoreBand=",
    "qualityStatus=",
    "materialGapRefs",
    "fiveDimensionTrace",
    "hook_",
    "shot_",
    "detail_block_",
    "ds_",
    "vp_",
    "ts_",
    "sf_",
    "dim_",
)


def run_business_builder(tmp_path: Path) -> Path:
    artifact_root = tmp_path / "g1"
    shutil.copytree(UPSTREAM, artifact_root)
    optimizer = subprocess.run(
        [PYTHON, str(OPTIMIZER), "--artifact-root", str(artifact_root)],
        cwd=ROOT,
        text=True,
        capture_output=True,
        check=False,
    )
    assert optimizer.returncode == 0, optimizer.stdout + optimizer.stderr
    result = subprocess.run(
        [PYTHON, str(BUSINESS_BUILDER), "--artifact-root", str(artifact_root)],
        cwd=ROOT,
        text=True,
        capture_output=True,
        check=False,
    )
    assert result.returncode == 0, result.stdout + result.stderr
    return artifact_root


def run_multi_opportunity_pipeline(tmp_path: Path) -> Path:
    artifact_root = tmp_path / "g1_multi"
    shutil.copytree(UPSTREAM, artifact_root)
    for builder in MULTI_OPPORTUNITY_PIPELINE:
        result = subprocess.run(
            [PYTHON, str(builder), "--artifact-root", str(artifact_root)],
            cwd=ROOT,
            text=True,
            capture_output=True,
            check=False,
        )
        assert result.returncode == 0, f"{builder.name}\nSTDOUT:\n{result.stdout}\nSTDERR:\n{result.stderr}"
    return artifact_root


def test_business_brief_builds_json_md_html_and_business_sections(tmp_path: Path) -> None:
    artifact_root = run_business_builder(tmp_path)
    json_path = artifact_root / "opportunity/business_brief.json"
    md_path = artifact_root / "opportunity/business_brief.md"
    html_path = artifact_root / "opportunity/business_brief.html"

    assert json_path.exists()
    assert md_path.exists()
    assert html_path.exists()

    doc = json.loads(json_path.read_text(encoding="utf-8"))
    md = md_path.read_text(encoding="utf-8")
    html = html_path.read_text(encoding="utf-8")
    visible = md + "\n" + html

    assert doc["schemaVersion"] == "1.0.0"
    assert doc["sourceRefs"]["scoreGateRef"].endswith("opportunity/score_gate_result.json")
    assert doc["sourceRefs"]["reasoningCardReportRef"].endswith("opportunity/reasoning_card_report.json")
    assert doc["sourceRefs"]["actionPlanRef"].endswith("opportunity/opportunity_action_plan.json")
    assert doc["sourceRefs"]["blueprintRef"].endswith("blueprints/execution_blueprint.json")
    assert doc["sourceRefs"]["canvasViewRef"].endswith("opportunity/reasoning_canvas_view.json")
    assert doc["sourceRefs"]["resolvedParameterPackRef"].endswith("strategy/resolved_parameter_pack.json")
    assert doc["sourceRefs"]["opportunityOptimizationResultRef"].endswith("insight/opportunity_optimization_result.json")
    assert doc["sourceRefs"]["laneOpportunityCandidatesRef"].endswith("insight/lane_opportunity_candidates.json")

    for section in ("一句话结论", "市场趋势", "机会卡详情", "可立即行动", "待补充材料"):
        assert section in html
        assert section in md
    assert "## 机会等级评级依据" not in md
    assert "<h2>机会等级评级依据</h2>" not in html

    conclusion = doc["oneLineConclusions"][0]
    assert "·" in conclusion["text"]
    assert "是中等级机会" in conclusion["text"]
    assert "高颅顶" in conclusion["text"]
    assert conclusion["scoreBandLabel"] == "中"
    assert "购买自然轻薄刘海补发片·女性用户" not in conclusion["text"]
    for concrete in ("抖音内容评论区", "询问购买链接", "价格/色号"):
        assert concrete in conclusion["text"]
        assert concrete in visible
    assert "担心厚重不自然" in visible
    assert conclusion["scenarioDescription"]
    assert conclusion["personaDescription"]
    assert conclusion["personaSegment"]
    assert conclusion["painStatement"]
    assert "担心厚重不自然" not in conclusion["personaSegment"]
    assert "担心厚重不自然" in conclusion["painStatement"]
    assert conclusion["opportunityStrength"] == "中等级机会（71分）"
    assert conclusion["laneSummary"]
    lane_text = json.dumps(conclusion["laneSummary"], ensure_ascii=False)
    for lane_label in ("人群", "场景", "发性/问题", "工艺", "风格"):
        assert lane_label in lane_text
        assert lane_label in visible
    for unproven_scene in ("通勤快速出门", "职场", "旅行拍照", "婚礼约会"):
        assert unproven_scene not in lane_text
    assert conclusion["opportunityDescription"]
    assert conclusion["opportunityFramework"]
    assert "。；" not in conclusion["opportunityDescription"]
    assert conclusion["opportunityDescription"] not in visible
    assert "#### 机会描述" not in md
    for top_label in ("品类", "适用场景", "人群", "痛点陈述", "机会强度", "机会框架"):
        assert top_label in visible
    framework_text = json.dumps(conclusion["opportunityFramework"], ensure_ascii=False)
    for framework_label in ("痛点陈述", "需求证据", "趋势信号", "竞争空白", "我方承接现状", "优化后承接", "先验证什么"):
        assert framework_label in framework_text
        assert framework_label in visible
    for concrete in ("35-90元价格带", "薄到透明", "轻薄方向竞品覆盖薄弱", "免发网+超薄", "真人近景证明"):
        assert concrete in framework_text
        assert concrete in visible
    summary_dims = {item["dimension"] for item in conclusion["ratingBasisSummary"]}
    for rating_label in ("需求强度", "趋势确定性", "视觉吸引", "货架承接", "我方适配"):
        assert rating_label in summary_dims
        assert rating_label in visible
    assert "71分" in visible
    assert "中等级机会" in visible
    assert 'class="business-card conclusion-card"' in html
    optimization_text = json.dumps(
        [item.get("optimizationDirection") for item in doc["oneLineConclusions"]],
        ensure_ascii=False,
    )
    assert "需求侧存在自有货架转化弱项：自有商品存在货架转化弱项" not in optimization_text
    assert "Own product goods_id" not in optimization_text
    assert "refund_rate" not in optimization_text
    for concrete in ("免发网假发女片头顶补发蓬松遮白发", "销售额 ¥167", "销售额 ¥151.45", "销售额 ¥184.2万", "销售额 ¥93.0万"):
        assert concrete in optimization_text
    for concrete in ("退款", "评价", "购买决策原因", "低销售自有款", "自有高销款", "竞品参照"):
        assert concrete in optimization_text

    market = doc["marketTrendBrief"][0]
    assert market["trend"].startswith("趋势：")
    assert market["scenarioDemand"].startswith("场景：")
    assert market["visualAttraction"].startswith("视觉吸引点：")

    opportunity_details = doc["opportunityDetails"]
    assert opportunity_details
    opportunity_text = json.dumps(opportunity_details, ensure_ascii=False)
    for label in ("一句话决策", "5 维业务进度", "补证待办"):
        assert label in opportunity_text
    for concrete in ("真人试戴前后对比", "发缝/网底近景", "厚薄/透气孔", "发色匹配", "真实评价/买家秀", "购买顾虑"):
        assert concrete in opportunity_text
    assert 'class="business-card opportunity-card"' in html
    assert 'class="detail-row-card"' in html
    assert 'class="detail-row-title"' in html
    assert 'class="detail-row-body"' in html

    action_cards = doc["actionCards"]
    assert action_cards
    action_text = json.dumps(action_cards, ensure_ascii=False)
    for title in ("标题与首屏表达优化", "补视觉证明素材", "货架详情页证明顺序"):
        assert title in action_text
    for label in ("针对对象", "行动依据", "现在怎么做", "先补什么", "做完看什么"):
        assert label in action_text
    assert 'class="business-card action-card"' in html
    assert 'class="detail-row-title">动作定义</h4>' in html
    assert 'class="detail-row-title">行动依据</h4>' in html
    assert 'class="detail-row-title">现在怎么做</h4>' in html
    assert 'class="product-card-grid"' in html
    assert 'class="product-card"' in html
    assert '<img class="product-image"' in html
    own_products = [
        product
        for card in action_cards
        for product in card.get("targetProducts", [])
        if product.get("roleLabel") == "自有商品"
    ]
    assert own_products
    for product in own_products:
        assert product.get("goodsId")
        assert product.get("imageUrl", "").startswith("https://")
    for label in ("解决痛点", "竞争空白", "我方承接现状", "优化后承接"):
        assert label in action_text
        assert label in visible
    for label in ("需补数据", "需要分析", "执行边界"):
        assert label in action_text
        assert label in visible
    for card in action_cards:
        assert card.get("targetProducts")
        assert card.get("dataRequirements")
        assert card.get("analysisNeeded")
        assert card.get("executionBoundary")
        product = card["targetProducts"][0]
        assert product["title"]
        assert product["salesText"]
        assert product["roleLabel"]
        assert "imageUrl" in product
        assert "summary" not in card or card["summary"] == ""
    for card in action_cards:
        assert "traceGraph" not in card
        assert "traceSteps" not in card
        assert "businessSteps" not in card
    target_signatures = {
        card["title"]: tuple(product.get("goodsId") or product.get("title") for product in card.get("targetProducts", []))
        for card in action_cards
    }
    assert len(set(target_signatures.values())) > 1
    assert any(card.get("benchmarkProducts") for card in action_cards)

    action_by_title = {card["title"]: card for card in action_cards}
    detail_card = action_by_title["动作卡：货架详情页证明顺序"]
    content_card = action_by_title["动作卡：内容种草脚本"]
    visual_card = action_by_title["动作卡：补视觉证明素材"]
    link_card = action_by_title["动作卡：链接分流测试"]
    assert detail_card["status"] == "可先启动（需同步补证）"
    assert content_card["status"] == "可先启动（需同步补证）"
    assert visual_card["status"] == "需先补证据"
    detail_text = json.dumps(detail_card, ensure_ascii=False)
    for concrete in ("9张图", "自有详情页", "竞品详情页", "证明顺序"):
        assert concrete in detail_text
    content_text = json.dumps(content_card, ensure_ascii=False)
    for concrete in ("脚本框架", "开场钩子", "证明镜头", "购买入口"):
        assert concrete in content_text
    for own_only_card in (visual_card, detail_card):
        assert own_only_card.get("benchmarkProducts")
        assert all(product.get("roleLabel") != "竞品参照" for product in own_only_card.get("targetProducts", []))
        assert any(product.get("roleLabel") == "竞品参照" for product in own_only_card.get("benchmarkProducts", []))
    assert "链接测试组" in json.dumps(link_card, ensure_ascii=False)
    for card in (detail_card, content_card):
        text = json.dumps(card, ensure_ascii=False)
        assert "暂时做不了" not in text
        assert "可先做" in text
        assert "视觉证明素材补齐后" in text
    assert "暂时做不了" not in visible
    visual_text = json.dumps(visual_card, ensure_ascii=False)
    for concrete in ("真人试戴前后对比", "发缝/网底近景", "真实评价/买家秀"):
        assert concrete in visual_text
    link_text = json.dumps(link_card, ensure_ascii=False)
    assert "链接裂变方案" in link_text
    assert "本机会推荐拆分维度" in link_text
    assert link_card.get("linkVariantPlan")
    assert "裂变依据" in link_text
    assert "做法" in link_text
    assert "变量值" not in link_text
    assert "链接列表变量表" not in link_text
    for label in ("词", "价", "图", "人", "场", "性"):
        assert f"{label}：" in link_text
    for concrete in ("高颅顶", "遮白发", "裸感无边", "轻薄自然", "¥199", "标题至少 2 个关键词不同", "主图/详情错开", "SKU 命名不同", "真实货号分开", "上架错峰"):
        assert concrete in link_text
    new_product_card = action_by_title["动作卡：新品/改品验证"]
    new_product_text = json.dumps(new_product_card, ensure_ascii=False)
    for concrete in ("需补数据", "样品/SKU", "验证计划"):
        assert concrete in new_product_text
    rationale_signatures = {
        card["title"]: tuple(
            (row.get("label"), row.get("value"))
            for section in card.get("sections", [])
            if section.get("title") == "行动依据"
            for row in section.get("rows", [])
        )
        for card in action_cards
    }
    assert len(set(rationale_signatures.values())) == len(rationale_signatures)
    expected_rationale_labels = {
        "动作卡：标题与首屏表达优化": "标题表达依据",
        "动作卡：补视觉证明素材": "视觉证明依据",
        "动作卡：货架详情页证明顺序": "详情页顺序依据",
        "动作卡：内容种草脚本": "脚本结构依据",
        "动作卡：链接分流测试": "裂变测试依据",
        "动作卡：新品/改品验证": "验证假设依据",
    }
    for title, required_label in expected_rationale_labels.items():
        signature = rationale_signatures[title]
        labels = {label for label, _value in signature}
        assert signature[0][0] == required_label
        assert required_label in labels
    assert "**图**" not in visible

    for repeated in ("机会五要素", "核心判断", "代表事实"):
        assert repeated not in visible
        assert repeated not in opportunity_text
        assert repeated not in action_text
    assert "<h3>货架侧</h3>" not in html
    assert "<h3>内容侧</h3>" not in html

    blocked = doc["blockedTodos"]
    assert blocked
    blocked_text = json.dumps(blocked, ensure_ascii=False)
    assert "等待：缺视觉证据 ×2" in blocked_text
    assert "视觉证据不足" not in blocked_text
    assert "visual_proof_missing" not in blocked_text

    material_todos = doc["materialTodos"]
    assert material_todos
    material_text = json.dumps(material_todos, ensure_ascii=False)
    assert "缺视觉证据" not in material_text or "真人试戴前后对比" in material_text
    for concrete in ("真人试戴前后对比", "发缝/网底近景", "真实评价/买家秀"):
        assert concrete in material_text

    rating = doc["ratingBasis"][0]
    assert rating["overallLabel"] == "中"
    assert isinstance(rating["score"], int)
    dims = {item["dimension"]: item for item in rating["dimensions"]}
    for dim in ("需求强度", "趋势确定性", "视觉吸引", "货架承接", "我方适配"):
        assert dim in dims
        assert dims[dim]["status"] in {"强", "中", "弱"}
        assert isinstance(dims[dim]["evidenceCount"], int)
    assert "缺视觉证据" in " ".join(dims["视觉吸引"].get("gaps", []))
    for summary, dim in zip(conclusion["ratingBasisSummary"], rating["dimensions"]):
        assert summary["dimension"] == dim["dimension"]
        assert summary["status"] == dim["status"]
        assert summary["evidenceCount"] == dim["evidenceCount"]
        assert summary["gaps"] == dim.get("gaps", [])

    for token in FORBIDDEN_VISIBLE_TOKENS:
        assert token not in visible
    for token in ("动作溯源导图", "这张动作卡怎么来的", "traceGraph", "traceSteps", "businessSteps"):
        assert token not in visible


def test_multi_opportunity_business_brief_groups_validated_and_candidates(tmp_path: Path) -> None:
    artifact_root = run_multi_opportunity_pipeline(tmp_path)
    doc = json.loads((artifact_root / "opportunity/business_brief.json").read_text(encoding="utf-8"))
    md = (artifact_root / "opportunity/business_brief.md").read_text(encoding="utf-8")
    html = (artifact_root / "opportunity/business_brief.html").read_text(encoding="utf-8")
    visible = md + "\n" + html

    assert len(json.loads((artifact_root / "insight/candidate_opportunity_cards.json").read_text(encoding="utf-8"))["candidateOpportunityCards"]) == 3
    assert len(json.loads((artifact_root / "opportunity/score_gate_result.json").read_text(encoding="utf-8"))["rankedOpportunityCards"]) == 3
    assert len(json.loads((artifact_root / "opportunity/reasoning_card_report.json").read_text(encoding="utf-8"))["opportunityChains"]) == 3
    assert len(doc["oneLineConclusions"]) == 3

    groups = doc.get("opportunityGroups")
    assert isinstance(groups, dict)
    validated = groups.get("validatedOpportunities")
    candidates = groups.get("candidateOpportunities")
    duplicates = groups.get("duplicateVariants")
    assert isinstance(validated, list)
    assert isinstance(candidates, list)
    assert isinstance(duplicates, list)
    assert [item["opportunityId"] for item in validated] == ["opportunity_001"]
    assert candidates == []
    assert {item["opportunityId"] for item in duplicates} == {"opportunity_002", "opportunity_003"}
    assert doc.get("visibilityPolicy", {}).get("minVisibleOpportunityScore") == 70
    hidden = [item for item in doc["oneLineConclusions"] if item["score"] < 70]
    assert hidden
    for item in hidden:
        assert item["visibleInBusinessBrief"] is False
        assert item["hiddenReason"] == "score_below_threshold"
    for item in duplicates:
        assert item["visibleInBusinessBrief"] is False
        assert item["hiddenReason"] == "score_below_threshold"

    visible_heading = visible.replace(" ", "")
    assert "机会主题" in visible
    assert "正式机会1" not in visible_heading
    assert "<h3>正式机会" not in html
    assert doc["oneLineConclusions"][0].get("opportunityThemeDescription")
    assert "反向证据与优化方向" not in visible
    assert doc["oneLineConclusions"][0].get("optimizationDirection")
    assert "被合并变体" not in visible
    assert "轻薄自然购买入口候选" not in visible
    assert "真人近景证明候选" not in visible
    assert "标准赛道命中" in visible

    assert md.count("### 动作卡：标题与首屏表达优化") == 1
    assert md.count("### 动作卡：链接分流测试") == 1
    assert "Own product goods_id" not in visible
    assert "refund_rate" not in visible
    assert "信号未能绑定到候选机会卡证据链" not in visible
    assert "机会 2\n#### 品类 / 适用场景 / 人群" not in md
    assert "机会 3\n#### 品类 / 适用场景 / 人群" not in md

    for item in duplicates:
        assert item["businessReadiness"] == "duplicate_variant"
        assert item["overlapLanes"]
        assert item["missingIndependentLanes"]
        assert item["missingProofTasks"]
        assert not item.get("actionCards")
    assert validated[0]["businessReadiness"] == "validated"
    assert validated[0]["actionCards"]

    for detail in doc["opportunityDetails"]:
        for section in detail.get("sections", []):
            if section.get("title") != "一句话决策":
                continue
            labels = [row.get("label") for row in section.get("rows", [])]
            assert not ("判断" in labels and "建议动作" in labels)
            assert "结论" in labels

    for token in FORBIDDEN_VISIBLE_TOKENS:
        assert token not in visible


def test_business_brief_validator_accepts_generated_contract(tmp_path: Path) -> None:
    artifact_root = run_business_builder(tmp_path)
    result = subprocess.run(
        [PYTHON, str(BUSINESS_VALIDATOR), "--artifact-root", str(artifact_root)],
        cwd=ROOT,
        text=True,
        capture_output=True,
        check=False,
    )
    assert result.returncode == 0, result.stdout + result.stderr
