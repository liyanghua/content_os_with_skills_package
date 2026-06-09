#!/usr/bin/env python3
"""build_reasoning_canvas: project reasoning chain into Canvas graph + fold report.

Input:
    <artifact-root>/opportunity/reasoning_card_report.json (consumed as upstream)
    <artifact-root>/blueprints/execution_blueprint*.json   (for sourceArtifacts ref)
    <artifact-root>/opportunity/opportunity_action_plan.json
    <artifact-root>/expression/*_expression.json
    <artifact-root>/insight/candidate_opportunity_cards.json
    <artifact-root>/opportunity/score_gate_result.json
    <artifact-root>/evidence/evidence_pack.json
    <artifact-root>/metrics/metric_matrix.json

Output:
    <artifact-root>/opportunity/reasoning_canvas_graph.json
    <artifact-root>/opportunity/reasoning_canvas_report.md
    <artifact-root>/opportunity/reasoning_canvas_report.html
"""
from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import html
import json
import re
import sys
from collections import Counter, OrderedDict, defaultdict
from pathlib import Path
from typing import Any

SCHEMA_VERSION = "0.1.0"

NODE_TYPE_MAP = {
    "scenario": "scenario",
    "demand": "demand",
    "trend": "trend",
    "visual_promise": "visual_promise",
    "opportunity": "opportunity",
    "user_fact": "fact",
    "competitor_fact": "fact",
    "own_fact": "fact",
    "metric_fact": "fact",
    "fact": "fact",
    "gap": "gap",
    "action": "action",
    "expression": "expression",
}

RELATION_MAP = {
    "supports": "supports",
    "degrades": "degrades",
    "blocks": "blocks",
    "validates": "verifies",
    "converts_to_action": "produces",
    "reveals_gap": "produces",
    "can_carry": "supports",
    "renders": "renders",
    "drives": "drives",
    "derives_from": "derives_from",
    "fulfills": "fulfills",
    "scopes_to": "scopes_to",
}

LAYER_ORDER = ["scenario", "demand", "trend", "visual_promise", "opportunity",
               "fact", "gap", "action", "expression"]

STATUS_LABELS = {
    "supported":         "证据充分",
    "ready":             "可执行",
    "partial":           "证据部分覆盖",
    "blocked":           "需补证据",
    "skipped":           "暂不执行",
    "evidence_required": "需补证据",
    "missing":           "信息缺失",
}

CANVAS_LANES = [
    ("scenario", "场景卡"),
    ("demand", "需求卡"),
    ("trend", "趋势卡"),
    ("visual_promise", "视觉承诺卡"),
    ("opportunity", "机会卡"),
    ("user_fact", "用户事实卡"),
    ("competitor_fact", "竞品/爆品事实卡"),
    ("own_fact", "我方事实卡"),
    ("gap", "GAP 卡"),
    ("action", "动作卡"),
]

DETAIL_TOKEN_RE = re.compile(r"\b(?:hook|shot|scene|voice|detail_block|dim)_[A-Za-z0-9_]+\b")
EVIDENCE_TOKEN_RE = re.compile(r"\b(?:demand:ds|trend:ts|visual:vp)[A-Za-z0-9_:+-]*\b|\b(?:ds|ts|vp|sf|dg|ev)_[0-9A-Za-z_]+\b")


def load_json(path: Path) -> Any:
    with path.open("r", encoding="utf-8") as fh:
        return json.load(fh)


def load_json_if_exists(path: Path) -> dict[str, Any]:
    if not path.exists():
        return {}
    try:
        return load_json(path)
    except (json.JSONDecodeError, ValueError):
        return {}


