from __future__ import annotations

import json
import shutil
import subprocess
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
PYTHON = sys.executable
CANVAS_BUILDER = ROOT / "skills/core/opportunity-reasoning-canvas/scripts/build_reasoning_canvas.py"
CANVAS_VALIDATOR = ROOT / "skills/core/opportunity-reasoning-canvas/scripts/validate_reasoning_canvas.py"
UPSTREAM = ROOT / "projects/wig_bangs_validation/opportunity_tasks/g1_insight_validation"

EXPECTED_LANES = [
    "scenario",
    "demand",
    "trend",
    "visual_promise",
    "opportunity",
    "user_fact",
    "competitor_fact",
    "own_fact",
    "gap",
    "action",
]

EXPECTED_STAGES = [
    "scene_start",
    "signal_cluster",
    "opportunity_center",
    "fact_support_and_gap",
    "action_derivation",
]

ENGINEERING_TOKENS = (
    "hook_",
    "shot_",
    "detail_block_",
    "ev_",
    "ds_",
    "vp_",
    "demand:ds",
    "trend:ts",
    "visual:vp",
    "sourceRef",
    "gapId",
    "handoffId",
)

SEVEN_SKILL_LABELS = (
    "标题与首屏",
    "主图",
    "详情页",
    "短视频",
    "内容脚本",
    "链接分流",
    "新品/改品",
)


def run_builder(tmp_path: Path) -> Path:
    artifact_root = tmp_path / "g1"
    shutil.copytree(UPSTREAM, artifact_root)
    result = subprocess.run(
        [PYTHON, str(CANVAS_BUILDER), "--artifact-root", str(artifact_root)],
        cwd=ROOT,
        text=True,
        capture_output=True,
        check=False,
    )
    assert result.returncode == 0, result.stdout + result.stderr
    validator = subprocess.run(
        [PYTHON, str(CANVAS_VALIDATOR), "--artifact-root", str(artifact_root)],
        cwd=ROOT,
        text=True,
        capture_output=True,
        check=False,
    )
    assert validator.returncode == 0, validator.stdout + validator.stderr
    return artifact_root


def strip_technical_trace(html: str) -> str:
    visible = html
    while '<details class="technical-trace">' in visible:
        before, rest = visible.split('<details class="technical-trace">', 1)
        _, after = rest.split("</details>", 1)
        visible = before + after
    return visible


def test_reasoning_canvas_view_model_and_clickable_html(tmp_path: Path) -> None:
    artifact_root = run_builder(tmp_path)
    graph = json.loads((artifact_root / "opportunity/reasoning_canvas_graph.json").read_text(encoding="utf-8"))
    view = json.loads((artifact_root / "opportunity/reasoning_canvas_view.json").read_text(encoding="utf-8"))
    html = (artifact_root / "opportunity/reasoning_canvas_report.html").read_text(encoding="utf-8")

    node_ids = {node["id"] for node in graph["nodes"]}
    assert view["graphRef"] == "opportunity/reasoning_canvas_graph.json"
    assert view["opportunityCanvases"]
    for canvas in view["opportunityCanvases"]:
        assert [lane["laneId"] for lane in canvas["lanes"]] == EXPECTED_LANES
        card_ids = {card["cardId"] for lane in canvas["lanes"] for card in lane["cards"]}
        assert card_ids <= node_ids
        for lane in canvas["lanes"]:
            for card in lane["cards"]:
                assert card["title"]
                assert card["summary"]
                assert card["status"]
                assert isinstance(card["sourceRefs"], list)
                assert card["detailSections"], card["cardId"]
        for edge in canvas["visibleEdges"]:
            assert edge["from"] in card_ids
            assert edge["to"] in card_ids
            assert edge["label"]
        assert [stage["stageId"] for stage in canvas["presentationStages"]] == EXPECTED_STAGES
        assert isinstance(canvas.get("decisionView"), dict)
        assert canvas["decisionView"].get("oneLineDecision")
        assert isinstance(canvas.get("dimensionBars"), list)
        assert {item.get("label") for item in canvas["dimensionBars"]} == {
            "需求强度",
            "趋势确定性",
            "视觉证明",
            "货架承接",
            "我方适配",
        }
        assert isinstance(canvas.get("evidenceTodos"), list)
        assert canvas["evidenceTodos"]
        action_stage = next(stage for stage in canvas["presentationStages"] if stage["stageId"] == "action_derivation")
        for card in action_stage["cards"]:
            trace_graph = card.get("traceGraph")
            assert isinstance(trace_graph, dict), card["cardId"]
            assert trace_graph.get("nodes"), card["cardId"]
            assert trace_graph.get("edges"), card["cardId"]
            business_steps = trace_graph.get("businessSteps")
            assert isinstance(business_steps, list) and 3 <= len(business_steps) <= 6, card["cardId"]
            step_blob = json.dumps(business_steps, ensure_ascii=False)
            assert "场景" in step_blob
            assert "机会" in step_blob
            assert "动作" in step_blob
            trace_node_ids = {node["id"] for node in trace_graph["nodes"]}
            for edge in trace_graph["edges"]:
                assert edge["from"] in trace_node_ids
                assert edge["to"] in trace_node_ids
                assert edge["label"]
            if card.get("sourceActionCardIds"):
                assert set(card["sourceActionCardIds"]) <= set(trace_graph.get("sourceActionCardIds", []))

    assert "机会洞察画布" in html
    assert "机会推理画布" not in html
    assert "技术溯源" not in html
    assert '<details class="technical-trace">' not in html
    assert "一句话决策" in html
    assert "补证待办" in html
    assert '<section class="canvas-map"' in html
    assert 'class="trace-graph"' in html
    assert "动作溯源导图" in html
    assert "这张动作卡怎么来的" in html
    assert 'class="trace-steps"' in html
    assert 'class="trace-step"' in html
    assert 'class="trace-edges"' not in html
    assert 'id="detail-panel"' in html
    assert 'class="canvas-card-button ' in html
    assert 'data-card-id=' in html
    assert '<pre># 机会推理画布报告' not in html
    assert "场景卡" in html and "机会卡" in html and "动作卡" in html
    visible_html = strip_technical_trace(html)
    for token in ENGINEERING_TOKENS:
        assert token not in visible_html
    for token in ("来源路径", "speedType", "MoM", " counter"):
        assert token not in visible_html
    for field in ("pain/job", "desired outcome", "trend type", "visual promise", "proof pattern", "gap type", "Kill criterion"):
        assert field not in visible_html


