from __future__ import annotations

import importlib.util
import json
import subprocess
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
PYTHON = sys.executable
REPORT_BUILDER = ROOT / "skills/core/opportunity-reasoning-report/scripts/build_opportunity_reasoning_report.py"
REPORT_VALIDATOR = ROOT / "skills/core/opportunity-reasoning-report/scripts/validate_opportunity_reasoning_report.py"
REPORT_POLISHER = ROOT / "skills/core/opportunity-reasoning-report/scripts/polish_opportunity_reasoning_report.py"
REPORT_POLISH_VALIDATOR = ROOT / "skills/core/opportunity-reasoning-report/scripts/validate_polished_opportunity_reasoning_report.py"
BLUEPRINT_BUILDER = ROOT / "skills/reasoning/opportunity-execution-blueprint/scripts/build_execution_blueprint.py"
ACTION_PLAN_BUILDER = ROOT / "skills/core/opportunity-action-plan/scripts/build_opportunity_action_plan.py"
TITLE_BUILDER = ROOT / "skills/execution/title-optimizer/scripts/build_title_optimizer_brief.py"
EXPRESSION_BUILDER = ROOT / "skills/core/opportunity-expression/scripts/build_opportunity_expression.py"

ENGINEERING_VISIBLE_TOKENS = (
    "hook_",
    "shot_",
    "detail_block_",
    "ev_",
    "ds_",
    "vp_",
    "demand:ds",
    "trend:ts",
    "visual:vp",
    "shelf:sf",
    "gapId",
    "sourceRef",
    "handoffId",
    "scenarioRef",
    "scoreSnapshotRef",
    "ready_with_gaps",
)

PRIMARY_ACTION_TITLES = [
    "标题与首屏表达优化",
    "补视觉证明素材",
    "详情页证明顺序优化",
]


def load_contract_helpers():
    path = ROOT / "tests/test_opportunity_action_plan_contract.py"
    spec = importlib.util.spec_from_file_location("opportunity_action_plan_contract_helpers", path)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def run_script(script: Path, *args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [str(PYTHON), "-B", str(script), *args],
        cwd=ROOT,
        text=True,
        capture_output=True,
        check=False,
    )


def build_post_action_fixture(tmp_path: Path) -> Path:
    helpers = load_contract_helpers()
    artifact_root = helpers.make_post_score_artifacts(tmp_path)
    seed_business_specific_inputs(artifact_root)
    for script in (BLUEPRINT_BUILDER, ACTION_PLAN_BUILDER, TITLE_BUILDER):
        result = run_script(script, "--artifact-root", str(artifact_root))
        assert result.returncode == 0, result.stdout + result.stderr
    expr = run_script(EXPRESSION_BUILDER, "--artifact-root", str(artifact_root), "--skill-id", "title-optimizer")
    assert expr.returncode == 0, expr.stdout + expr.stderr
    return artifact_root