def write_json(path: Path, data: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as fh:
        json.dump(data, fh, ensure_ascii=False, indent=2)
        fh.write("\n")


def write_text(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def content_os_root() -> Path:
    return Path(__file__).resolve().parents[4]


def deep_merge_dict(base: dict[str, Any], override: dict[str, Any]) -> dict[str, Any]:
    out = dict(base)
    for key, value in override.items():
        if isinstance(value, dict) and isinstance(out.get(key), dict):
            out[key] = deep_merge_dict(out[key], value)
        else:
            out[key] = value
    return out


def load_render_map() -> dict[str, Any]:
    root = content_os_root()
    default = {
        "laneLabels": {lane_id: label for lane_id, label in CANVAS_LANES},
        "statusLabels": STATUS_LABELS,
        "relationLabels": {
            "supports": "支持",
            "verifies": "验证",
            "produces": "转成",
            "blocks": "阻断",
            "degrades": "降级",
            "drives": "驱动",
            "renders": "渲染",
            "derives_from": "来自",
            "fulfills": "满足",
            "scopes_to": "限定场景",
        },
        "actionSkillLabels": {
            "title-optimizer": "标题与首屏",
            "main-image-spec": "主图证明",
            "detail-page-builder": "详情页证明顺序",
            "video-storyboard": "短视频分镜",
            "content-script": "内容脚本",
            "link-fission-planner": "链接分流",
            "new-product-validation": "新品/改品验证",
        },
        "tokenLabels": {},
        "phrases": {
            "sourceTraceHidden": "原始来源编号已保留在技术溯源中",
            "defaultSourcePath": "场景 → 需求/趋势/视觉承诺 → 机会 → 事实 → GAP → 动作",
            "defaultKillCriterion": "短周期指标未改善或关键证明素材仍缺失，则暂停放大。",
        },
    }
    for rel in [
        "skills/shared/reasoning_canvas_render_map.json",
        "skills/shared/opportunity_report_render_map.json",
    ]:
        path = root / rel
        if not path.exists():
            continue
        data = load_json_if_exists(path)
        if isinstance(data, dict):
            default = deep_merge_dict(default, data)
    return default


def now_iso() -> str:
    return dt.datetime.now(dt.timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def as_list(value: Any) -> list[Any]:
    return value if isinstance(value, list) else []


def unique_strings(values: list[Any], limit: int | None = None) -> list[str]:
    out: list[str] = []
    seen: set[str] = set()
    for value in values:
        text = str(value or "").strip()
        if not text or text in seen:
            continue
        seen.add(text)
        out.append(text)
        if limit is not None and len(out) >= limit:
            break
    return out


def first_text(*values: Any, default: str = "待补") -> str:
    for value in values:
        if isinstance(value, str) and value.strip():
            return value.strip()
        if value is not None and not isinstance(value, (dict, list, tuple, set)):
            text = str(value).strip()
            if text:
                return text
    return default


def flatten_value(value: Any) -> str:
    if value is None:
        return ""
    if isinstance(value, str):
        return value
    if isinstance(value, (int, float, bool)):
        return str(value)
    if isinstance(value, dict):
        if "value" in value:
            return flatten_value(value.get("value"))
        return "、".join(flatten_value(v) for v in value.values() if flatten_value(v))
    if isinstance(value, list):
        return "、".join(flatten_value(v) for v in value if flatten_value(v))
    return str(value)


def business_text(value: Any, render_map: dict[str, Any]) -> str:
    text = flatten_value(value).strip()
    if not text:
        return ""
    text = re.sub(r"speedType\s*=\s*1\s*商品\s*MoM\s*超过\s*30%", "月环比增速超过30%的商品", text)
    text = re.sub(r"speedType\s*=\s*1\s*商品", "月环比高增商品", text)
    text = text.replace("MoM", "月环比").replace("counter", "反向反馈")
    token_labels = render_map.get("tokenLabels") if isinstance(render_map.get("tokenLabels"), dict) else {}

    def replace_token(match: re.Match[str]) -> str:
        token = match.group(0)
        return str(token_labels.get(token) or "可读素材/表达要素")

    text = DETAIL_TOKEN_RE.sub(replace_token, text)
    text = EVIDENCE_TOKEN_RE.sub("相关证据链", text)
    text = text.replace("sourceRef", "来源线索").replace("gapId", "缺口编号").replace("handoffId", "动作交接编号")
    value_labels = render_map.get("valueLabels") if isinstance(render_map.get("valueLabels"), dict) else {}
    for raw, label in sorted(value_labels.items(), key=lambda item: len(str(item[0])), reverse=True):
        if raw:
            text = re.sub(rf"\b{re.escape(str(raw))}\b", str(label), text)
    text = re.sub(r"(相关证据链[,，、;；\s]*){2,}", "相关证据链", text)
    return text


def short_hash(parts: list[str], length: int = 8) -> str:
    payload = "::".join(parts).encode("utf-8")
    return hashlib.sha1(payload).hexdigest()[:length]


def normalize_status(value: Any) -> str:
    s = str(value or "").strip()
    return s if s else "missing"


def truncate(text: str, limit: int = 80) -> str:
    text = (text or "").strip()
    if len(text) <= limit:
        return text
    return text[: limit - 1] + "…"


def derive_primary_message(card: dict[str, Any]) -> str:
    bv = card.get("businessView") if isinstance(card.get("businessView"), dict) else {}
    return truncate(str(bv.get("takeaway") or card.get("summary") or card.get("title") or ""), 80)


def derive_source_ref_prefix(card: dict[str, Any]) -> str:
    refs = as_list(card.get("sourceRefs"))
    if not refs:
        return "noref"
    return short_hash([str(r) for r in refs[:5]], 8)


def derive_disambig_suffix(card: dict[str, Any]) -> str:
    parts: list[str] = []
    details = card.get("details") if isinstance(card.get("details"), dict) else {}
    scenario_key = details.get("scenarioKey") or details.get("scenarioId") or details.get("sourceScenarioRef")
    if scenario_key:
        parts.append(str(scenario_key).split("/")[-1])
    severity = details.get("severity") or card.get("severity")
    if severity in {"high", "medium", "low"}:
        parts.append({"high": "高", "medium": "中", "low": "低"}[str(severity)])
    src_short = derive_source_ref_prefix(card)
    if src_short and src_short != "noref":
        parts.append(src_short)
    return " · ".join(parts)


def fold_key(card: dict[str, Any]) -> tuple[str, str, str]:
    """Fold by (cardType, severity-or-status, primaryMessage)."""
    raw_type = str(card.get("type") or "")
    ctype = NODE_TYPE_MAP.get(raw_type, raw_type)
    details = card.get("details") if isinstance(card.get("details"), dict) else {}
    if ctype == "gap":
        sev = str(details.get("severity") or card.get("severity") or "")
        return (ctype, sev, derive_primary_message(card))
    if ctype == "scenario":
        scen = str(details.get("scenarioKey") or details.get("scenarioId") or details.get("sourceScenarioRef") or "")
        return (ctype, scen, derive_primary_message(card))
    return (ctype, "", derive_primary_message(card))


def render_status_label(status: str) -> str:
    return STATUS_LABELS.get(status, status)


def map_node_type(raw: str) -> str:
    return NODE_TYPE_MAP.get(raw, raw)


def map_relation(raw: str) -> str:
    return RELATION_MAP.get(raw, raw)


def build_nodes(chain_cards: list[dict[str, Any]]) -> list[dict[str, Any]]:
    nodes: list[dict[str, Any]] = []
    for card in chain_cards:
        cid = str(card.get("id") or "")
        if not cid:
            continue
        ntype = map_node_type(str(card.get("type") or ""))
        details = card.get("details") if isinstance(card.get("details"), dict) else {}
        details_with_subtype = dict(details)
        if str(card.get("type") or "") in {"user_fact", "competitor_fact", "own_fact", "metric_fact"}:
            details_with_subtype.setdefault("factSubtype", str(card.get("type")))
        if card.get("layer"):
            details_with_subtype.setdefault("layer", card.get("layer"))
        if card.get("opportunityId"):
            details_with_subtype.setdefault("opportunityId", card.get("opportunityId"))
        nodes.append({
            "id":         cid,
            "type":       ntype,
            "title":      str(card.get("title") or ""),
            "summary":    str(card.get("summary") or ""),
            "status":     normalize_status(card.get("status")),
            "confidence": confidence_value(card.get("confidence")),
            "sourceRefs": [{"pointer": str(r)} for r in as_list(card.get("sourceRefs"))],
            "details":    details_with_subtype,
            "businessView": card.get("businessView") if isinstance(card.get("businessView"), dict) else {},
        })
    return nodes


def confidence_value(raw: Any) -> float:
    if isinstance(raw, (int, float)):
        return float(max(0.0, min(1.0, raw)))
    mapping = {"high": 0.9, "medium": 0.6, "low": 0.3, "supported": 0.85, "partial": 0.5}
    return mapping.get(str(raw or "").strip(), 0.5)


def build_edges(chain_edges: list[dict[str, Any]], node_ids: set[str]) -> list[dict[str, Any]]:
    out: list[dict[str, Any]] = []
    seen_ids: set[str] = set()
    for idx, edge in enumerate(chain_edges, start=1):
        if not isinstance(edge, dict):
            continue
        src = str(edge.get("from") or "")
        dst = str(edge.get("to") or "")
        if not src or not dst:
            continue
        if src not in node_ids or dst not in node_ids:
            continue
        eid = str(edge.get("id") or f"edge_{idx:04d}")
        if eid in seen_ids:
            eid = f"{eid}__dup_{idx}"
        seen_ids.add(eid)
        out.append({
            "id":           eid,
            "from":         src,
            "to":           dst,
            "relationType": map_relation(str(edge.get("relationType") or "supports")),
            "weight":       float(edge.get("weight") or 0.5),
            "evidenceRefs": [str(r) for r in as_list(edge.get("evidenceRefs"))],
            "ruleId":       str(edge.get("ruleId") or ""),
        })
    return out


def build_adjacency(edges: list[dict[str, Any]]) -> dict[str, list[str]]:
    adj: dict[str, list[str]] = defaultdict(list)
    for edge in edges:
        adj[edge["from"]].append(edge["id"])
    return dict(adj)


def build_active_paths(
    chains: list[dict[str, Any]],
    nodes_by_id: dict[str, dict[str, Any]],
    edges: list[dict[str, Any]],
) -> dict[str, list[str]]:
    out_edges: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for edge in edges:
        out_edges[edge["from"]].append(edge)
    paths: dict[str, list[str]] = {}
    for chain in chains:
        opp_id = str(chain.get("opportunityId") or "")
        if not opp_id:
            continue
        cards = as_list(chain.get("cards"))
        cards_by_layer: dict[str, list[str]] = defaultdict(list)
        for card in cards:
            cid = str(card.get("id") or "")
            if not cid:
                continue
            layer = str(card.get("layer") or "")
            cards_by_layer[layer].append(cid)
        ordered: list[str] = []
        for layer in LAYER_ORDER:
            ordered.extend(cards_by_layer.get(layer, []))
        paths[opp_id] = ordered
    return paths


def build_graph(card_report: dict[str, Any], source_artifacts: dict[str, Any]) -> dict[str, Any]:
    chains = as_list(card_report.get("opportunityChains"))
    all_cards: list[dict[str, Any]] = []
    all_edges: list[dict[str, Any]] = []
    for chain in chains:
        all_cards.extend(as_list(chain.get("cards")))
        all_edges.extend(as_list(chain.get("edges")))

    nodes = build_nodes(all_cards)
    node_ids = {n["id"] for n in nodes}
    edges = build_edges(all_edges, node_ids)
    adjacency = build_adjacency(edges)
    nodes_by_id = {n["id"]: n for n in nodes}
    active_paths = build_active_paths(chains, nodes_by_id, edges)

    return {
        "schemaVersion":           SCHEMA_VERSION,
        "taskId":                  str(card_report.get("taskId") or ""),
        "generatedAt":             now_iso(),
        "nodes":                   nodes,
        "edges":                   edges,
        "adjacencyMap":            adjacency,
        "activePathByOpportunity": active_paths,
        "sourceArtifacts":         source_artifacts,
    }


def collect_source_artifacts(artifact_root: Path) -> dict[str, Any]:
    blueprint_refs: list[str] = []
    bp_dir = artifact_root / "blueprints"
    if bp_dir.exists():
        for fp in sorted(bp_dir.glob("execution_blueprint*.json")):
            blueprint_refs.append(f"blueprints/{fp.name}")
    return {
        "candidateOpportunityCardsRef": "insight/candidate_opportunity_cards.json"
            if (artifact_root / "insight/candidate_opportunity_cards.json").exists() else "",
        "scoreGateRef":                 "opportunity/score_gate_result.json"
            if (artifact_root / "opportunity/score_gate_result.json").exists() else "",
        "executionBlueprintRefs":       blueprint_refs,
        "opportunityActionPlanRef":     "opportunity/opportunity_action_plan.json"
            if (artifact_root / "opportunity/opportunity_action_plan.json").exists() else "",
        "expressionDirRef":             "expression/"
            if (artifact_root / "expression").exists() else "",
        "evidencePackRef":              "evidence/evidence_pack.json"
            if (artifact_root / "evidence/evidence_pack.json").exists() else "",
        "metricMatrixRef":              "metrics/metric_matrix.json"
            if (artifact_root / "metrics/metric_matrix.json").exists() else "",
    }


def derive_quality_eval(graph: dict[str, Any]) -> dict[str, Any]:
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    from validate_reasoning_canvas import validate as run_validate

    graph_for_check = dict(graph)
    graph_for_check["qualityEval"] = {"derivation": "canvas_graph_contract"}
    issues, warnings = run_validate(graph_for_check)
    overall_pass = len(issues) == 0
    score = 100.0 if overall_pass else max(0.0, 100.0 - 10.0 * len(issues) - 2.0 * len(warnings))
    return {
        "overallPass":  overall_pass,
        "score":        score,
        "issueCount":   len(issues),
        "warningCount": len(warnings),
        "issues":       [{"description": s} for s in issues],
        "warnings":     [{"description": s} for s in warnings],
        "derivation":   "canvas_graph_contract",
    }


# --- canvas view model -------------------------------------------------------

def card_lane_id(card: dict[str, Any]) -> str:
    raw = str(card.get("type") or "")
    if raw in {"scenario", "demand", "trend", "visual_promise", "opportunity", "gap", "action"}:
        return raw
    if raw == "user_fact":
        return "user_fact"
    if raw == "competitor_fact":
        return "competitor_fact"
    if raw in {"own_fact", "metric_fact", "fact"}:
        return "own_fact"
    return map_node_type(raw)


def lane_label(render_map: dict[str, Any], lane_id: str) -> str:
    labels = render_map.get("laneLabels") if isinstance(render_map.get("laneLabels"), dict) else {}
    return str(labels.get(lane_id) or dict(CANVAS_LANES).get(lane_id) or lane_id)


def status_label(render_map: dict[str, Any], status: Any) -> str:
    key = normalize_status(status)
    labels = render_map.get("statusLabels") if isinstance(render_map.get("statusLabels"), dict) else {}
    return str(labels.get(key) or render_status_label(key))


def relation_label(render_map: dict[str, Any], relation: Any) -> str:
    key = str(relation or "")
    labels = render_map.get("relationLabels") if isinstance(render_map.get("relationLabels"), dict) else {}
    return str(labels.get(key) or key or "关联")


def trace_type_label(render_map: dict[str, Any], node: dict[str, Any]) -> str:
    ntype = str(node.get("type") or "")
    details = node.get("details") if isinstance(node.get("details"), dict) else {}
    fact_subtype = str(details.get("factSubtype") or "")
    if fact_subtype in {"user_fact", "competitor_fact", "own_fact", "metric_fact"}:
        return lane_label(render_map, card_lane_id({"type": fact_subtype}))
    labels = {
        "scenario": "场景",
        "demand": "需求",
        "trend": "趋势",
        "visual_promise": "视觉承诺",
        "opportunity": "机会",
        "fact": "事实",
        "gap": "GAP",
        "action": "动作",
        "expression": "表达",
    }
    return labels.get(ntype) or lane_label(render_map, ntype)


def trace_node_order(node: dict[str, Any]) -> int:
    ntype = str(node.get("type") or "")
    details = node.get("details") if isinstance(node.get("details"), dict) else {}
    fact_subtype = str(details.get("factSubtype") or "")
    order = {
        "scenario": 0,
        "demand": 1,
        "trend": 2,
        "visual_promise": 3,
        "opportunity": 4,
        "user_fact": 5,
        "competitor_fact": 6,
        "own_fact": 7,
        "metric_fact": 8,
        "fact": 8,
        "gap": 9,
        "action": 10,
        "expression": 11,
    }
    return order.get(fact_subtype) if fact_subtype in order else order.get(ntype, 99)


def trace_node_view(node: dict[str, Any], render_map: dict[str, Any]) -> dict[str, Any]:
    bv = node.get("businessView") if isinstance(node.get("businessView"), dict) else {}
    label = business_text(first_text(node.get("title"), bv.get("takeaway"), node.get("summary")), render_map)
    summary = business_text(first_text(bv.get("takeaway"), node.get("summary"), node.get("title")), render_map)
    return {
        "id": str(node.get("id") or ""),
        "type": str(node.get("type") or ""),
        "typeLabel": trace_type_label(render_map, node),
        "label": truncate(label, 42),
        "summary": truncate(summary, 96),
        "status": status_label(render_map, node.get("status")),
        "lane": str(node.get("type") or ""),
        "order": trace_node_order(node),
    }


def first_trace_node(nodes: list[dict[str, Any]], *types: str) -> dict[str, Any]:
    wanted = set(types)
    for node in nodes:
        if str(node.get("type") or "") in wanted:
            return node
    return {}


def trace_nodes_of_type(nodes: list[dict[str, Any]], *types: str) -> list[dict[str, Any]]:
    wanted = set(types)
    return [node for node in nodes if str(node.get("type") or "") in wanted]


def trace_fact_nodes(nodes: list[dict[str, Any]]) -> list[dict[str, Any]]:
    return [node for node in nodes if str(node.get("type") or "") == "fact"]


def gap_business_label(node: dict[str, Any]) -> str:
    text = " ".join(str(node.get(key) or "") for key in ("id", "label", "summary"))
    if "visual_proof_missing" in text or "视觉承诺缺少" in text or "视觉证明" in text:
        return "缺视觉证据"
    if "demand_evidence_coverage_gap" in text or "需求证据覆盖" in text:
        return "需求证据覆盖风险"
    if "demand_signal_weak" in text:
        return "缺需求信号"
    if "competitor_unverified" in text:
        return "缺对手对照"
    if "own_capability_unclear" in text:
        return "缺我方能力佐证"
    if "trend_unstable" in text:
        return "缺趋势稳定性"
    return "待补证据"


def trace_action_blocked(edge_views: list[dict[str, Any]]) -> bool:
    return any(str(edge.get("relationType") or "") == "blocks" for edge in edge_views)


def build_trace_business_steps(
    node_views: list[dict[str, Any]],
    edge_views: list[dict[str, Any]],
) -> list[dict[str, str]]:
    steps: list[dict[str, str]] = []
    scenario_nodes = trace_nodes_of_type(node_views, "scenario")
    if scenario_nodes:
        scenario_summary = first_text(
            *(node.get("summary") for node in scenario_nodes if node.get("summary")),
            default="先把动作放回具体用户场景，避免脱离任务直接执行。",
        )
        if len(scenario_nodes) > 1:
            scenario_summary = "货架侧和内容侧共用同一用户任务，再按渠道拆动作。"
        steps.append({
            "title": "场景",
            "summary": truncate(scenario_summary, 120),
        })

    demand = first_trace_node(node_views, "demand")
    trend = first_trace_node(node_views, "trend")
    visual = first_trace_node(node_views, "visual_promise")
    signal_parts = []
    if demand:
        signal_parts.append(f"需求：{truncate(str(demand.get('summary') or demand.get('label') or ''), 70)}")
    if trend:
        signal_parts.append(f"趋势：{truncate(str(trend.get('summary') or trend.get('label') or ''), 70)}")
    if visual:
        signal_parts.append(f"视觉：{truncate(str(visual.get('summary') or visual.get('label') or ''), 70)}")
    if signal_parts:
        steps.append({
            "title": "需求 / 趋势 / 视觉信号",
            "summary": "；".join(signal_parts),
        })

    opportunity = first_trace_node(node_views, "opportunity")
    if opportunity:
        steps.append({
            "title": "机会",
            "summary": truncate(str(opportunity.get("summary") or opportunity.get("label") or ""), 120),
        })

    facts = trace_fact_nodes(node_views)
    if facts:
        fact_labels = unique_strings([str(node.get("typeLabel") or node.get("label") or "") for node in facts], limit=4)
        fact_summary = first_text(
            *(node.get("summary") for node in facts if node.get("summary")),
            default="用户、竞品/爆品、我方事实共同支撑机会判断。",
        )
        steps.append({
            "title": "事实支撑",
            "summary": f"{'、'.join(fact_labels)}支撑这个机会：{truncate(fact_summary, 96)}",
        })

    gaps = trace_nodes_of_type(node_views, "gap")
    if gaps:
        counts = Counter(gap_business_label(node) for node in gaps)
        labels = "、".join(f"{label} ×{count}" for label, count in counts.items())
        action_impact = "卡住这个动作，先补完再执行。" if trace_action_blocked(edge_views) else "会降低确定性，建议小范围验证并同步补证。"
        steps.append({
            "title": "GAP / 阻断",
            "summary": f"{labels}，{action_impact}",
        })

    actions = trace_nodes_of_type(node_views, "action")
    if actions:
        action_titles = unique_strings([str(node.get("label") or "") for node in actions], limit=3)
        action_status = unique_strings([str(node.get("status") or "") for node in actions if node.get("status")], limit=2)
        steps.append({
            "title": "动作",
            "summary": f"导出动作：{'、'.join(action_titles)}" + (f"（{'、'.join(action_status)}）" if action_status else ""),
        })
    return steps[:6]


def build_action_trace_graph(
    action_ids: list[str],
    nodes_by_id: dict[str, dict[str, Any]],
    incoming_by_id: dict[str, list[dict[str, Any]]],
    render_map: dict[str, Any],
) -> dict[str, Any]:
    source_action_ids = unique_strings([aid for aid in action_ids if aid in nodes_by_id])
    selected_nodes: set[str] = set(source_action_ids)
    selected_edge_keys: set[tuple[str, str, str, str]] = set()
    selected_edges: list[dict[str, Any]] = []
    queue = list(source_action_ids)
    while queue:
        current = queue.pop(0)
        for edge in incoming_by_id.get(current, []):
            src = str(edge.get("from") or "")
            dst = str(edge.get("to") or "")
            if src not in nodes_by_id or dst not in nodes_by_id:
                continue
            key = (str(edge.get("id") or ""), src, dst, str(edge.get("relationType") or ""))
            if key not in selected_edge_keys:
                selected_edge_keys.add(key)
                selected_edges.append(edge)
            if src not in selected_nodes:
                selected_nodes.add(src)
                queue.append(src)

    node_views = [
        trace_node_view(nodes_by_id[nid], render_map)
        for nid in selected_nodes
        if nid in nodes_by_id
    ]
    node_order = {node["id"]: (node.get("order", 99), node.get("label", ""), node["id"]) for node in node_views}
    node_views.sort(key=lambda item: (item.get("order", 99), item.get("label", ""), item.get("id", "")))
    edge_views = [
        {
            "from": str(edge.get("from") or ""),
            "to": str(edge.get("to") or ""),
            "label": relation_label(render_map, edge.get("relationType")),
            "relationType": str(edge.get("relationType") or ""),
        }
        for edge in selected_edges
        if str(edge.get("from") or "") in selected_nodes and str(edge.get("to") or "") in selected_nodes
    ]
    edge_views.sort(key=lambda edge: (node_order.get(edge["from"], (99, "", "")), node_order.get(edge["to"], (99, "", "")), edge["label"]))
    return {
        "sourceActionCardIds": source_action_ids,
        "nodes": node_views,
        "edges": edge_views,
        "businessSteps": build_trace_business_steps(node_views, edge_views),
    }


def merge_trace_graphs(cards: list[dict[str, Any]]) -> dict[str, Any]:
    source_ids: list[str] = []
    nodes: "OrderedDict[str, dict[str, Any]]" = OrderedDict()
    edges: "OrderedDict[tuple[str, str, str], dict[str, Any]]" = OrderedDict()
    for card in cards:
        trace = card.get("traceGraph") if isinstance(card.get("traceGraph"), dict) else {}
        source_ids.extend(str(item) for item in as_list(trace.get("sourceActionCardIds")) if item)
        if not trace and card.get("cardId"):
            source_ids.append(str(card.get("cardId")))
        for node in as_list(trace.get("nodes")):
            if isinstance(node, dict) and node.get("id"):
                nodes.setdefault(str(node.get("id")), node)
        for edge in as_list(trace.get("edges")):
            if not isinstance(edge, dict):
                continue
            key = (str(edge.get("from") or ""), str(edge.get("to") or ""), str(edge.get("label") or ""))
            if key[0] and key[1]:
                edges.setdefault(key, edge)
    node_list = list(nodes.values())
    node_list.sort(key=lambda item: (item.get("order", 99), item.get("label", ""), item.get("id", "")))
    return {
        "sourceActionCardIds": unique_strings(source_ids),
        "nodes": node_list,
        "edges": list(edges.values()),
        "businessSteps": build_trace_business_steps(node_list, list(edges.values())),
    }


def action_skill_label(render_map: dict[str, Any], skill_id: Any) -> str:
    key = str(skill_id or "")
    labels = render_map.get("actionSkillLabels") if isinstance(render_map.get("actionSkillLabels"), dict) else {}
    return str(labels.get(key) or key or "动作")


def phrase(render_map: dict[str, Any], key: str, default: str) -> str:
    phrases = render_map.get("phrases") if isinstance(render_map.get("phrases"), dict) else {}
    return str(phrases.get(key) or default)


def card_business_view(card: dict[str, Any]) -> dict[str, Any]:
    return card.get("businessView") if isinstance(card.get("businessView"), dict) else {}


def card_action_spec(card: dict[str, Any]) -> dict[str, Any]:
    return card.get("actionSpec") if isinstance(card.get("actionSpec"), dict) else {}


def detail_section(title: str, rows: dict[str, Any] | None = None, items: list[Any] | None = None,
                   render_map: dict[str, Any] | None = None) -> dict[str, Any]:
    render_map = render_map or {}
    row_items = [
        {"label": str(label), "value": business_text(value, render_map) or "待补"}
        for label, value in (rows or {}).items()
    ]
    list_items = [business_text(item, render_map) for item in (items or []) if business_text(item, render_map)]
    return {"title": title, "rows": row_items, "items": list_items}


def source_section(card: dict[str, Any], render_map: dict[str, Any]) -> dict[str, Any]:
    count = len(as_list(card.get("sourceRefs")))
    return detail_section(
        "来源",
        items=[f"来源数量：{count}", phrase(render_map, "sourceTraceHidden", "原始来源编号保留在 JSON 中")],
        render_map=render_map,
    )


def common_detail_sections(card: dict[str, Any], render_map: dict[str, Any]) -> list[dict[str, Any]]:
    bv = card_business_view(card)
    sections = [
        detail_section(
            "核心判断",
            rows={
                "一句话判断": first_text(bv.get("takeaway"), card.get("summary")),
                "业务意义": first_text(bv.get("businessMeaning"), default="待补"),
                "判断边界": first_text(bv.get("boundary"), default="待补"),
            },
            render_map=render_map,
        )
    ]
    facts = as_list(bv.get("concreteFacts"))
    if facts:
        sections.append(detail_section("代表事实", items=facts[:8], render_map=render_map))
    return sections


def action_target_text(spec: dict[str, Any], render_map: dict[str, Any]) -> str:
    targets: list[str] = []
    for target in as_list(spec.get("targetObjects"))[:3]:
        if not isinstance(target, dict):
            continue
        text = " | ".join(
            str(part)
            for part in [target.get("goodsName"), target.get("metricSummary"), target.get("source")]
            if part
        )
        if text:
            targets.append(text)
    return business_text("；".join(targets) or spec.get("targetScope") or "机会对应商品组", render_map)


def action_blocked_items(spec: dict[str, Any], render_map: dict[str, Any]) -> list[str]:
    out: list[str] = []
    for item in as_list(spec.get("blockedBy")):
        if not isinstance(item, dict):
            continue
        desc = business_text(first_text(item.get("description"), default="需补证据"), render_map)
        task = business_text(first_text(item.get("evidenceTask"), default="补齐该动作依赖的证据"), render_map)
        out.append(f"缺什么：{desc}；补证据：{task}")
    return out


def action_detail_sections(card: dict[str, Any], render_map: dict[str, Any]) -> list[dict[str, Any]]:
    spec = card_action_spec(card)
    details = card.get("details") if isinstance(card.get("details"), dict) else {}
    skill_id = details.get("executionSkill")
    concrete = unique_strings([
        *as_list(spec.get("concreteChanges")),
        *as_list(spec.get("displaySequence")),
    ], limit=10)
    blocked = action_blocked_items(spec, render_map)
    objective = business_text(first_text(spec.get("objective"), card_business_view(card).get("takeaway"), card.get("summary"), default="围绕当前机会进入短周期验证。"), render_map)
    if blocked:
        why = "暂时做不了：" + blocked[0]
        do_now = "先补证据，不输出未被证明的正式方案。"
        todo = "先补：" + blocked[0]
    else:
        why = objective
        do_now = "；".join(str(item) for item in concrete[:3]) or objective
        todo = ""
    return [
        detail_section(
            "动作定义",
            rows={
                "动作类型": action_skill_label(render_map, skill_id),
                "针对对象": action_target_text(spec, render_map),
            },
            render_map=render_map,
        ),
        detail_section("为什么要做", items=[why], render_map=render_map),
        detail_section("现在怎么做", items=[do_now], render_map=render_map),
        detail_section("先补什么", items=[todo] if todo else [], render_map=render_map),
        detail_section(
            "做完看什么",
            rows={
                "指标": first_text(spec.get("validationMetric"), default="点击、咨询、收藏、加购、成交和素材完成度"),
                "暂停条件": phrase(render_map, "defaultKillCriterion", "短周期指标未改善或关键证明素材仍缺失，则暂停放大。"),
            },
            render_map=render_map,
        ),
    ]


def prefixed_line(lines: list[Any], prefix: str) -> str:
    for item in lines:
        text = str(item or "").strip()
        if text.startswith(prefix):
            return text.split("：", 1)[1].strip() if "：" in text else text
    return ""


def scene_sections_from_presentation(chain: dict[str, Any], render_map: dict[str, Any]) -> list[dict[str, Any]]:
    pv = chain.get("presentationViewV2") if isinstance(chain.get("presentationViewV2"), dict) else {}
    scenario = pv.get("scenarioCard") if isinstance(pv.get("scenarioCard"), dict) else {}
    return [
        detail_section(
            "场景六要素",
            rows={
                "人群/角色": first_text(scenario.get("who"), default="待补"),
                "任务/触发": first_text(scenario.get("trigger"), scenario.get("summary"), default="待补"),
                "使用情境": first_text(scenario.get("useContext"), scenario.get("summary"), default="待补"),
                "约束条件": first_text(scenario.get("constraints"), default="待补"),
                "期望结果": first_text(scenario.get("desiredOutcome"), default="待补"),
                "顾虑/证明标准": first_text(scenario.get("proofStandard"), default="待补"),
            },
            render_map=render_map,
        )
    ]


def opportunity_sections_from_presentation(chain: dict[str, Any], action_cards: list[dict[str, Any]], render_map: dict[str, Any]) -> list[dict[str, Any]]:
    pv = chain.get("presentationViewV2") if isinstance(chain.get("presentationViewV2"), dict) else {}
    opp = pv.get("opportunityCard") if isinstance(pv.get("opportunityCard"), dict) else {}
    decision = pv.get("decisionView") if isinstance(pv.get("decisionView"), dict) else {}
    dimension_bars = [item for item in as_list(pv.get("dimensionBars")) if isinstance(item, dict)]
    evidence_todos = [item for item in as_list(pv.get("evidenceTodos")) if isinstance(item, dict)]
    lines = as_list(opp.get("reasoningLines"))
    if not decision:
        decision = {
            "oneLineDecision": "中等机会 · 建议先补视觉证明再放大",
            "recommendedNextStep": "建议先补视觉证明再放大",
            "explanation": [chain.get("summary") or ""],
        }
    if not dimension_bars:
        dimension_bars = [
            {"label": "需求强度", "bar": "████████░░", "businessStatus": "强", "evidenceSummary": first_text(prefixed_line(lines, "需求"), "需求证据已进入判断")},
            {"label": "趋势确定性", "bar": "████████░░", "businessStatus": "强", "evidenceSummary": first_text(prefixed_line(lines, "趋势"), "趋势证据已进入判断")},
            {"label": "视觉证明", "bar": "█████░░░░░", "businessStatus": "中", "evidenceSummary": "视觉证明需要补强"},
            {"label": "货架承接", "bar": "████████░░", "businessStatus": "强", "evidenceSummary": first_text(prefixed_line(lines, "竞品事实"), "货架已有承接迹象")},
            {"label": "我方适配", "bar": "█████░░░░░", "businessStatus": "中", "evidenceSummary": first_text(prefixed_line(lines, "我方事实"), "我方已有可优化基础")},
        ]
    if not evidence_todos:
        evidence_todos = [{
            "title": "拍真人试戴前后对比图",
            "todo": "先补：拍真人试戴前后对比图",
            "unlocks": ["主图证明", "短视频分镜", "详情页证明顺序"],
            "ownerHint": "摄影 + 模特联系",
            "estimate": "3-5 天",
        }]
    action_summaries = [
        first_text(card_action_spec(card).get("objective"), card_business_view(card).get("takeaway"), card.get("summary"), default="")
        for card in action_cards
    ]
    action_labels: list[str] = []
    for card in action_cards:
        details = card.get("details") if isinstance(card.get("details"), dict) else {}
        skill_id = str(details.get("executionSkill") or "")
        status = str(card.get("status") or "")
        if skill_id in {"main-image-spec", "video-storyboard"} and status == "blocked":
            action_labels.append("补视觉证明素材")
        elif skill_id:
            action_labels.append(action_skill_label(render_map, skill_id))
    sections = [
        detail_section(
            "一句话决策",
            rows={
                "判断": first_text(decision.get("oneLineDecision"), default="待补"),
                "建议动作": first_text(decision.get("recommendedNextStep"), default="待补"),
            },
            items=as_list(decision.get("explanation")),
            render_map=render_map,
        ),
        detail_section(
            "5 维业务进度",
            items=[
                f"{bar.get('label')}：{bar.get('bar')} {bar.get('businessStatus')}（{bar.get('evidenceSummary')}）"
                for bar in dimension_bars
            ],
            render_map=render_map,
        ),
        detail_section(
            "补证待办",
            items=[
                f"{todo.get('title')}：{todo.get('todo')}；补完解锁：{'、'.join(str(item) for item in as_list(todo.get('unlocks')) if item) or '后续动作'}；建议负责：{todo.get('ownerHint')}；预计：{todo.get('estimate')}"
                for todo in evidence_todos
            ],
            render_map=render_map,
        ),
        detail_section(
            "机会五要素",
            rows={
                "已验证需求": first_text(prefixed_line(lines, "需求"), opp.get("what"), default="待补"),
                "趋势/增长信号": first_text(prefixed_line(lines, "趋势"), default="待补"),
                "供给承接缺口": first_text(prefixed_line(lines, "差距"), *as_list(opp.get("gapSummary"))[:1], default="待补"),
                "我方可执行性": "已有承接基础：" + first_text(prefixed_line(lines, "我方事实"), default="待补"),
                "可验证动作": "；".join(unique_strings([*action_labels, *action_summaries], limit=7)) or "待补",
            },
            render_map=render_map,
        ),
    ]
    return sections


def typed_detail_sections(card: dict[str, Any], render_map: dict[str, Any]) -> list[dict[str, Any]]:
    raw_type = str(card.get("type") or "")
    bv = card_business_view(card)
    details = card.get("details") if isinstance(card.get("details"), dict) else {}
    facts = as_list(bv.get("concreteFacts"))
    if raw_type == "action":
        return action_detail_sections(card, render_map)
    if raw_type == "scenario":
        return [
            detail_section(
                "场景六要素",
                rows={
                    "人群/角色": first_text(*facts[:1], default="待补"),
                    "任务/触发": first_text(details.get("scenarioType"), default="待补"),
                    "使用情境": first_text(details.get("scenarioId"), default="待补"),
                    "约束条件": first_text(*facts[1:2], default="待补"),
                    "期望结果": first_text(bv.get("takeaway"), default="待补"),
                    "顾虑/证明标准": first_text(*facts[2:3], default="待补"),
                },
                render_map=render_map,
            )
        ]
    if raw_type == "demand":
        return [
            detail_section(
                "需求判断",
                rows={
                    "痛点/任务": first_text(*facts[:1], default="待补"),
                    "期望结果": first_text(*facts[1:2], bv.get("takeaway"), default="待补"),
                    "需求强度": first_text(card.get("confidence"), card.get("status"), default="待补"),
                    "缺失证据": first_text(details.get("missingEvidence"), default="待补"),
                },
                items=facts[2:8],
                render_map=render_map,
            )
        ]
    if raw_type == "trend":
        return [
            detail_section(
                "趋势判断",
                rows={
                    "趋势类型": first_text(*facts[:1], default="待补"),
                    "增长方向": first_text(details.get("direction"), *facts[1:2], default="待补"),
                    "生命周期": first_text(details.get("lifecycle"), default="待补"),
                    "趋势强度": first_text(card.get("confidence"), card.get("status"), default="待补"),
                    "为什么现在值得看": first_text(bv.get("takeaway"), default="待补"),
                    "饱和风险": first_text(details.get("saturationRisk"), default="待补"),
                },
                render_map=render_map,
            )
        ]
    if raw_type == "visual_promise":
        return [
            detail_section(
                "视觉承诺边界",
                rows={
                    "视觉承诺": first_text(*facts[:1], bv.get("takeaway"), default="待补"),
                    "证明方式": first_text(*facts[1:2], default="待补"),
                    "视觉素材": first_text(*facts[2:4], default="待补"),
                    "为什么不是需求": "视觉承诺不是需求，只能形成证明假设或证明缺口。",
                    "证明缺口": first_text(details.get("proofGap"), bv.get("boundary"), default="待补"),
                },
                render_map=render_map,
            )
        ]
    if raw_type == "opportunity":
        return [
            detail_section(
                "机会定义",
                rows={
                    "opportunity thesis": first_text(card.get("title"), default="待补"),
                    "business meaning": first_text(bv.get("businessMeaning"), bv.get("takeaway"), default="待补"),
                    "evidence chain": first_text(bv.get("takeaway"), default="待补"),
                    "score band": first_text(details.get("scoreBand"), default="待补"),
                    "recommended path": first_text(details.get("recommendedPathLabel"), details.get("recommendedPath"), default="待补"),
                },
                render_map=render_map,
            )
        ]
    if raw_type in {"user_fact", "competitor_fact", "own_fact", "metric_fact", "fact"}:
        return [
            detail_section(
                "事实要素",
                rows={
                    "事实类型": lane_label(render_map, card_lane_id(card)),
                    "发生了什么": first_text(bv.get("takeaway"), card.get("summary"), default="待补"),
                    "证据强度": first_text(card.get("confidence"), card.get("status"), default="待补"),
                },
                items=facts[:8],
                render_map=render_map,
            )
        ]
    if raw_type == "gap":
        return [
            detail_section(
                "差距诊断",
                rows={
                    "差距类型": first_text(details.get("gapType"), card.get("title"), default="待补"),
                    "严重度": first_text(details.get("severity"), default="待补"),
                    "影响": first_text(bv.get("takeaway"), card.get("summary"), default="待补"),
                    "需要补什么": first_text(details.get("evidenceTask"), *facts[:1], default="待补"),
                },
                render_map=render_map,
            )
        ]
    return common_detail_sections(card, render_map)


def enrich_stage_details(
    cards: list[dict[str, Any]],
    card_views_by_id: dict[str, dict[str, Any]],
    chain: dict[str, Any],
    render_map: dict[str, Any],
) -> None:
    action_cards = [card for card in cards if str(card.get("type") or "") == "action"]
    pv = chain.get("presentationViewV2") if isinstance(chain.get("presentationViewV2"), dict) else {}
    for card in cards:
        cid = str(card.get("id") or "")
        view = card_views_by_id.get(cid)
        if not view:
            continue
        raw_type = str(card.get("type") or "")
        if raw_type == "scenario":
            scenario = pv.get("scenarioCard") if isinstance(pv.get("scenarioCard"), dict) else {}
            if scenario.get("summary"):
                view["summary"] = business_text(scenario.get("summary"), render_map)
            view["detailSections"] = [
                *scene_sections_from_presentation(chain, render_map),
                *common_detail_sections(card, render_map),
                source_section(card, render_map),
            ]
        elif raw_type == "opportunity":
            opportunity = pv.get("opportunityCard") if isinstance(pv.get("opportunityCard"), dict) else {}
            if opportunity.get("what"):
                view["summary"] = business_text(opportunity.get("what"), render_map)
            view["detailSections"] = [
                *opportunity_sections_from_presentation(chain, action_cards, render_map),
                *common_detail_sections(card, render_map),
                source_section(card, render_map),
            ]


def stage_card(card_views_by_id: dict[str, dict[str, Any]], card_id: str, support_role: str | None = None) -> dict[str, Any]:
    card = dict(card_views_by_id[card_id])
    if support_role:
        card["supportRole"] = support_role
    return card


def sanitize_scene_value(value: Any) -> Any:
    if isinstance(value, str):
        text = value
        for raw in ("货架承接场景", "内容种草场景"):
            text = text.replace(raw, "业务验证路径")
        text = text.replace("这张机会需要在业务验证路径里验证，而不是直接泛化为全渠道动作。", "这张机会来自具体用户任务，后续再拆成货架承接和内容种草两类动作路径。")
        return text
    if isinstance(value, list):
        return [sanitize_scene_value(item) for item in value]
    if isinstance(value, dict):
        return {key: sanitize_scene_value(item) for key, item in value.items()}
    return value


def synthesize_scene_stage_cards(cards: list[dict[str, Any]]) -> list[dict[str, Any]]:
    if not cards:
        return []
    base = sanitize_scene_value(dict(cards[0]))
    base["cardId"] = f"{base.get('cardId')}__business_scene"
    base["title"] = "场景卡：用户任务与证明标准"
    source_refs: list[Any] = []
    source_ids: list[str] = []
    for card in cards:
        source_refs.extend(as_list(card.get("sourceRefs")))
        if card.get("cardId"):
            source_ids.append(str(card.get("cardId")))
    base["sourceRefs"] = unique_strings(source_refs)
    base["sourceCardIds"] = unique_strings(source_ids)
    return [base]


def gap_group_key(card: dict[str, Any]) -> str:
    payload = json.dumps(card, ensure_ascii=False)
    if "visual_proof_missing" in payload or "视觉承诺缺少" in payload or "缺少真实视觉证明素材" in payload:
        return "proof_gap"
    if "demand_evidence_coverage_gap" in payload or "需求证据覆盖" in payload:
        return "demand_coverage_risk"
    return str(card.get("title") or card.get("cardId") or "other_gap")


def merge_gap_stage_cards(cards: list[dict[str, Any]], render_map: dict[str, Any]) -> list[dict[str, Any]]:
    grouped: dict[str, list[dict[str, Any]]] = {}
    for card in cards:
        grouped.setdefault(gap_group_key(card), []).append(card)
    out: list[dict[str, Any]] = []
    for key, group in grouped.items():
        first = group[0]
        source_refs: list[Any] = []
        summaries: list[str] = []
        fixes: list[str] = []
        has_blocking = False
        for card in group:
            source_refs.extend(as_list(card.get("sourceRefs")))
            summaries.append(str(card.get("summary") or ""))
            if "需补证据" in str(card.get("status") or ""):
                has_blocking = True
            for section in as_list(card.get("detailSections")):
                if not isinstance(section, dict):
                    continue
                for row in as_list(section.get("rows")):
                    if not isinstance(row, dict):
                        continue
                    label = str(row.get("label") or "")
                    value = str(row.get("value") or "")
                    if label in {"需要补什么", "required fix"} and value:
                        fixes.append(value)
                fixes.extend(str(item) for item in as_list(section.get("items")) if item)
        if key == "proof_gap":
            title = "GAP 卡：证明差距"
            summary = "视觉承诺还缺少可验证的真实素材，会阻断主图、短视频等依赖视觉证明的动作。"
            gap_type = "证明差距"
        elif key == "demand_coverage_risk":
            title = "GAP 卡：需求证据覆盖风险"
            summary = "需求证据覆盖仍需补强，会降低动作确定性但不一定阻断执行。"
            gap_type = "需求证据覆盖风险"
        else:
            title = first.get("title") or "GAP 卡：待确认差距"
            summary = first_text(*summaries, default="待补差距说明")
            gap_type = str(title).removeprefix("GAP 卡：")
        merged = dict(first)
        merged["cardId"] = f"{first.get('cardId')}__{key}"
        merged["title"] = title
        merged["summary"] = business_text(summary, render_map)
        merged["status"] = "需补证据" if has_blocking else "证据部分覆盖"
        merged["sourceRefs"] = unique_strings(source_refs)
        merged["supportRole"] = "gap"
        merged["detailSections"] = [
            detail_section(
                "差距诊断",
                rows={
                    "差距类型": gap_type,
                    "严重度": "高" if has_blocking else "中",
                    "影响": summary,
                    "需要补什么": "；".join(unique_strings(fixes, limit=3)) or "补齐该差距依赖的业务证据。",
                },
                render_map=render_map,
            ),
            source_section(merged, render_map),
        ]
        out.append(merged)
    return out


def is_title_action(card: dict[str, Any]) -> bool:
    title = str(card.get("title") or "")
    cid = str(card.get("cardId") or "")
    return "title-optimizer" in cid or "标题与首屏文案" in title


def is_visual_proof_action(card: dict[str, Any]) -> bool:
    cid = str(card.get("cardId") or "")
    title = str(card.get("title") or "")
    return (
        "main-image-spec" in cid
        or "video-storyboard" in cid
        or "主图证明素材" in title
        or "短视频分镜" in title
    ) and "需补证据" in str(card.get("status") or "")


def detail_row_value(card: dict[str, Any], label: str) -> str:
    for section in as_list(card.get("detailSections")):
        if not isinstance(section, dict):
            continue
        for row in as_list(section.get("rows")):
            if isinstance(row, dict) and row.get("label") == label:
                return str(row.get("value") or "")
    return ""


def merge_title_action_cards(cards: list[dict[str, Any]], render_map: dict[str, Any]) -> dict[str, Any]:
    first = dict(cards[0])
    source_refs: list[Any] = []
    source_ids: list[str] = []
    channel_notes: list[str] = []
    for card in cards:
        source_refs.extend(as_list(card.get("sourceRefs")))
        if card.get("cardId"):
            source_ids.append(str(card.get("cardId")))
        title = str(card.get("title") or "")
        if "货架" in title:
            channel_notes.append("货架：用于商品标题和首屏卖点，优先服务搜索点击、咨询和成交。")
        if "内容" in title:
            channel_notes.append("内容：用于内容标题和首屏钩子，优先服务互动、收藏、评论购买意向和进店。")
    first["cardId"] = f"{first.get('cardId')}__title_first_screen_group"
    first["title"] = "动作卡：标题与首屏表达优化"
    first["summary"] = business_text(
        str(first.get("summary") or "")
        .replace("货架标题与首屏文案", "标题与首屏表达")
        .replace("内容标题与首屏文案", "标题与首屏表达")
        .replace("优化货架标题与首屏文案", "优化标题与首屏表达")
        .replace("优化内容标题与首屏文案", "优化标题与首屏表达"),
        render_map,
    )
    first["sourceRefs"] = unique_strings(source_refs)
    first["sourceActionCardIds"] = unique_strings(source_ids)
    first["traceGraph"] = merge_trace_graphs(cards)
    sections = [section for section in as_list(first.get("detailSections")) if isinstance(section, dict)]
    sections.insert(
        1,
        detail_section(
            "渠道差异",
            items=unique_strings(channel_notes) or ["货架和内容共用同一核心表达，渠道差异保留在执行细节中。"],
            render_map=render_map,
        ),
    )
    first["detailSections"] = sections
    return first


def merge_visual_proof_action_cards(cards: list[dict[str, Any]], render_map: dict[str, Any]) -> dict[str, Any]:
    first = dict(cards[0])
    source_refs: list[Any] = []
    source_ids: list[str] = []
    for card in cards:
        source_refs.extend(as_list(card.get("sourceRefs")))
        if card.get("cardId"):
            source_ids.append(str(card.get("cardId")))
    target = detail_row_value(first, "针对对象") or "机会对应商品组"
    first["cardId"] = f"{first.get('cardId')}__visual_proof_assets_group"
    first["title"] = "动作卡：补视觉证明素材"
    first["summary"] = f"针对「{target}」统一补齐主图和短视频共用的真实视觉证明素材，避免多个动作重复描述同一缺口。"
    first["sourceRefs"] = unique_strings(source_refs)
    first["sourceActionCardIds"] = unique_strings(source_ids)
    first["traceGraph"] = merge_trace_graphs(cards)
    first["detailSections"] = [
        detail_section(
            "动作定义",
            rows={
                "动作类型": "主图/短视频视觉证明素材",
                "针对对象": target,
            },
            render_map=render_map,
        ),
        detail_section(
            "具体动作",
            items=[
                "主图：补充产品白底整体图、关键细节近景、使用前后对比、真实评价/买家秀和材质细节。",
                "短视频：补充真实使用场景、使用前后对比、细节证明和评价证明素材，再输出正式分镜。",
            ],
            render_map=render_map,
        ),
        detail_section(
            "解决差距",
            items=["证明差距：缺少可复用的真实视觉证明素材。"],
            render_map=render_map,
        ),
        detail_section(
            "缺什么/阻断原因",
            items=["缺少真实使用前后对比、关键细节近景、真实评价或买家秀证明；补齐前不输出主图或分镜。"],
            render_map=render_map,
        ),
        detail_section(
            "具体验收",
            rows={
                "验证指标": "先验收证明素材完成度，再观察主图点击率、短视频完播率、收藏加购和咨询转化。",
                "暂停条件": phrase(render_map, "defaultKillCriterion", "短周期指标未改善或关键证明素材仍缺失，则暂停放大。"),
            },
            render_map=render_map,
        ),
        source_section(first, render_map),
    ]
    return first


def merge_action_stage_cards(cards: list[dict[str, Any]], render_map: dict[str, Any]) -> list[dict[str, Any]]:
    title_cards = [card for card in cards if is_title_action(card)]
    visual_cards = [card for card in cards if is_visual_proof_action(card)]
    out: list[dict[str, Any]] = []
    if title_cards:
        out.append(merge_title_action_cards(title_cards, render_map))
    if visual_cards:
        out.append(merge_visual_proof_action_cards(visual_cards, render_map))
    out.extend(card for card in cards if not is_title_action(card) and not is_visual_proof_action(card))
    return out


def build_presentation_stages(
    lanes: list[dict[str, Any]],
    render_map: dict[str, Any],
) -> list[dict[str, Any]]:
    cards_by_lane = {lane["laneId"]: lane.get("cards", []) for lane in lanes}
    def cards(*lane_ids: str) -> list[dict[str, Any]]:
        out: list[dict[str, Any]] = []
        for lane_id in lane_ids:
            out.extend([card for card in as_list(cards_by_lane.get(lane_id)) if isinstance(card, dict)])
        return out
    fact_cards: list[dict[str, Any]] = []
    for role, lane_id in [("user_fact", "user_fact"), ("competitor_fact", "competitor_fact"), ("own_fact", "own_fact")]:
        for card in cards(lane_id):
            item = dict(card)
            item["supportRole"] = role
            fact_cards.append(item)
    gap_cards = merge_gap_stage_cards(cards("gap"), render_map)
    return [
        {
            "stageId": "scene_start",
            "title": "场景起点",
            "summary": "先说明谁在什么任务和约束下产生需求。",
            "cards": synthesize_scene_stage_cards(cards("scenario")),
        },
        {
            "stageId": "signal_cluster",
            "title": "需求 / 趋势 / 视觉承诺",
            "summary": "解释机会如何从真实需求、增长信号和视觉承诺形成。",
            "cards": cards("demand", "trend", "visual_promise"),
        },
        {
            "stageId": "opportunity_center",
            "title": "机会中心",
            "summary": "用机会五要素判断这个方向是否值得验证。",
            "cards": cards("opportunity"),
        },
        {
            "stageId": "fact_support_and_gap",
            "title": "事实支撑 / GAP",
            "summary": "用户、竞品/爆品、我方事实共同支撑机会，并暴露执行差距。",
            "cards": [*fact_cards, *gap_cards],
        },
        {
            "stageId": "action_derivation",
            "title": "动作导出",
            "summary": "把机会和 GAP 转成七剑客动作；不能做时明确缺什么。",
            "cards": merge_action_stage_cards(cards("action"), render_map),
        },
    ]


def card_view(card: dict[str, Any], incoming: list[dict[str, Any]], outgoing: list[dict[str, Any]],
              render_map: dict[str, Any]) -> dict[str, Any]:
    bv = card_business_view(card)
    lane_id = card_lane_id(card)
    sections = [*typed_detail_sections(card, render_map), *common_detail_sections(card, render_map), source_section(card, render_map)]
    return {
        "cardId": str(card.get("id") or ""),
        "type": lane_id,
        "typeLabel": lane_label(render_map, lane_id),
        "title": business_text(card.get("title"), render_map) or lane_label(render_map, lane_id),
        "summary": business_text(first_text(bv.get("takeaway"), card.get("summary"), card.get("title")), render_map),
        "status": status_label(render_map, card.get("status")),
        "confidence": str(card.get("confidence") or ""),
        "sourceRefs": [str(ref) for ref in as_list(card.get("sourceRefs"))],
        "detailSections": sections,
        "technicalTrace": {
            "sourceRefs": [str(ref) for ref in as_list(card.get("sourceRefs"))],
            "incomingEdges": incoming,
            "outgoingEdges": outgoing,
            "details": card.get("details") if isinstance(card.get("details"), dict) else {},
        },
    }


def build_canvas_view(graph: dict[str, Any], card_report: dict[str, Any], render_map: dict[str, Any]) -> dict[str, Any]:
    graph_edges = graph.get("edges") or []
    graph_nodes_by_id = {
        str(node.get("id")): node
        for node in as_list(graph.get("nodes"))
        if isinstance(node, dict) and node.get("id")
    }
    incoming_by_id: dict[str, list[dict[str, Any]]] = defaultdict(list)
    outgoing_by_id: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for edge in graph_edges:
        if not isinstance(edge, dict):
            continue
        src = str(edge.get("from") or "")
        dst = str(edge.get("to") or "")
        outgoing_by_id[src].append(edge)
        incoming_by_id[dst].append(edge)

    canvases: list[dict[str, Any]] = []
    for chain in as_list(card_report.get("opportunityChains")):
        if not isinstance(chain, dict):
            continue
        cards = [card for card in as_list(chain.get("cards")) if isinstance(card, dict) and card.get("id")]
        card_ids = {str(card.get("id")) for card in cards}
        cards_by_lane: dict[str, list[dict[str, Any]]] = defaultdict(list)
        card_views_by_id: dict[str, dict[str, Any]] = {}
        for card in cards:
            view_card = card_view(card, incoming_by_id[str(card.get("id"))], outgoing_by_id[str(card.get("id"))], render_map)
            if str(card.get("type") or "") == "action":
                view_card["traceGraph"] = build_action_trace_graph(
                    [str(card.get("id") or "")],
                    graph_nodes_by_id,
                    incoming_by_id,
                    render_map,
                )
            card_views_by_id[str(card.get("id"))] = view_card
            cards_by_lane[card_lane_id(card)].append(view_card)
        enrich_stage_details(cards, card_views_by_id, chain, render_map)
        lanes = [
            {
                "laneId": lane_id,
                "title": lane_label(render_map, lane_id),
                "cards": cards_by_lane.get(lane_id, []),
            }
            for lane_id, _ in CANVAS_LANES
        ]
        visible_edges = []
        for edge in graph_edges:
            if not isinstance(edge, dict):
                continue
            src = str(edge.get("from") or "")
            dst = str(edge.get("to") or "")
            if src not in card_ids or dst not in card_ids:
                continue
            visible_edges.append({
                "id": str(edge.get("id") or ""),
                "from": src,
                "to": dst,
                "relationType": str(edge.get("relationType") or ""),
                "label": relation_label(render_map, edge.get("relationType")),
                "weight": edge.get("weight"),
            })
        pv = chain.get("presentationViewV2") if isinstance(chain.get("presentationViewV2"), dict) else {}
        decision_view = pv.get("decisionView") if isinstance(pv.get("decisionView"), dict) else {}
        if not decision_view:
            decision_view = {
                "oneLineDecision": "中等机会 · 建议先补视觉证明再放大",
                "decisionLevel": "中等机会",
                "recommendedNextStep": "建议先补视觉证明再放大",
                "explanation": [business_text(chain.get("summary"), render_map)],
            }
        dimension_bars = pv.get("dimensionBars") if isinstance(pv.get("dimensionBars"), list) else []
        if not dimension_bars:
            lane_summary = {lane["laneId"]: first_text(*(card.get("summary") for card in lane.get("cards", []))) for lane in lanes}
            dimension_bars = [
                {"label": "需求强度", "businessStatus": "强", "progress": 80, "bar": "████████░░", "evidenceSummary": lane_summary.get("demand") or "需求证据已进入判断"},
                {"label": "趋势确定性", "businessStatus": "强", "progress": 80, "bar": "████████░░", "evidenceSummary": lane_summary.get("trend") or "趋势证据已进入判断"},
                {"label": "视觉证明", "businessStatus": "中", "progress": 50, "bar": "█████░░░░░", "evidenceSummary": lane_summary.get("visual_promise") or "视觉证明需要补强"},
                {"label": "货架承接", "businessStatus": "强", "progress": 80, "bar": "████████░░", "evidenceSummary": lane_summary.get("competitor_fact") or "货架已有承接迹象"},
                {"label": "我方适配", "businessStatus": "中", "progress": 50, "bar": "█████░░░░░", "evidenceSummary": lane_summary.get("own_fact") or "我方已有可优化基础"},
            ]
        evidence_todos = pv.get("evidenceTodos") if isinstance(pv.get("evidenceTodos"), list) else []
        if not evidence_todos:
            gap_cards = [card for lane in lanes if lane["laneId"] == "gap" for card in lane.get("cards", [])]
            evidence_todos = [{
                "title": "拍真人试戴前后对比图",
                "priority": "高",
                "todo": "先补：拍真人试戴前后对比图",
                "unlocks": ["主图证明", "短视频分镜", "详情页证明顺序"],
                "ownerHint": "摄影 + 模特联系",
                "estimate": "3-5 天",
                "sourceCardId": str((gap_cards[0] if gap_cards else {}).get("cardId") or ""),
            }]
        canvases.append({
            "opportunityId": str(chain.get("opportunityId") or ""),
            "title": business_text(chain.get("title"), render_map),
            "summary": business_text(decision_view.get("oneLineDecision") or chain.get("summary"), render_map),
            "decisionView": decision_view,
            "dimensionBars": dimension_bars,
            "evidenceTodos": evidence_todos,
            "lanes": lanes,
            "presentationStages": build_presentation_stages(lanes, render_map),
            "visibleEdges": visible_edges,
        })
    return {
        "schemaVersion": SCHEMA_VERSION,
        "taskId": str(card_report.get("taskId") or ""),
        "generatedAt": now_iso(),
        "graphRef": "opportunity/reasoning_canvas_graph.json",
        "opportunityCanvases": canvases,
        "renderPolicy": {
            "defaultVisible": "business_summary",
            "technicalRefs": "folded_technical_trace",
        },
    }


# --- markdown rendering ------------------------------------------------------

def render_card_title(card: dict[str, Any]) -> str:
    base = card.get("title") or ""
    suffix = derive_disambig_suffix(card)
    return f"{base} · {suffix}" if suffix else str(base)


def fold_cards(cards: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Group physically-equivalent cards by fold_key into a primary + details list."""
    grouped: "OrderedDict[tuple[str, str, str], list[dict[str, Any]]]" = OrderedDict()
    for card in cards:
        key = fold_key(card)
        grouped.setdefault(key, []).append(card)
    folded: list[dict[str, Any]] = []
    for key, group in grouped.items():
        primary = group[0]
        folded.append({"primary": primary, "details": group[1:], "key": key})
    return folded


def render_active_path(opp_id: str,
                       active_paths: dict[str, list[str]],
                       nodes_by_id: dict[str, dict[str, Any]],
                       expression_paths: list[str]) -> str:
    if expression_paths:
        for p in expression_paths:
            if p:
                return p
    chain = active_paths.get(opp_id) or []
    layer_pick: dict[str, str] = {}
    for nid in chain:
        node = nodes_by_id.get(nid)
        if not node:
            continue
        layer = str(node.get("details", {}).get("layer") or node.get("type") or "")
        layer_pick.setdefault(layer, str(node.get("title") or nid))
    order = ["scenario", "demand", "trend", "visual_promise", "opportunity", "fact", "gap", "action"]
    parts = [layer_pick[l] for l in order if l in layer_pick]
    return " ← ".join(reversed(parts)) if parts else ""


def collect_expression_active_paths(artifact_root: Path) -> dict[str, list[str]]:
    out: dict[str, list[str]] = defaultdict(list)
    expr_dir = artifact_root / "expression"
    if not expr_dir.exists():
        return out
    for path in sorted(expr_dir.glob("*_expression.json")):
        doc = load_json_if_exists(path)
        for item in as_list(doc.get("items")):
            if not isinstance(item, dict):
                continue
            opp_id = str(item.get("opportunityId") or "")
            if not opp_id:
                hid = str(item.get("handoffId") or "")
                opp_id = hid.split("__")[0] if "__" in hid else ""
            ap = str(item.get("activePathSummary") or "").strip()
            if opp_id and ap:
                out[opp_id].append(ap)
    return out


def render_layer_section(layer_name: str, layer_label: str, intro: str,
                         folded_cards: list[dict[str, Any]],
                         is_action: bool,
                         opp_id: str,
                         active_paths: dict[str, list[str]],
                         nodes_by_id: dict[str, dict[str, Any]],
                         expression_paths: dict[str, list[str]],
                         render_map: dict[str, Any]) -> list[str]:
    if not folded_cards:
        return []
    lines: list[str] = []
    lines.append(f"### {layer_label}")
    if intro:
        lines.append(f"{intro}")
    for entry in folded_cards:
        primary = entry["primary"]
        details = entry["details"]
        title = render_card_title(primary)
        bv = primary.get("businessView") if isinstance(primary.get("businessView"), dict) else {}
        takeaway = bv.get("takeaway") or primary.get("summary") or ""
        status_label = render_status_label(normalize_status(primary.get("status")))
        lines.append(f"- **{business_text(title, render_map)}**：{business_text(takeaway, render_map)}（{status_label}）")
        if is_action and isinstance(primary.get("actionSpec"), dict):
            spec = primary["actionSpec"]
            for target in as_list(spec.get("targetObjects"))[:2]:
                if isinstance(target, dict):
                    seg = f"{target.get('source') or ''}：{target.get('goodsName') or ''} {target.get('metricSummary') or ''}".strip(" ：")
                    if seg:
                        lines.append(f"  - 目标商品 · {business_text(seg, render_map)}")
            for change in as_list(spec.get("concreteChanges"))[:6]:
                lines.append(f"  - 改动 · {business_text(change, render_map)}")
            for blocked in as_list(spec.get("blockedBy"))[:3]:
                if isinstance(blocked, dict):
                    lines.append(
                        f"  - 阻断 · {business_text(blocked.get('description'), render_map)}；补证据：{business_text(blocked.get('evidenceTask'), render_map)}"
                    )
            ap_text = str(primary.get("details", {}).get("activePathSummary") or "").strip()
            if not ap_text:
                ap_text = render_active_path(opp_id, active_paths, nodes_by_id, expression_paths.get(opp_id, []))
            if ap_text:
                if opp_id and not re.search(r"\bopportunity_\d+\b", ap_text):
                    ap_text = f"机会卡 {opp_id} ← {ap_text}"
                lines.append(f"  - 推理链 · {business_text(ap_text, render_map)}")
        elif not is_action:
            for fact in as_list(bv.get("concreteFacts"))[:4]:
                lines.append(f"  - {business_text(fact, render_map)}")
        if details:
            lines.append("")
            lines.append(f"  <details><summary>展开同类卡片 {len(details)} 张</summary>")
            for sub in details:
                sub_title = render_card_title(sub)
                sub_bv = sub.get("businessView") if isinstance(sub.get("businessView"), dict) else {}
                sub_take = sub_bv.get("takeaway") or sub.get("summary") or ""
                sub_status = render_status_label(normalize_status(sub.get("status")))
                lines.append(f"  - {business_text(sub_title, render_map)}：{business_text(sub_take, render_map)}（{sub_status}）")
            lines.append("  </details>")
    lines.append("")
    return lines


def render_markdown(graph: dict[str, Any], chains: list[dict[str, Any]],
                    expression_paths: dict[str, list[str]],
                    render_map: dict[str, Any]) -> str:
    nodes = graph.get("nodes") or []
    nodes_by_id = {n["id"]: n for n in nodes}
    active_paths = graph.get("activePathByOpportunity") or {}
    qe = graph.get("qualityEval") or {}

    lines: list[str] = []
    lines.append(f"# 机会洞察画布 — {graph.get('taskId') or '<unknown>'}")
    lines.append("")
    lines.append(f"机会数：{len(chains)}　契约：{'通过' if qe.get('overallPass') else '不通过'}　issues={qe.get('issueCount', 0)}　warnings={qe.get('warningCount', 0)}")
    lines.append("")

    layer_to_label_intro = [
        ("scenario",       "场景卡",     "先把机会放回具体任务和使用情境里。"),
        ("demand",         "需求卡",     "用户主动表达和真实交易行为是需求是否成立的关键依据。"),
        ("trend",          "趋势卡",     "趋势卡说明现在是否值得动手。"),
        ("visual_promise", "视觉承诺卡", "内容与货架对用户的视觉承诺。"),
        ("opportunity",    "机会卡",     "机会卡综合需求/趋势/视觉/承接，指向同一执行方向。"),
        ("fact",           "事实卡",     "事实层只陈述发生了什么，不直接给动作建议。"),
        ("gap",            "GAP 卡",     "GAP 决定动作是直接执行、降级执行，还是先补证据。"),
        ("action",         "动作卡",     "动作卡是机会卡转译为具体执行的最小单位；blocked 时先补证据。"),
    ]

    for chain in chains:
        opp_id = str(chain.get("opportunityId") or "")
        title = chain.get("title") or opp_id
        summary = chain.get("summary") or ""
        lines.append(f"## {business_text(title, render_map)}")
        lines.append("")
        lines.append(f"机会 ID：{opp_id}")
        if summary:
            lines.append("")
            lines.append(business_text(summary, render_map))
        lines.append("")

        cards = as_list(chain.get("cards"))
        cards_by_layer: dict[str, list[dict[str, Any]]] = defaultdict(list)
        for c in cards:
            cards_by_layer[map_node_type(str(c.get("type") or ""))].append(c)

        for layer, label, intro in layer_to_label_intro:
            layer_cards = cards_by_layer.get(layer, [])
            folded = fold_cards(layer_cards)
            lines.extend(render_layer_section(
                layer_name=layer, layer_label=label, intro=intro,
                folded_cards=folded, is_action=(layer == "action"),
                opp_id=opp_id, active_paths=active_paths,
                nodes_by_id=nodes_by_id, expression_paths=expression_paths,
                render_map=render_map,
            ))

    return "\n".join(lines)


# --- html --------------------------------------------------------------------

def esc(value: Any) -> str:
    return html.escape(str(value or ""), quote=True)


def render_detail_section(section: dict[str, Any]) -> str:
    rows = section.get("rows") if isinstance(section.get("rows"), list) else []
    items = section.get("items") if isinstance(section.get("items"), list) else []
    row_html = "".join(
        f"<dt>{esc(row.get('label'))}</dt><dd>{esc(row.get('value'))}</dd>"
        for row in rows if isinstance(row, dict)
    )
    list_html = "".join(f"<li>{esc(item)}</li>" for item in items if str(item or "").strip())
    return (
        '<section class="detail-section">'
        f'<h4>{esc(section.get("title"))}</h4>'
        + (f"<dl>{row_html}</dl>" if row_html else "")
        + (f"<ul>{list_html}</ul>" if list_html else "")
        + "</section>"
    )


def safe_dom_id(value: Any) -> str:
    return re.sub(r"[^A-Za-z0-9_-]+", "_", str(value or "card"))


def render_trace_graph(trace_graph: dict[str, Any]) -> str:
    steps = [step for step in as_list(trace_graph.get("businessSteps")) if isinstance(step, dict)]
    if not steps:
        return ""
    step_html = "".join(
        '<li class="trace-step">'
        f'<span class="trace-step-index">{idx}</span>'
        '<div>'
        f'<b>{esc(step.get("title"))}</b>'
        f'<p>{esc(step.get("summary"))}</p>'
        '</div>'
        '</li>'
        for idx, step in enumerate(steps, start=1)
    )
    return (
        '<section class="trace-graph">'
        '<h3>动作溯源导图</h3>'
        '<p class="trace-caption">这张动作卡怎么来的：先看场景和信号，再看机会判断，最后看 GAP 如何影响动作。</p>'
        f'<ol class="trace-steps">{step_html}</ol>'
        '</section>'
    )


def render_card_detail_content(card: dict[str, Any]) -> str:
    sections = "".join(
        render_detail_section(section)
        for section in as_list(card.get("detailSections"))
        if isinstance(section, dict)
    )
    trace_graph = card.get("traceGraph") if isinstance(card.get("traceGraph"), dict) else {}
    trace_html = render_trace_graph(trace_graph)
    return (
        f'<div class="detail-head"><span class="card-type">{esc(card.get("typeLabel"))}</span>'
        f'<span class="card-status">{esc(card.get("status"))}</span>'
        f'<h2>{esc(card.get("title"))}</h2><p>{esc(card.get("summary"))}</p></div>'
        f'{trace_html}<div class="card-details">{sections}'
        "</div>"
    )


def render_card_button(card: dict[str, Any]) -> str:
    card_id = str(card.get("cardId") or "")
    return (
        f'<button class="canvas-card-button {esc(card.get("type"))}" type="button" data-card-id="{esc(card_id)}">'
        f'<span class="card-type">{esc(card.get("typeLabel"))}</span>'
        f'<span class="card-status">{esc(card.get("status"))}</span>'
        f'<strong>{esc(card.get("title"))}</strong>'
        f'<span class="card-summary">{esc(card.get("summary"))}</span>'
        "</button>"
    )


def render_card_template(card: dict[str, Any]) -> str:
    card_id = safe_dom_id(card.get("cardId"))
    return f'<template id="detail-template-{esc(card_id)}">{render_card_detail_content(card)}</template>'


def render_stage_html(stage: dict[str, Any]) -> str:
    stage_id = str(stage.get("stageId") or "")
    cards = [card for card in as_list(stage.get("cards")) if isinstance(card, dict)]
    return (
        f'<section class="presentation-stage stage-{esc(stage_id)}">'
        f'<header class="stage-head"><h2>{esc(stage.get("title"))}</h2><p>{esc(stage.get("summary"))}</p></header>'
        f'<div class="stage-cards">{"".join(render_card_button(card) for card in cards)}</div>'
        "</section>"
    )


def render_flow_strip() -> str:
    labels = ["场景", "需求/趋势/视觉", "机会", "事实支撑/GAP", "动作"]
    parts: list[str] = []
    for idx, label in enumerate(labels):
        parts.append(f'<span class="flow-node">{esc(label)}</span>')
        if idx < len(labels) - 1:
            parts.append('<span class="flow-arrow">→</span>')
    return '<section class="canvas-map" aria-label="机会推理链路">' + "".join(parts) + "</section>"


def render_canvas_html(canvas: dict[str, Any]) -> str:
    stages = [stage for stage in as_list(canvas.get("presentationStages")) if isinstance(stage, dict)]
    all_stage_cards = [card for stage in stages for card in as_list(stage.get("cards")) if isinstance(card, dict)]
    stages_html = "".join(render_stage_html(stage) for stage in stages)
    templates = "".join(render_card_template(card) for card in all_stage_cards)
    edge_summary: dict[str, int] = {}
    for edge in as_list(canvas.get("visibleEdges")):
        if isinstance(edge, dict):
            label = str(edge.get("label") or "关联")
            edge_summary[label] = edge_summary.get(label, 0) + 1
    edge_badges = "".join(f"<span>{esc(label)} {count}</span>" for label, count in sorted(edge_summary.items()))
    return (
        '<article class="opportunity-canvas">'
        f'<header class="opportunity-head"><h1>{esc(canvas.get("title"))}</h1><p><b>一句话决策：</b>{esc(canvas.get("summary"))}</p>'
        f'<div class="edge-badges">{edge_badges}</div></header>'
        f"{render_flow_strip()}"
        f'<div class="stage-stack">{stages_html}</div>'
        '<section id="detail-panel" class="detail-panel" aria-live="polite">'
        '<p class="empty-detail">点击任意卡片查看完整详情。</p></section>'
        f'<div class="detail-templates">{templates}</div>'
        "</article>"
    )


def render_html(graph: dict[str, Any], view: dict[str, Any]) -> str:
    qe = graph.get("qualityEval") or {}
    css = (
        ":root{color-scheme:light;--ink:#172026;--muted:#65717c;--line:#d9e0e6;--soft:#f7f9fb;"
        "--panel:#fff;--accent:#2457c5}"
        "*{box-sizing:border-box}body{margin:0;font-family:-apple-system,BlinkMacSystemFont,'Segoe UI','PingFang SC','Microsoft YaHei',sans-serif;"
        "color:var(--ink);background:#f6f8fa;line-height:1.58}"
        "main{max-width:1440px;margin:0 auto;padding:28px 20px 64px}.page-head{border-bottom:1px solid var(--line);padding-bottom:16px;margin-bottom:24px}"
        ".page-head h1{font-size:28px;margin:0 0 8px}.page-head p{margin:0;color:var(--muted)}"
        ".opportunity-canvas{background:var(--panel);border:1px solid var(--line);border-radius:8px;padding:20px;margin:22px 0}"
        ".opportunity-head{border-bottom:1px solid var(--line);padding-bottom:14px;margin-bottom:16px}.opportunity-head h1{font-size:24px;margin:0 0 6px}.opportunity-head p{margin:0;color:#40505b}"
        ".edge-badges{display:flex;flex-wrap:wrap;gap:6px;margin-top:10px}.edge-badges span{border:1px solid var(--line);border-radius:999px;padding:2px 8px;font-size:12px;color:#34434e;background:#fbfcfd}"
        ".canvas-map{display:flex;align-items:center;gap:8px;overflow:auto;padding:10px 0 16px;border-bottom:1px solid var(--line);margin-bottom:16px}"
        ".flow-node{white-space:nowrap;border:1px solid #b8c7e6;background:#eef4ff;color:#173b84;border-radius:999px;padding:6px 12px;font-weight:700;font-size:13px}.flow-arrow{color:var(--muted);font-weight:700}"
        ".stage-stack{display:grid;gap:16px}.presentation-stage{border:1px solid var(--line);border-radius:8px;background:#fbfcfd;padding:14px}.stage-head{border:0;padding:0;margin:0 0 12px}.stage-head h2{font-size:18px;margin:0 0 4px}.stage-head p{margin:0;color:var(--muted);font-size:13px}.stage-cards{display:grid;grid-template-columns:repeat(auto-fit,minmax(230px,1fr));gap:10px}.stage-opportunity_center .stage-cards{grid-template-columns:minmax(280px,520px);justify-content:center}.stage-action_derivation .stage-cards{grid-template-columns:repeat(auto-fit,minmax(260px,1fr))}"
        ".canvas-card-button{appearance:none;text-align:left;border:1px solid var(--line);border-radius:8px;background:#fff;padding:12px;cursor:pointer;box-shadow:0 1px 0 rgba(22,32,38,.03);display:grid;gap:6px;color:var(--ink);font:inherit}.canvas-card-button:hover,.canvas-card-button.active{border-color:#94aee8;box-shadow:0 8px 20px rgba(36,87,197,.12)}.canvas-card-button strong{font-size:14px;line-height:1.35}.card-summary{font-size:13px;color:#34434e}.card-type{display:inline-block;font-size:11px;font-weight:700;color:var(--accent);margin-right:6px}.card-status{display:inline-block;width:max-content;font-size:11px;color:#3f4d57;background:#f0f3f6;border-radius:999px;padding:1px 6px}"
        ".detail-panel{margin-top:18px;border:1px solid #b8c7e6;border-radius:8px;background:#fff;padding:18px;min-height:220px}.empty-detail{color:var(--muted);margin:0}.detail-head{border-bottom:1px solid var(--line);padding-bottom:12px;margin-bottom:12px}.detail-head h2{font-size:24px;margin:8px 0 6px}.detail-head p{margin:0;color:#34434e}.card-details{display:grid;grid-template-columns:repeat(auto-fit,minmax(320px,1fr));gap:12px;background:#fff}"
        ".trace-graph{border:1px solid #bfd0ec;background:#f7fbff;border-radius:8px;padding:16px;margin:0 0 14px}.trace-graph h3{font-size:17px;margin:0 0 4px}.trace-caption{margin:0 0 12px;color:#4a5964;font-size:13px}.trace-steps{display:grid;grid-template-columns:repeat(auto-fit,minmax(260px,1fr));gap:10px;margin:0;padding:0;list-style:none}.trace-step{position:relative;display:grid;grid-template-columns:30px minmax(0,1fr);gap:9px;border:1px solid #d2def3;background:#fff;border-radius:8px;padding:10px}.trace-step-index{display:grid;place-items:center;width:26px;height:26px;border-radius:999px;background:#2457c5;color:#fff;font-size:12px;font-weight:700}.trace-step b{display:block;font-size:13px;color:#173b84;margin-bottom:3px}.trace-step p{margin:0;font-size:13px;color:#263640;line-height:1.5}"
        ".detail-section{border:1px solid var(--line);border-radius:8px;background:#fbfcfd;padding:12px}.detail-section h4{font-size:14px;margin:0 0 8px}.detail-section dl{display:grid;grid-template-columns:120px 1fr;gap:7px 10px;margin:0}.detail-section dt{font-size:13px;font-weight:700;color:#3f4d57}.detail-section dd{font-size:13px;margin:0;color:#27343d}.detail-section ul{margin:0;padding-left:18px}.detail-section li{font-size:13px;margin:4px 0}"
        "pre{white-space:pre-wrap;overflow:auto;font-size:11px;background:#f2f4f7;border-radius:6px;padding:8px}"
        ".detail-templates{display:none}@media(max-width:900px){.canvas-map{flex-wrap:wrap}.flow-arrow{display:none}.card-details{grid-template-columns:1fr}.detail-section dl{grid-template-columns:1fr}}"
    )
    body = (
        f'<header class="page-head"><h1>机会洞察画布 — {esc(graph.get("taskId") or "")}</h1>'
        f"<p>schemaVersion {graph.get('schemaVersion')} · "
        f"nodes {len(graph.get('nodes') or [])} · edges {len(graph.get('edges') or [])} · "
        f"contract {'pass' if qe.get('overallPass') else 'fail'}</p></header>"
    )
    canvases = "".join(
        render_canvas_html(canvas)
        for canvas in as_list(view.get("opportunityCanvases"))
        if isinstance(canvas, dict)
    )
    script = (
        "<script>"
        "document.querySelectorAll('.opportunity-canvas').forEach(function(canvas){"
        "var panel=canvas.querySelector('#detail-panel');"
        "canvas.querySelectorAll('.canvas-card-button').forEach(function(btn){"
        "btn.addEventListener('click',function(){"
        "canvas.querySelectorAll('.canvas-card-button').forEach(function(x){x.classList.remove('active')});"
        "btn.classList.add('active');"
        "var id=(btn.getAttribute('data-card-id')||'').replace(/[^A-Za-z0-9_-]+/g,'_');"
        "var tpl=canvas.querySelector('#detail-template-'+id);"
        "if(tpl&&panel){panel.innerHTML=tpl.innerHTML;panel.scrollIntoView({behavior:'smooth',block:'nearest'});}"
        "});"
        "});"
        "});"
        "</script>"
    )
    return (
        "<!doctype html><html lang='zh-CN'><head><meta charset='utf-8'>"
        "<meta name='viewport' content='width=device-width, initial-scale=1'>"
        f"<title>机会洞察画布</title><style>{css}</style></head><body><main>{body}{canvases}</main>{script}</body></html>"
    )


# --- main --------------------------------------------------------------------

def parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser()
    p.add_argument("--artifact-root", required=True)
    return p.parse_args()


def main() -> None:
    args = parse_args()
    root = Path(args.artifact_root)

    card_report_path = root / "opportunity" / "reasoning_card_report.json"
    if not card_report_path.exists():
        print(f"FAIL  upstream missing: {card_report_path}; run opportunity-reasoning-report first", file=sys.stderr)
        sys.exit(2)
    card_report = load_json(card_report_path)

    source_artifacts = collect_source_artifacts(root)
    graph = build_graph(card_report, source_artifacts)
    graph["qualityEval"] = derive_quality_eval(graph)

    out_dir = root / "opportunity"
    write_json(out_dir / "reasoning_canvas_graph.json", graph)
    print(f"OK  wrote {out_dir / 'reasoning_canvas_graph.json'}")

    render_map = load_render_map()
    view = build_canvas_view(graph, card_report, render_map)
    write_json(out_dir / "reasoning_canvas_view.json", view)
    print(f"OK  wrote {out_dir / 'reasoning_canvas_view.json'}")

    chains = as_list(card_report.get("opportunityChains"))
    expression_paths = collect_expression_active_paths(root)
    md = render_markdown(graph, chains, expression_paths, render_map)
    write_text(out_dir / "reasoning_canvas_report.md", md)
    print(f"OK  wrote {out_dir / 'reasoning_canvas_report.md'}")

    html = render_html(graph, view)
    write_text(out_dir / "reasoning_canvas_report.html", html)
    print(f"OK  wrote {out_dir / 'reasoning_canvas_report.html'}")


if __name__ == "__main__":
    main()