def test_reasoning_canvas_stages_center_scene_and_opportunity(tmp_path: Path) -> None:
    artifact_root = run_builder(tmp_path)
    view = json.loads((artifact_root / "opportunity/reasoning_canvas_view.json").read_text(encoding="utf-8"))
    canvas = view["opportunityCanvases"][0]
    stages = {stage["stageId"]: stage for stage in canvas["presentationStages"]}

    scene_cards = stages["scene_start"]["cards"]
    assert len(scene_cards) == 1
    scene_payload = json.dumps(scene_cards[0]["detailSections"], ensure_ascii=False)
    for label in ("人群/角色", "任务/触发", "使用情境", "约束条件", "期望结果", "顾虑/证明标准"):
        assert label in scene_payload
    assert "shelf_side" not in scene_payload
    assert "opportunity_001_shelf_side" not in scene_payload
    assert "货架承接场景" not in scene_payload
    assert "内容种草场景" not in scene_payload

    opportunity_cards = stages["opportunity_center"]["cards"]
    assert len(opportunity_cards) == 1
    opportunity_payload = json.dumps(opportunity_cards[0]["detailSections"], ensure_ascii=False)
    for label in ("一句话决策", "需求强度", "趋势确定性", "视觉证明", "货架承接", "我方适配", "补证待办", "已验证需求", "趋势/增长信号", "供给承接缺口", "我方可执行性", "可验证动作"):
        assert label in opportunity_payload
    for phrase in ("高颅顶", "遮白发", "裸感", "已有", "补视觉证明素材"):
        assert phrase in opportunity_payload

    fact_gap_stage = stages["fact_support_and_gap"]
    assert fact_gap_stage["title"] == "事实支撑 / GAP"
    fact_roles = {card.get("supportRole") for card in fact_gap_stage["cards"]}
    assert {"user_fact", "competitor_fact", "own_fact"} <= fact_roles
    gap_titles = [card["title"] for card in fact_gap_stage["cards"] if card.get("supportRole") == "gap"]
    assert gap_titles
    assert len(gap_titles) == len(set(gap_titles))
    assert sum("证明差距" in title for title in gap_titles) <= 1
    assert sum("需求证据覆盖风险" in title for title in gap_titles) <= 1
    assert "用户事实卡" not in [stage["title"] for stage in canvas["presentationStages"]]


def test_reasoning_canvas_action_cards_show_seven_skills_and_blocked_gaps(tmp_path: Path) -> None:
    artifact_root = run_builder(tmp_path)
    view = json.loads((artifact_root / "opportunity/reasoning_canvas_view.json").read_text(encoding="utf-8"))
    canvas = view["opportunityCanvases"][0]
    action_stage = next(stage for stage in canvas["presentationStages"] if stage["stageId"] == "action_derivation")
    actions = [
        card
        for item in view["opportunityCanvases"]
        for lane in item["lanes"]
        if lane["laneId"] == "action"
        for card in lane["cards"]
    ]
    stage_titles = [card["title"] for card in action_stage["cards"]]
    assert len(action_stage["cards"]) < len(actions)
    assert "动作卡：货架标题与首屏文案" not in stage_titles
    assert "动作卡：内容标题与首屏文案" not in stage_titles
    assert "动作卡：标题与首屏表达优化" in stage_titles
    assert "动作卡：货架主图证明素材" not in stage_titles
    assert "动作卡：货架短视频分镜" not in stage_titles
    assert "动作卡：内容短视频分镜" not in stage_titles
    assert "动作卡：补视觉证明素材" in stage_titles
    action_payload = json.dumps(actions, ensure_ascii=False)
    for label in SEVEN_SKILL_LABELS:
        assert label in action_payload
    for card in actions:
        fields = json.dumps(card["detailSections"], ensure_ascii=False)
        assert "针对对象" in fields
        assert "为什么要做" in fields
        assert "现在怎么做" in fields
        assert "做完看什么" in fields
        assert "暂停条件" in fields
        assert "来源路径" not in fields
        assert "Kill criterion" not in fields
        if "需补证据" in card["status"]:
            assert "暂时做不了" in fields
            assert "先补" in fields or "补证据" in fields
            trace_graph = card.get("traceGraph") or {}
            edge_labels = {edge.get("label") for edge in trace_graph.get("edges", [])}
            assert "阻断" in edge_labels or "卡住了" in edge_labels
            step_blob = json.dumps(trace_graph.get("businessSteps") or [], ensure_ascii=False)
            assert "缺视觉证据" in step_blob or "卡住" in step_blob