def seed_business_specific_inputs(artifact_root: Path) -> None:
    candidate_path = artifact_root / "insight/candidate_opportunity_cards.json"
    candidate_doc = json.loads(candidate_path.read_text(encoding="utf-8"))
    for card in candidate_doc["candidateOpportunityCards"]:
        thesis_title = "自然轻薄刘海补发片：用高颅顶 + 遮白发承接发量焦虑用户，并补齐真人近景证明素材"
        card["legacyTitle"] = card.get("title")
        card["title"] = thesis_title
        card["oneLineOpportunity"] = thesis_title
        card["businessOpportunityThesis"] = {
            "title": thesis_title,
            "validatedDemand": "用户想买到自然、轻薄、能高颅顶遮白发的刘海片。",
            "trendOrGrowthSignal": "轻薄自然和高颅顶遮白发商品出现增长。",
            "supplyGap": "竞品有承接，但真实近景和评价证明不足。",
            "ownFeasibility": "已有自有商品可用于改品验证。",
            "verifiableAction": "补齐真人近景证明素材",
            "proofGap": "缺少真人近景、前后对比和评价证明。",
        }
        card["themeProvenance"] = {
            "origin": "seed",
            "themeKey": "high_scalp_white_hair",
            "label": "高颅顶遮白发",
            "matchedTerms": ["高颅顶", "遮白发"],
            "sourceThreadIds": card.get("linkedInsightThreadIds", []),
            "sourceEvidenceRefs": card.get("sourceEvidenceRefs", []),
            "linkedSignalRefs": {"demand": ["ds_1"], "trend": ["ts_1"], "visual": ["vp_1"], "shelf": ["sf_1"]},
            "provenanceNote": "这是品类先验主题，本次因洞察线程和证据命中而生成候选机会。",
        }
        card["sourceMetricRefs"] = ["metrics/metric_matrix.json"]
        card.setdefault("metricSupport", {})
        card["metricSupport"]["ownProductPerformance"] = {
            "summary": {"ownGoodsCount": 2, "realAmount": 318.45, "conversionRate": 0.031},
            "topGoods": [
                {
                    "goodsId": f"{card['opportunityId']}_own_001",
                    "goodsName": f"{card['title']} 自有承接款",
                    "realAmount": 167.0,
                    "visitors": 11,
                    "realBuyers": 1,
                }
            ],
        }
        card["metricSupport"]["marketCompetition"] = {
            "ownMarketPerformance": {
                "topRevenueGoods": [
                    {
                        "goodsId": f"{card['opportunityId']}_market_001",
                        "goodsName": f"{card['title']} 市场高销款",
                        "brandName": "Alpha",
                        "rank": 1,
                        "salesRevenue": 1841891.0,
                        "unitPrice": 199.38,
                    }
                ]
            },
            "trueCompetitors": {
                "topRevenueGoods": [
                    {
                        "goodsId": f"{card['opportunityId']}_competitor_001",
                        "goodsName": f"{card['title']} 竞品高销款",
                        "brandName": "Beta",
                        "rank": 2,
                        "salesRevenue": 930146.0,
                        "unitPrice": 71.48,
                        "sellingPoint": "轻薄自然证明",
                    }
                ]
            },
        }
    candidate_path.write_text(json.dumps(candidate_doc, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    write_json = load_contract_helpers().write_json
    write_json(
        artifact_root / "evidence/evidence_pack.json",
        {
            "evidencePackId": "ep_test",
            "taskId": "task_1",
            "evidenceBlocks": [
                {
                    "evidenceId": "ev_d1",
                    "type": "commentEvidence",
                    "rawExcerpt": "哪里可以买到自然轻薄款？",
                    "facts": {"content": "哪里可以买到自然轻薄款？"},
                    "metrics": {"likeCount": 3},
                    "confidence": "high",
                    "limitations": ["comment evidence requires downstream demand judgement"],
                },
                {
                    "evidenceId": "ev_v1",
                    "type": "contentEvidence",
                    "rawExcerpt": "真人试戴前后对比展示自然过渡",
                    "facts": {"caption": "真人试戴前后对比展示自然过渡"},
                    "confidence": "medium",
                },
                {
                    "evidenceId": "ev_s1",
                    "type": "shelfEvidence",
                    "rawExcerpt": "自有款主打轻薄自然",
                    "facts": {
                        "goodsName": "自有款主打轻薄自然",
                        "salesRevenue": 188888.0,
                        "unitPrice": 129.0,
                        "sellingPoint": "轻薄自然证明",
                    },
                    "confidence": "high",
                },
            ],
            "quality": {"coverage": "medium", "traceability": "high"},
        },
    )


def write_social_persona_segments(artifact_root: Path) -> None:
    persona_doc = {
        "taskId": "task_1",
        "categoryId": "wig",
        "sourceRefs": ["legacy-social-report#step2"],
        "segments": [
            {
                "personaId": "persona_hair_anxiety_daily",
                "name": "发量焦虑日常用户",
                "grade": "S",
                "share": "17%",
                "genderRatio": "63%女",
                "ageRange": "21-38岁",
                "regions": ["广东23%", "浙江10%"],
                "coreNeeds": ["发量/高颅顶", "自然无痕", "教程/修剪/打理"],
                "scenes": [
                    "日常通勤全天佩戴，透气网底隐形发缝，不闷不头疼",
                    "拍照出片，自然光近景不反光不穿帮",
                    "出门遮盖60秒佩戴，夹上就走",
                ],
                "purchaseBarriers": ["怕闷热", "怕被看出", "打理麻烦"],
                "keywords": ["轻薄假发片", "高颅顶垫发片", "高颅顶发片"],
                "priceBands": ["205-600元机会带", "35-85元精准词测试带"],
                "actionHints": ["主打隐形发缝和透气底网", "真人通勤实测视频"],
                "confidence": "high",
                "sourceRefs": ["legacy-social-report#persona_hair_anxiety_daily"],
            }
        ],
    }
    path = artifact_root / "insight/social_persona_segments.json"
    path.write_text(json.dumps(persona_doc, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def visible_html_without_technical_trace(html: str) -> str:
    visible = html
    while '<details class="technical-trace">' in visible:
        before, rest = visible.split('<details class="technical-trace">', 1)
        _, after = rest.split("</details>", 1)
        visible = before + after
    return visible


def first_text_for_test(*values: object) -> str:
    for value in values:
        text = str(value or "").strip()
        if text:
            return text
    return ""


def test_reasoning_report_builds_layered_card_graph_and_business_html(tmp_path: Path) -> None:
    artifact_root = build_post_action_fixture(tmp_path)

    result = run_script(REPORT_BUILDER, "--artifact-root", str(artifact_root))
    assert result.returncode == 0, result.stdout + result.stderr
    validator = run_script(REPORT_VALIDATOR, "--artifact-root", str(artifact_root))
    assert validator.returncode == 0, validator.stdout + validator.stderr

    report_path = artifact_root / "opportunity/reasoning_card_report.json"
    report = json.loads(report_path.read_text(encoding="utf-8"))
    assert report["skillName"] == "opportunity-reasoning-report"
    assert report["qualityEval"]["overallPass"] is True
    assert {chain["opportunityId"] for chain in report["opportunityChains"]} == {
        "opportunity_001",
        "opportunity_002",
    }

    for chain in report["opportunityChains"]:
        cards = chain["cards"]
        edges = chain["edges"]
        card_ids = {card["id"] for card in cards}
        presentation = chain.get("presentationViewV2")
        assert isinstance(presentation, dict)
        assert {"scenarioCard", "opportunityCard", "actionCards"} <= set(presentation)
        scenario_card = presentation["scenarioCard"]
        opportunity_card = presentation["opportunityCard"]
        action_groups = presentation["actionCards"]
        secondary_actions = presentation.get("secondaryActionCards", [])
        decision_view = presentation.get("decisionView")
        dimension_bars = presentation.get("dimensionBars")
        evidence_todos = presentation.get("evidenceTodos")
        assert isinstance(scenario_card, dict)
        assert isinstance(opportunity_card, dict)
        assert isinstance(action_groups, list)
        assert isinstance(secondary_actions, list)
        assert isinstance(decision_view, dict)
        assert decision_view.get("oneLineDecision")
        assert decision_view.get("decisionLevel")
        assert decision_view.get("recommendedNextStep")
        assert isinstance(dimension_bars, list)
        assert {item.get("label") for item in dimension_bars} == {
            "需求强度",
            "趋势确定性",
            "视觉证明",
            "货架承接",
            "我方适配",
        }
        for bar in dimension_bars:
            assert bar.get("businessStatus") in {"强", "中", "弱"}
            assert isinstance(bar.get("progress"), int)
            assert bar.get("evidenceSummary")
        assert isinstance(evidence_todos, list)
        assert evidence_todos
        if chain["opportunityId"] == "opportunity_001":
            assert any("真人试戴" in json.dumps(todo, ensure_ascii=False) for todo in evidence_todos)
        assert any(todo.get("unlocks") for todo in evidence_todos)
        assert action_groups
        visible_primary_titles = [action["title"] for action in action_groups]
        assert visible_primary_titles == [
            title for title in PRIMARY_ACTION_TITLES if title in visible_primary_titles
        ]
        assert len(visible_primary_titles) <= len(PRIMARY_ACTION_TITLES)
        assert scenario_card.get("summary")
        assert scenario_card.get("proofStandard")
        assert isinstance(presentation.get("channelPaths"), list)
        scenario_payload = json.dumps(scenario_card, ensure_ascii=False)
        assert "货架承接场景" not in scenario_payload
        assert "内容种草场景" not in scenario_payload
        assert opportunity_card.get("what")
        assert opportunity_card.get("whyWorthDoing")
        assert "自然轻薄刘海补发片" in opportunity_card.get("what", "")
        assert "跨阶段共振" not in opportunity_card.get("what", "")
        opportunity_payload = json.dumps(
            {
                "what": opportunity_card.get("what"),
                "whyWorthDoing": opportunity_card.get("whyWorthDoing"),
                "keyEvidence": opportunity_card.get("keyEvidence"),
                "gapSummary": opportunity_card.get("gapSummary"),
            },
            ensure_ascii=False,
        )
        for phrase in ("自有承接款",):
            assert phrase in opportunity_payload
        for phrase in ("已验证需求", "趋势/增长信号", "供给承接缺口", "我方可执行性", "可验证动作"):
            assert phrase in json.dumps([card for card in cards if card["type"] == "opportunity"], ensure_ascii=False)
        if chain["opportunityId"] == "opportunity_001":
            assert "哪里可以买到自然轻薄款" in opportunity_payload
            assert "补齐真人近景证明素材" in opportunity_payload
        gap_summary = opportunity_card.get("gapSummary")
        assert isinstance(gap_summary, list)
        assert len(gap_summary) == len(set(gap_summary))
        assert sum("证明差距" in item for item in gap_summary) <= 1
        assert sum("需求证据覆盖风险" in item for item in gap_summary) <= 1
        for label in ("场景：", "需求：", "趋势：", "视觉承诺：", "竞品事实：", "我方事实：", "差距："):
            assert any(label in item for item in opportunity_card.get("reasoningLines", []))
        assert len(action_groups) <= len([card for card in cards if card["type"] == "action"])
        action_keys = set()
        for action_group in action_groups:
            assert action_group.get("title")
            assert action_group.get("targetObject")
            assert action_group.get("actionSummary")
            assert action_group.get("concreteSteps")
            assert action_group.get("sourcePath")
            assert action_group.get("gapSolved")
            assert action_group.get("validationMetric")
            assert first_text_for_test(action_group.get("targetAudience"), action_group.get("expressionFocus"))
            assert action_group.get("whyDoThis")
            assert action_group.get("doNow")
            assert action_group.get("expectedImpact")
            if "需补" in str(action_group.get("status")):
                assert action_group.get("prerequisiteTodo")
                assert "暂时做不了" in json.dumps(action_group, ensure_ascii=False)
            assert "按当前机会人群和场景表达" not in json.dumps(action_group, ensure_ascii=False)
            visible_action_payload = json.dumps(action_group, ensure_ascii=False)
            assert not any(token in visible_action_payload for token in ENGINEERING_VISIBLE_TOKENS)
            key = (action_group["title"], action_group["actionSummary"], action_group.get("targetObject"))
            assert key not in action_keys
            action_keys.add(key)
        assert len(card_ids) == len(cards)
        assert {"fact", "reasoning", "expression"} <= {card["layer"] for card in cards}
        assert {"scenario", "demand", "trend", "visual_promise", "opportunity", "gap", "action"} <= {
            card["type"] for card in cards
        }
        assert all(edge["from"] in card_ids and edge["to"] in card_ids for edge in edges)
        for card in cards:
            bv = card.get("businessView")
            assert isinstance(bv, dict), card["id"]
            assert bv.get("headline")
            assert bv.get("takeaway")
            assert isinstance(bv.get("concreteFacts"), list)
            assert isinstance(bv.get("explainTrace"), list)
        assert not any(
            card["type"] in {"trend", "visual_promise"} and edge["from"] == card["id"] and edge["relationType"] == "converts_to_action"
            for card in cards
            for edge in edges
        )
        action_cards = [card for card in cards if card["type"] == "action"]
        assert action_cards
        visible_action_keys = set()
        for action in action_cards:
            incoming = [edge for edge in edges if edge["to"] == action["id"]]
            assert any(edge["relationType"] == "converts_to_action" for edge in incoming)
            spec = action.get("actionSpec")
            assert isinstance(spec, dict), action["id"]
            assert spec.get("targetScope")
            assert spec.get("objective")
            assert isinstance(spec.get("evidenceBasis"), list)
            assert isinstance(action.get("reasoningPath"), list)
            assert action["reasoningPath"], action["id"]
            assert all(step["cardId"] in card_ids for step in action["reasoningPath"])
            action_key = (action["title"], spec.get("objective"), spec.get("targetScope"))
            assert action_key not in visible_action_keys
            visible_action_keys.add(action_key)
            if action["status"] == "ready":
                assert spec.get("targetObjects"), action["id"]
                assert spec.get("concreteChanges"), action["id"]

        blocked_actions = [card for card in action_cards if card["status"] == "blocked"]
        for action in blocked_actions:
            assert any(
                edge["to"] == action["id"] and edge["relationType"] == "blocks"
                for edge in edges
            )
            spec = action["actionSpec"]
            assert spec.get("blockedBy"), action["id"]
            assert "缺少真实视觉证明素材" in json.dumps(spec, ensure_ascii=False)

        title_actions = [card for card in action_cards if "标题" in card["title"]]
        assert title_actions
        assert any("自有承接款" in json.dumps(card["actionSpec"], ensure_ascii=False) for card in title_actions)
        expected_term = "term-a" if chain["opportunityId"] == "opportunity_001" else "term-b"
        assert any(expected_term in json.dumps(card["actionSpec"], ensure_ascii=False) for card in title_actions)
        visible_titles = [group["title"] for group in action_groups]
        if chain["opportunityId"] == "opportunity_001":
            assert visible_titles == PRIMARY_ACTION_TITLES
            assert any("标题与首屏表达优化" in title for title in visible_titles)
            assert any("补视觉证明素材" in title for title in visible_titles)
        demand_cards = [card for card in cards if card["type"] == "demand"]
        if chain["opportunityId"] == "opportunity_001":
            assert any("哪里可以买到自然轻薄款" in json.dumps(card["businessView"], ensure_ascii=False) for card in demand_cards)

    html = (artifact_root / "opportunity/reasoning_card_report.html").read_text(encoding="utf-8")
    md = (artifact_root / "opportunity/reasoning_card_report.md").read_text(encoding="utf-8")
    assert "机会洞察报告" in html
    assert "机会洞察报告" in md
    assert "机会推理卡片报告" not in html
    assert "机会推理卡片报告" not in md
    assert "按事实层、推理层、表达层拆解机会链" not in html
    assert "按事实层、推理层、表达层拆解机会链" not in md
    assert "<header class=\"chain-header\"" in html
    chain_header = html.split("<header class=\"chain-header\"", 1)[1].split("</header>", 1)[0]
    assert "需求：" not in chain_header
    assert "趋势/增长" not in chain_header
    assert "供给缺口" not in chain_header
    assert "已验证需求" in html
    assert "趋势/增长信号" in html
    assert "供给承接缺口" in html
    assert "我方可执行性" in html
    assert "可验证动作" in html
    for phrase in ("一句话决策", "需求强度", "趋势确定性", "视觉证明", "货架承接", "我方适配", "补证待办"):
        assert phrase in html
        assert phrase in md
    assert "中等机会" in html or "优先做" in html or "先观察" in html
    assert "暂时做不了" in html
    assert "先补" in html
    assert "补完解锁" in html
    assert "技术溯源" not in html
    assert "技术溯源" not in md
    assert '<details class="technical-trace">' not in html
    assert "```json" not in md
    visible_html = html
    for heading in ("场景卡", "机会卡", "动作卡"):
        assert heading in visible_html
    for old_heading in ("需求卡", "趋势卡", "视觉承诺卡", "事实卡", "GAP 卡"):
        assert f"<h2>{old_heading}</h2>" not in visible_html
    assert "自有承接款" in visible_html
    assert "哪里可以买到自然轻薄款" in visible_html
    for label in ("场景：", "需求：", "趋势：", "竞品事实：", "我方事实：", "差距："):
        assert label in visible_html
    assert "标题与首屏表达优化" in visible_html
    assert "补视觉证明素材" in visible_html
    assert "详情页证明顺序优化" in visible_html
    assert "按当前机会人群和场景表达" not in visible_html
    assert "来源路径" not in visible_html
    assert "当前无关键阻断" not in visible_html
    assert "scoreBand=" not in visible_html
    assert "qualityStatus=" not in visible_html
    assert "relationType" not in visible_html
    assert "speedType" not in visible_html
    assert "MoM" not in visible_html
    assert " counter" not in visible_html
    assert "怎么看效果" in visible_html
    assert "验收指标" not in visible_html
    for secondary_title in ("内容种草脚本", "链接分流验证", "备选改品/新品验证"):
        assert secondary_title in visible_html
    assert visible_html.count("缺少真实视觉证明素材") <= 3
    for engineering_field in ENGINEERING_VISIBLE_TOKENS + ("fiveDimensionTraceRef", "gapImpactGraph"):
        assert engineering_field not in visible_html
    for business_phrase in (
        "用数字冲击开场",
        "用设问制造点击理由",
        "用痛点共鸣承接用户顾虑",
        "用前后对比强化效果感",
        "白底整体图",
        "发缝/网底近景",
        "佩戴前后对比",
        "真实评价/买家秀",
        "首屏卖点证明",
        "材质结构说明",
        "顾虑回答",
        "评价证明",
    ):
        assert business_phrase in visible_html
    report = json.loads((artifact_root / "opportunity/reasoning_card_report.json").read_text(encoding="utf-8"))
    chain = report["opportunityChains"][0]
    assert chain["cards"]
    assert chain["edges"]
    assert any(card.get("sourceRefs") for card in chain["cards"])


def test_reasoning_report_consumes_optional_social_persona_segments(tmp_path: Path) -> None:
    artifact_root = build_post_action_fixture(tmp_path)
    write_social_persona_segments(artifact_root)

    result = run_script(REPORT_BUILDER, "--artifact-root", str(artifact_root))
    assert result.returncode == 0, result.stdout + result.stderr
    validator = run_script(REPORT_VALIDATOR, "--artifact-root", str(artifact_root))
    assert validator.returncode == 0, validator.stdout + validator.stderr

    report = json.loads((artifact_root / "opportunity/reasoning_card_report.json").read_text(encoding="utf-8"))
    chain = report["opportunityChains"][0]
    persona_cards = [card for card in chain["cards"] if card.get("type") == "persona_fact"]
    assert persona_cards
    presentation = chain["presentationViewV2"]
    scenario_payload = json.dumps(presentation["scenarioCard"], ensure_ascii=False)
    opportunity_payload = json.dumps(presentation["opportunityCard"], ensure_ascii=False)
    assert "发量焦虑日常用户" in scenario_payload
    assert "21-38岁" in scenario_payload
    assert "广东23%" in scenario_payload
    assert "怕闷热" in scenario_payload
    assert "轻薄假发片" in opportunity_payload
    assert "205-600元机会带" in opportunity_payload

    html = (artifact_root / "opportunity/reasoning_card_report.html").read_text(encoding="utf-8")
    visible_html = visible_html_without_technical_trace(html)
    assert "发量焦虑日常用户" in visible_html
    assert "社媒人群画像" in visible_html
    for token in ENGINEERING_VISIBLE_TOKENS:
        assert token not in visible_html


def test_reasoning_report_validator_rejects_guardrail_breaks(tmp_path: Path) -> None:
    artifact_root = build_post_action_fixture(tmp_path)
    result = run_script(REPORT_BUILDER, "--artifact-root", str(artifact_root))
    assert result.returncode == 0, result.stdout + result.stderr

    report_path = artifact_root / "opportunity/reasoning_card_report.json"
    report = json.loads(report_path.read_text(encoding="utf-8"))
    chain = report["opportunityChains"][0]
    trend = next(card for card in chain["cards"] if card["type"] == "trend")
    action = next(card for card in chain["cards"] if card["type"] == "action")
    chain["edges"].append(
        {
            "id": "edge_illegal_trend_to_action",
            "from": trend["id"],
            "to": action["id"],
            "relationType": "converts_to_action",
            "weight": 1.0,
            "evidenceRefs": [],
            "ruleId": "illegal_test_edge",
        }
    )
    report_path.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    validator = run_script(REPORT_VALIDATOR, "--artifact-root", str(artifact_root))
    assert validator.returncode != 0
    assert "trend/visual cannot convert directly to action" in validator.stdout


def test_reasoning_report_validator_rejects_missing_business_contract(tmp_path: Path) -> None:
    artifact_root = build_post_action_fixture(tmp_path)
    result = run_script(REPORT_BUILDER, "--artifact-root", str(artifact_root))
    assert result.returncode == 0, result.stdout + result.stderr

    report_path = artifact_root / "opportunity/reasoning_card_report.json"
    report = json.loads(report_path.read_text(encoding="utf-8"))
    chain = report["opportunityChains"][0]
    chain["cards"][0].pop("businessView", None)
    action = next(card for card in chain["cards"] if card["type"] == "action")
    action.pop("actionSpec", None)
    action.pop("reasoningPath", None)
    report_path.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    validator = run_script(REPORT_VALIDATOR, "--artifact-root", str(artifact_root))
    assert validator.returncode != 0
    assert "businessView" in validator.stdout
    assert "actionSpec" in validator.stdout
    assert "reasoningPath" in validator.stdout


def test_reasoning_report_polisher_writes_separate_non_drifting_outputs(tmp_path: Path) -> None:
    artifact_root = build_post_action_fixture(tmp_path)
    result = run_script(REPORT_BUILDER, "--artifact-root", str(artifact_root))
    assert result.returncode == 0, result.stdout + result.stderr

    polish = run_script(REPORT_POLISHER, "--artifact-root", str(artifact_root), "--provider", "fake")
    assert polish.returncode == 0, polish.stdout + polish.stderr
    polish_validator = run_script(REPORT_POLISH_VALIDATOR, "--artifact-root", str(artifact_root))
    assert polish_validator.returncode == 0, polish_validator.stdout + polish_validator.stderr

    report = json.loads((artifact_root / "opportunity/reasoning_card_report.json").read_text(encoding="utf-8"))
    polished = json.loads((artifact_root / "opportunity/reasoning_card_report_polished.json").read_text(encoding="utf-8"))
    assert polished["sourceReportRef"] == "opportunity/reasoning_card_report.json"
    assert polished["inputDigestHash"]
    assert polished["provider"] == "fake"
    assert polished["opportunityCount"] == report["opportunityCount"]
    assert {chain["opportunityId"] for chain in polished["opportunityChains"]} == {
        chain["opportunityId"] for chain in report["opportunityChains"]
    }
    source_payload = json.dumps(report["opportunityChains"], ensure_ascii=False)
    polished_payload = json.dumps(polished["opportunityChains"], ensure_ascii=False)
    for forbidden in ("new_opportunity", "new_action", "new_gap", "rankedOpportunityCards/999"):
        assert forbidden not in polished_payload
    assert "POLISHED" in polished_payload
    assert "自然轻薄刘海补发片" in polished_payload
    assert "自然轻薄刘海补发片" in source_payload
    html = (artifact_root / "opportunity/reasoning_card_report_polished.html").read_text(encoding="utf-8")
    assert "POLISHED" in html
    assert '<details class="technical-trace">' in html


def test_reasoning_report_polisher_supports_real_llm_provider_configs() -> None:
    spec = importlib.util.spec_from_file_location("report_polisher", REPORT_POLISHER)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)

    qwen = module.provider_config("qwen", model=None, base_url=None, api_key_env=None)
    deepseek = module.provider_config("deepseek", model=None, base_url=None, api_key_env=None)

    assert qwen.provider == "qwen"
    assert qwen.model == "qwen3.7-max"
    assert qwen.base_url == "https://dashscope.aliyuncs.com/compatible-mode/v1"
    assert qwen.api_key_env == "DASHSCOPE_API_KEY"
    assert deepseek.provider == "deepseek"
    assert deepseek.model == "deepseek-v4-pro"
    assert deepseek.base_url == "https://api.deepseek.com"
    assert deepseek.api_key_env == "DEEPSEEK_API_KEY"
    assert module.PROMPT_VERSION.startswith("opportunity_reasoning_report_polish_v")
