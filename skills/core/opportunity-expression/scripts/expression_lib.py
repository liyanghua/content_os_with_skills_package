"""opportunity-expression library — central resolver + deterministic prompt assembly.

Reads per-skill brief (execution/<skillId>_brief.json) plus the canonical
upstream artifacts, then for every ptr-shaped node ({sourceField, sourceRef})
in `slice` resolves the value against the right upstream document. Emits
expression/<skillId>_expression.json keyed by handoff status.

The library does NOT call any LLM. It only:
  1. resolves pointers → real values (resolvedSlots, structurally equivalent
     to slice but with each ptr augmented by `value` + `resolveStatus`)
  2. records per-ptr trace entries
  3. assembles a deterministic prompt (system+user) from
     templates/prompt_templates.json
"""

from __future__ import annotations

import json
import re
import string
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable

# ---------------------------------------------------------------------------
# Skill registry — must align with execution_brief_lib.SKILL_REGISTRY.
# ---------------------------------------------------------------------------

SKILL_REGISTRY: dict[str, dict[str, Any]] = {
    "title-optimizer":         {"scope": "scenario",    "stage": "both"},
    "main-image-spec":         {"scope": "scenario",    "stage": "shelf"},
    "detail-page-builder":     {"scope": "scenario",    "stage": "shelf"},
    "video-storyboard":        {"scope": "scenario",    "stage": "both"},
    "content-script":          {"scope": "scenario",    "stage": "content"},
    "link-fission-planner":    {"scope": "opportunity", "stage": "shelf"},
    "new-product-validation":  {"scope": "opportunity", "stage": "both"},
}

ALL_SKILL_IDS: tuple[str, ...] = tuple(SKILL_REGISTRY.keys())


# ---------------------------------------------------------------------------
# IO helpers
# ---------------------------------------------------------------------------


def load_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def write_json(path: Path, data: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def write_text(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


# ---------------------------------------------------------------------------
# Upstream document loaders — every loader returns (doc, index-by-id) so the
# resolver can do O(1) lookups by sourceRef.
# ---------------------------------------------------------------------------


def _index_by(items: list[dict[str, Any]], key: str) -> dict[str, dict[str, Any]]:
    return {str(item[key]): item for item in items if isinstance(item, dict) and key in item}


def load_upstream(artifact_root: Path) -> dict[str, Any]:
    """Load every canonical upstream document the resolver may need.

    Missing documents are reported as None; the resolver degrades gracefully
    (the corresponding ptr resolves to status=ref_unknown).
    """
    paths = {
        "demand_signals":               artifact_root / "reasoning"  / "demand_signals.json",
        "visual_hypotheses":            artifact_root / "reasoning"  / "visual_hypotheses.json",
        "shelf_fit_report":             artifact_root / "reasoning"  / "shelf_fit_report.json",
        "candidate_opportunity_cards":  artifact_root / "insight"    / "candidate_opportunity_cards.json",
        "resolved_parameter_pack":      artifact_root / "strategy"   / "resolved_parameter_pack.json",
    }

    docs: dict[str, dict[str, Any] | None] = {}
    for key, p in paths.items():
        docs[key] = load_json(p) if p.exists() else None

    indices: dict[str, dict[str, dict[str, Any]]] = {}

    if docs["demand_signals"]:
        indices["demand_signals"] = _index_by(
            docs["demand_signals"].get("demandSignals") or [], "signalId"
        )
    else:
        indices["demand_signals"] = {}

    if docs["visual_hypotheses"]:
        indices["visual_hypotheses"] = _index_by(
            docs["visual_hypotheses"].get("visualPromises") or [], "promiseId"
        )
    else:
        indices["visual_hypotheses"] = {}

    if docs["shelf_fit_report"]:
        indices["shelf_fit_report"] = _index_by(
            docs["shelf_fit_report"].get("shelfFitSignals") or [], "signalId"
        )
    else:
        indices["shelf_fit_report"] = {}

    if docs["candidate_opportunity_cards"]:
        indices["candidate_opportunity_cards"] = _index_by(
            docs["candidate_opportunity_cards"].get("candidateOpportunityCards") or [],
            "opportunityId",
        )
    else:
        indices["candidate_opportunity_cards"] = {}

    if docs["resolved_parameter_pack"]:
        policy = (docs["resolved_parameter_pack"].get("clientOpportunityPolicy") or {})
        indices["client_opportunity_policy"] = _index_by(
            policy.get("policyRules") or [], "ruleId"
        )
        indices["client_opportunity_policy_root"] = {"_root": policy}
    else:
        indices["client_opportunity_policy"] = {}
        indices["client_opportunity_policy_root"] = {}

    return {"docs": docs, "indices": indices, "paths": {k: str(v) for k, v in paths.items()}}


# ---------------------------------------------------------------------------
# Resolver — accepts a sourceField path and a sourceRef and returns a value
# plus a status label.
# ---------------------------------------------------------------------------


PTR_STATUS_OK              = "ok"
PTR_STATUS_REF_UNKNOWN     = "ref_unknown"
PTR_STATUS_FIELD_UNRESOLVED = "field_unresolved"
PTR_STATUS_PTR_EMPTY       = "ptr_empty"


def _walk(obj: Any, path: list[str]) -> tuple[bool, Any]:
    """Walk a dotted path with [index] segments. Returns (found, value)."""
    cur = obj
    for seg in path:
        if cur is None:
            return False, None
        # allow list[index] notation
        if seg.endswith("]") and "[" in seg:
            name, idx_part = seg.split("[", 1)
            idx = idx_part.rstrip("]")
            if name:
                if isinstance(cur, dict) and name in cur:
                    cur = cur[name]
                else:
                    return False, None
            if isinstance(cur, list):
                try:
                    cur = cur[int(idx)]
                except (ValueError, IndexError):
                    return False, None
            elif isinstance(cur, dict) and idx in cur:
                cur = cur[idx]
            else:
                return False, None
        else:
            if isinstance(cur, dict) and seg in cur:
                cur = cur[seg]
            else:
                return False, None
    return True, cur


def _resolve_one(source_field: str, source_ref: str | None, ctx: dict[str, Any]) -> dict[str, Any]:
    """Resolve a single (sourceField, sourceRef) pair against ctx['indices']."""
    if not source_field:
        return {"value": None, "resolveStatus": PTR_STATUS_PTR_EMPTY,
                "resolvedFrom": None, "resolvedKey": None}

    parts = source_field.split(".")
    bucket = parts[0]
    rest = parts[1:]
    indices = ctx["indices"]
    paths = ctx["paths"]

    # opportunity-level / signal-keyed buckets
    if bucket in ("demand_signals", "visual_hypotheses", "shelf_fit_report",
                  "candidate_opportunity_cards"):
        idx = indices.get(bucket) or {}
        if not idx:
            return {"value": None, "resolveStatus": PTR_STATUS_REF_UNKNOWN,
                    "resolvedFrom": paths.get(bucket), "resolvedKey": None}
        if source_ref is None or str(source_ref) not in idx:
            return {"value": None, "resolveStatus": PTR_STATUS_REF_UNKNOWN,
                    "resolvedFrom": paths.get(bucket), "resolvedKey": source_ref}
        record = idx[str(source_ref)]
        if not rest:
            return {"value": record, "resolveStatus": PTR_STATUS_OK,
                    "resolvedFrom": paths.get(bucket), "resolvedKey": source_ref}
        found, value = _walk(record, rest)
        return {
            "value": value if found else None,
            "resolveStatus": PTR_STATUS_OK if found else PTR_STATUS_FIELD_UNRESOLVED,
            "resolvedFrom": paths.get(bucket),
            "resolvedKey": source_ref,
        }

    # client_opportunity_policy.<ruleId>.<sub-path>  OR  client_opportunity_policy.<root-field>...
    if bucket == "client_opportunity_policy":
        # Try ruleId first.
        if rest:
            rule_id = rest[0]
            sub = rest[1:]
            rules = indices.get("client_opportunity_policy") or {}
            if rule_id in rules:
                record = rules[rule_id]
                if not sub:
                    return {"value": record, "resolveStatus": PTR_STATUS_OK,
                            "resolvedFrom": paths.get("resolved_parameter_pack"),
                            "resolvedKey": rule_id}
                found, value = _walk(record, sub)
                return {
                    "value": value if found else None,
                    "resolveStatus": PTR_STATUS_OK if found else PTR_STATUS_FIELD_UNRESOLVED,
                    "resolvedFrom": paths.get("resolved_parameter_pack"),
                    "resolvedKey": rule_id,
                }
            # fall back: walk the policy root
            root = (indices.get("client_opportunity_policy_root") or {}).get("_root")
            if root is not None:
                found, value = _walk(root, rest)
                if found:
                    return {"value": value, "resolveStatus": PTR_STATUS_OK,
                            "resolvedFrom": paths.get("resolved_parameter_pack"),
                            "resolvedKey": None}
        return {"value": None, "resolveStatus": PTR_STATUS_FIELD_UNRESOLVED,
                "resolvedFrom": paths.get("resolved_parameter_pack"),
                "resolvedKey": source_ref}

    return {"value": None, "resolveStatus": PTR_STATUS_REF_UNKNOWN,
            "resolvedFrom": None, "resolvedKey": source_ref}


def resolve_ptr(ptr: dict[str, Any], ctx: dict[str, Any]) -> dict[str, Any]:
    """Resolve a ptr node. Supports both `sourceRef` (single) and `sourceRefs`
    (list, used by detailPageBlocks contentPtr). When sourceField contains
    ` + `, each segment is resolved against the matching sourceRefs[i] and
    the resulting `value` is a list of partial values."""
    source_field = ptr.get("sourceField") or ""
    out: dict[str, Any] = dict(ptr)  # shallow copy preserves auxiliary keys (pattern, etc.)

    if " + " in source_field:
        segments = [s.strip() for s in source_field.split("+")]
        refs_raw = ptr.get("sourceRefs") or ([ptr.get("sourceRef")] * len(segments))
        refs = list(refs_raw) + [None] * (len(segments) - len(refs_raw))
        partials = [_resolve_one(seg, refs[i], ctx) for i, seg in enumerate(segments)]
        out["value"] = [p["value"] for p in partials]
        statuses = {p["resolveStatus"] for p in partials}
        out["resolveStatus"] = (
            PTR_STATUS_OK if statuses == {PTR_STATUS_OK}
            else PTR_STATUS_FIELD_UNRESOLVED if PTR_STATUS_OK in statuses
            else next(iter(statuses))
        )
        out["resolvedSegments"] = partials
        return out

    refs = ptr.get("sourceRefs")
    source_ref = refs[0] if isinstance(refs, list) and refs else ptr.get("sourceRef")
    res = _resolve_one(source_field, source_ref, ctx)
    out.update(res)
    return out


def is_ptr(node: Any) -> bool:
    return (
        isinstance(node, dict)
        and "sourceField" in node
        and ("sourceRef" in node or "sourceRefs" in node)
    )


def walk_resolve(node: Any, ctx: dict[str, Any], trace: list[dict[str, Any]]) -> Any:
    """Recursively walk slice; replace every ptr node with its resolved
    augmentation. Each ptr produces one trace entry."""
    if is_ptr(node):
        resolved = resolve_ptr(node, ctx)
        trace.append({
            "sourceField":   resolved.get("sourceField"),
            "sourceRef":     resolved.get("sourceRef"),
            "sourceRefs":    resolved.get("sourceRefs"),
            "resolveStatus": resolved.get("resolveStatus"),
            "resolvedFrom":  resolved.get("resolvedFrom"),
            "resolvedKey":   resolved.get("resolvedKey"),
        })
        return resolved
    if isinstance(node, dict):
        return {k: walk_resolve(v, ctx, trace) for k, v in node.items()}
    if isinstance(node, list):
        return [walk_resolve(x, ctx, trace) for x in node]
    return node


# ---------------------------------------------------------------------------
# Prompt assembly
# ---------------------------------------------------------------------------


class _SafeDict(dict[str, Any]):
    def __missing__(self, key: str) -> str:
        return ""


class _DotKeyFormatter(string.Formatter):
    """str.Formatter that treats `a.b.c` in `{a.b.c}` as a single dict key
    instead of doing attribute / item access. This lets prompt templates
    use the dotted slot path verbatim."""

    def get_field(self, field_name: str, args: tuple[Any, ...],
                  kwargs: dict[str, Any]) -> tuple[Any, str]:
        mapping = args[0] if args else (kwargs or {})
        try:
            return mapping[field_name], field_name
        except (KeyError, TypeError):
            return "", field_name


def _to_compact_json(value: Any) -> str:
    if value is None:
        return ""
    if isinstance(value, (str, int, float, bool)):
        return str(value)
    return json.dumps(value, ensure_ascii=False, sort_keys=True)


def _flatten_for_prompt(resolved_slots: dict[str, Any]) -> dict[str, str]:
    """Flatten resolvedSlots into placeholder keys consumable by str.format_map.
    Each leaf ptr emits `<name>` (compact json/string) and `<name>_status`."""
    out: dict[str, str] = {}

    def walk(prefix: str, node: Any) -> None:
        if is_ptr(node):
            out[prefix] = _to_compact_json(node.get("value"))
            out[prefix + "_status"] = str(node.get("resolveStatus") or "")
            return
        if isinstance(node, dict):
            for k, v in node.items():
                key = f"{prefix}.{k}" if prefix else k
                walk(key, v)
        elif isinstance(node, list):
            out[prefix] = _to_compact_json(node)
        else:
            out[prefix] = _to_compact_json(node)

    walk("", resolved_slots)
    return out


_FORMATTER = _DotKeyFormatter()
_PLACEHOLDER_RE = re.compile(r"\{([^{}:!]+)(?:[!:][^{}]*)?\}")


def _line_placeholders(line: str) -> list[str]:
    return _PLACEHOLDER_RE.findall(line)


def _render_template_skip_empty(tpl: str, flat: _SafeDict) -> str:
    """Render a multi-line template, skipping any line whose placeholders all
    resolve to empty/whitespace. Lines with no placeholders pass through.
    """
    out_lines: list[str] = []
    for raw_line in tpl.split("\n"):
        names = _line_placeholders(raw_line)
        if names:
            non_empty = False
            for name in names:
                value = flat.get(name)
                if value is None:
                    continue
                if isinstance(value, str) and value.strip() == "":
                    continue
                non_empty = True
                break
            if not non_empty:
                continue
        out_lines.append(_FORMATTER.vformat(raw_line, (flat,), {}))
    return "\n".join(out_lines)


def assemble_prompt(skill_id: str, resolved_slots: dict[str, Any],
                    templates: dict[str, Any]) -> dict[str, str]:
    tpl = templates.get(skill_id) or {}
    flat = _SafeDict(_flatten_for_prompt(resolved_slots))
    flat["__skillId__"] = skill_id
    sys_tpl = tpl.get("system") or ""
    usr_tpl = tpl.get("user") or ""
    return {
        "system": _render_template_skip_empty(sys_tpl, flat),
        "user":   _render_template_skip_empty(usr_tpl, flat),
    }


# ---------------------------------------------------------------------------
# Build
# ---------------------------------------------------------------------------


def detect_default_templates_path(script_dir: Path) -> Path:
    return script_dir.parent / "templates" / "prompt_templates.json"


def build_expression(skill_id: str, artifact_root: Path,
                     templates_path: Path) -> dict[str, Any]:
    if skill_id not in SKILL_REGISTRY:
        raise ValueError(f"unknown skillId: {skill_id}")
    spec = SKILL_REGISTRY[skill_id]

    brief_path = artifact_root / "execution" / f"{skill_id}_brief.json"
    if not brief_path.exists():
        raise FileNotFoundError(f"missing brief: {brief_path}")

    brief = load_json(brief_path)
    upstream = load_upstream(artifact_root)
    templates = load_json(templates_path) if templates_path.exists() else {}

    items_out: list[dict[str, Any]] = []
    ptr_total = ptr_ok = ptr_field_unresolved = ptr_ref_unknown = ptr_empty = 0
    ready = blocked = skipped = 0

    for entry in brief.get("items") or []:
        status = entry.get("status")
        slice_in = entry.get("slice") or {}
        ptr_trace: list[dict[str, Any]] = []
        resolved_slots: dict[str, Any] = {}
        draft_prompt: dict[str, str] = {"system": "", "user": ""}
        downgraded_reasons: list[str] = []

        if status == "ready":
            resolved_slots = walk_resolve(slice_in, upstream, ptr_trace)
            for t in ptr_trace:
                ptr_total += 1
                st = t.get("resolveStatus")
                if   st == PTR_STATUS_OK:               ptr_ok += 1
                elif st == PTR_STATUS_FIELD_UNRESOLVED: ptr_field_unresolved += 1
                elif st == PTR_STATUS_REF_UNKNOWN:      ptr_ref_unknown += 1
                else:                                   ptr_empty += 1

            critical = [t for t in ptr_trace if t.get("resolveStatus") != PTR_STATUS_PTR_EMPTY]
            critical_ok = [t for t in critical if t.get("resolveStatus") == PTR_STATUS_OK]
            if critical and not critical_ok:
                unresolved_fields = sorted({str(t.get("sourceField")) for t in critical})
                downgraded_reasons.append(
                    "expression slots unresolved: " + ", ".join(unresolved_fields[:6])
                )
                status = "blocked"

            if status == "ready":
                draft_prompt = assemble_prompt(skill_id, resolved_slots, templates)

        items_out.append({
            "handoffId":       entry.get("handoffId"),
            "opportunityId":   entry.get("opportunityId"),
            "blueprintId":     entry.get("blueprintId"),
            "scenarioId":      entry.get("scenarioId"),
            "scenarioRef":     entry.get("scenarioRef"),
            "stage":           entry.get("stage"),
            "priorityHint":    entry.get("priorityHint"),
            "status":          status,
            "blockedReasons":  (entry.get("blockedReasons") or []) + downgraded_reasons,
            "resolvedSlots":   resolved_slots,
            "draftPrompt":     draft_prompt,
            "ptrTrace":        ptr_trace,
            # P5-3: 透传 slotPlan ref + activePathSummary
            "targetItemRef":          entry.get("targetItemRef"),
            "mainImageSlotPlanRef":   entry.get("mainImageSlotPlanRef"),
            "detailPageSlotPlanRef":  entry.get("detailPageSlotPlanRef"),
            "activePathSummary":      entry.get("activePathSummary"),
        })

        if   status == "ready":   ready   += 1
        elif status == "blocked": blocked += 1
        elif status == "skipped": skipped += 1

    slice_order = [
        s.get("opportunityId")
        for s in (brief.get("opportunitySlices") or [])
        if isinstance(s, dict) and s.get("opportunityId")
    ]
    if not slice_order:
        seen_oids: set[str] = set()
        for item in items_out:
            oid = item.get("opportunityId")
            if isinstance(oid, str) and oid and oid not in seen_oids:
                seen_oids.add(oid)
                slice_order.append(oid)

    opportunity_slices: list[dict[str, Any]] = []
    for oid in slice_order:
        slice_items = [item for item in items_out if item.get("opportunityId") == oid]
        slice_ready = sum(1 for item in slice_items if item.get("status") == "ready")
        slice_blocked = sum(1 for item in slice_items if item.get("status") == "blocked")
        slice_skipped = sum(1 for item in slice_items if item.get("status") == "skipped")
        opportunity_slices.append({
            "opportunityId": oid,
            "stats": {
                "ready": slice_ready,
                "blocked": slice_blocked,
                "skipped": slice_skipped,
                "total": len(slice_items),
            },
            "items": slice_items,
        })

    return {
        "taskId":          brief.get("taskId", ""),
        "skillName":       skill_id,
        "skillScope":      spec["scope"],
        "executionStage":  spec["stage"],
        "createdAt":       now_iso(),
        "sourceRefs": {
            "briefRef":             str(brief_path),
            "blueprintRef":         (brief.get("sourceRefs") or {}).get("blueprintRef"),
            "actionPlanRef":        (brief.get("sourceRefs") or {}).get("actionPlanRef"),
            "demandSignalsRef":     upstream["paths"]["demand_signals"],
            "visualHypothesesRef":  upstream["paths"]["visual_hypotheses"],
            "shelfFitRef":          upstream["paths"]["shelf_fit_report"],
            "candidateCardRef":     upstream["paths"]["candidate_opportunity_cards"],
            "resolvedPackRef":      upstream["paths"]["resolved_parameter_pack"],
            "templatesRef":         str(templates_path),
        },
        "stats": {
            "ready": ready, "blocked": blocked, "skipped": skipped, "total": len(items_out),
            "ptrTotal": ptr_total,
            "ptrResolved": ptr_ok,
            "ptrFieldUnresolved": ptr_field_unresolved,
            "ptrRefUnknown": ptr_ref_unknown,
            "ptrEmpty": ptr_empty,
        },
        "opportunitySlices": opportunity_slices,
        "items": items_out,
    }


_SKILL_LABELS = {
    "title-optimizer": "标题与首屏文案",
    "main-image-spec": "主图方案",
    "detail-page-builder": "详情页模块",
    "video-storyboard": "短视频分镜",
    "content-script": "内容脚本",
    "link-fission-planner": "链接分流方案",
    "new-product-validation": "新品验证方案",
}

_SLOT_LABELS = {
    "hero_proof": "首屏证明图",
    "before_after": "佩戴前后对比",
    "scene_use": "真实使用场景",
    "material_macro": "材质细节",
    "material_structure": "材质结构说明",
    "size_compatibility": "尺寸适配",
    "social_proof_review": "评价证明",
    "selling_proof": "首屏卖点证明",
    "objection_answer": "顾虑回答",
    "review_proof": "评价证明",
    "ops_promise": "服务承诺",
}


def _status_label(status: Any) -> str:
    return {"ready": "可执行", "blocked": "需补证据", "skipped": "暂不执行"}.get(str(status), str(status or "待确认"))


def _ptr_status_counts(items: list[dict[str, Any]]) -> dict[str, int]:
    counts = {"ok": 0, "field_unresolved": 0, "ref_unknown": 0, "ptr_empty": 0}
    for item in items:
        for trace in item.get("ptrTrace") or []:
            status = trace.get("resolveStatus")
            if status == PTR_STATUS_OK:
                counts["ok"] += 1
            elif status == PTR_STATUS_FIELD_UNRESOLVED:
                counts["field_unresolved"] += 1
            elif status == PTR_STATUS_REF_UNKNOWN:
                counts["ref_unknown"] += 1
            else:
                counts["ptr_empty"] += 1
    return counts


def _business_metric(skill_id: str) -> str:
    return {
        "title-optimizer": "看搜索点击率、商品访客、咨询转化和关键词进入率。",
        "main-image-spec": "先看证明素材完成度，再看主图点击率、收藏加购和咨询转化。",
        "detail-page-builder": "看详情页停留、咨询问题减少、加购率和评价证明点击。",
        "video-storyboard": "看完播率、互动率、收藏加购和进店点击。",
        "content-script": "看互动率、收藏率、评论购买意向和进店点击。",
        "link-fission-planner": "看不同链接的人群点击、咨询、加购和成交差异。",
        "new-product-validation": "看小样或新 SKU 点击、咨询、收藏加购和预售反馈。",
    }.get(skill_id, "看点击、咨询、收藏、加购、成交和素材完成度。")


def _business_chain(text: Any) -> str:
    value = str(text or "").strip()
    value = re.sub(r"\s+(?:ds|ts|vp|sf)_\d+\b", "", value)
    value = re.sub(r"\bopportunity_\d+\b", "", value)
    value = re.sub(r"#\d{6,}", "", value)
    value = re.sub(r"\s{2,}", " ", value)
    return value


def _blueprint_scenario(doc: dict[str, Any], item: dict[str, Any]) -> dict[str, Any]:
    blueprint_ref = (doc.get("sourceRefs") or {}).get("blueprintRef")
    if not blueprint_ref:
        return {}
    try:
        blueprint_doc = load_json(Path(str(blueprint_ref)))
    except (OSError, json.JSONDecodeError):
        return {}

    blueprint_id = item.get("blueprintId")
    scenario_id = item.get("scenarioId")
    for blueprint in blueprint_doc.get("blueprints") or []:
        if blueprint_id and blueprint.get("blueprintId") != blueprint_id:
            continue
        for scenario in blueprint.get("scenarios") or []:
            if scenario.get("scenarioId") == scenario_id:
                return scenario
    return {}


def _slot_plan_slots(doc: dict[str, Any], item: dict[str, Any], plan_key: str) -> list[dict[str, Any]]:
    scenario = _blueprint_scenario(doc, item)
    plan = scenario.get(plan_key) if isinstance(scenario, dict) else None
    slots = (plan or {}).get("slots") if isinstance(plan, dict) else None
    return [slot for slot in (slots or []) if isinstance(slot, dict)]


def _slot_label(value: Any) -> str:
    key = str(value or "").strip()
    return _SLOT_LABELS.get(key, key or "待定模块")


def _append_slot_plan_summary(
    lines: list[str],
    doc: dict[str, Any],
    heading: str,
    items: list[dict[str, Any]],
    slots_key: str,
    fallback_plan_key: str,
    label_key: str,
) -> None:
    lines.append(heading)
    all_slots: list[dict[str, Any]] = []
    for item in items:
        slots_data = item.get("resolvedSlots", {}).get(slots_key, {}).get("slots", [])
        if not slots_data:
            slots_data = _slot_plan_slots(doc, item, fallback_plan_key)
        all_slots.extend(slot for slot in slots_data if isinstance(slot, dict))
    if not all_slots:
        lines.append("- 暂无可展示的槽位规划；详细反查请看同名 JSON。")
        lines.append("")
        return
    labels: list[str] = []
    seen: set[str] = set()
    evidence_count = 0
    gap_count = 0
    for slot in all_slots:
        label = _slot_label(slot.get(label_key))
        if label not in seen:
            seen.add(label)
            labels.append(label)
        if slot.get("evidenceRefs"):
            evidence_count += 1
        if slot.get("gapRefs"):
            gap_count += 1
    sequence = " → ".join(labels[:8])
    if len(labels) > 8:
        sequence += f" → 另有 {len(labels) - 8} 项"
    lines.append(
        f"- 共 {len(all_slots)} 个位置；建议顺序：{sequence or '待定'}；"
        f"已有证明 {evidence_count} 项，需补证据 {gap_count} 项。详细反查请看同名 JSON。"
    )
    lines.append("")


def render_expression_md(doc: dict[str, Any]) -> str:
    skill_id = str(doc.get("skillName") or "")
    skill_label = _SKILL_LABELS.get(skill_id, skill_id)
    lines: list[str] = [
        f"# {skill_label}表达摘要",
        "",
        f"生成时间：{doc.get('createdAt')}",
        f"执行阶段：{doc.get('executionStage')}",
        "",
    ]

    for opportunity_slice in doc.get("opportunitySlices") or []:
        if not isinstance(opportunity_slice, dict):
            continue
        oid = opportunity_slice.get("opportunityId")
        items = [item for item in (opportunity_slice.get("items") or []) if isinstance(item, dict)]
        stats = opportunity_slice.get("stats") or {}
        counts = _ptr_status_counts(items)
        blocked_reasons = [
            reason
            for item in items
            if item.get("status") == "blocked"
            for reason in (item.get("blockedReasons") or [])
        ]
        status_text = "暂时做不了，需先补证据" if blocked_reasons else "可以开干"
        first_path = next((item.get("activePathSummary") for item in items if item.get("activePathSummary")), "")
        why_text = _business_chain(first_path) or f"围绕当前机会生成「{skill_label}」执行输入。"
        first_blocker = blocked_reasons[0] if blocked_reasons else "无需先补关键证据，进入短周期验证。"

        lines.append(f"## 机会 {oid}")
        lines.append("")
        lines.append("### 业务摘要")
        lines.append(f"- 为什么做：{why_text}")
        lines.append(f"- 当前状态：{status_text}")
        lines.append(f"- 先补什么：{first_blocker}")
        lines.append(f"- 做完看什么：{_business_metric(skill_id)}")
        lines.append("- 详细反查请看同名 JSON。")
        lines.append("")
        if not items:
            lines.append("### 动作目标")
            lines.append(f"- 当前机会没有「{skill_label}」动作项；详细反查请看同名 JSON。")
            lines.append("")
            continue
        lines.append("### 动作目标")
        lines.append(
            f"- 为这张机会卡生成「{skill_label}」执行输入；"
            f"可执行 {stats.get('ready', 0)} 项，需补证据 {stats.get('blocked', 0)} 项。"
        )
        lines.append("")
        lines.append("### 使用的证据")
        lines.append(
            f"- 已解析证据槽 {counts['ok']} 个；未解析字段 {counts['field_unresolved']} 个；"
            f"未知引用 {counts['ref_unknown']} 个。"
        )
        lines.append("- 详细反查请看同名 JSON。")
        lines.append("")
        lines.append("### 关键约束")
        priorities = sorted({str(item.get("priorityHint")) for item in items if item.get("priorityHint")})
        stages = sorted({str(item.get("stage")) for item in items if item.get("stage")})
        lines.append(f"- 优先级：{', '.join(priorities) if priorities else '待确认'}")
        lines.append(f"- 适用场景：{', '.join(stages) if stages else '待确认'}")
        lines.append("")
        
        # P5-4: 对 main-image-spec / detail-page-builder 渲染 slot 列表
        if skill_id == "main-image-spec":
            _append_slot_plan_summary(
                lines,
                doc,
                "### 主图槽位规划",
                items,
                "mainImageSlotPlan",
                "mainImageSlotPlan",
                "slotPurpose",
            )
        
        elif skill_id == "detail-page-builder":
            _append_slot_plan_summary(
                lines,
                doc,
                "### 详情页槽位规划",
                items,
                "detailPageSlotPlan",
                "detailPageSlotPlan",
                "blockType",
            )
        
        lines.append("### 阻断原因")
        if blocked_reasons:
            for reason in blocked_reasons[:8]:
                lines.append(f"- {reason}")
            if len(blocked_reasons) > 8:
                lines.append(f"- 另有 {len(blocked_reasons) - 8} 条阻断原因，详见 JSON。")
        else:
            lines.append("- 无阻断。")
        lines.append("")
        
    return "\n".join(lines).rstrip() + "\n"


def write_expression(skill_id: str, artifact_root: Path,
                     templates_path: Path) -> Path:
    doc = build_expression(skill_id, artifact_root, templates_path)
    out = artifact_root / "expression" / f"{skill_id}_expression.json"
    write_json(out, doc)
    write_text(artifact_root / "expression" / f"{skill_id}_expression.md", render_expression_md(doc))
    return out


# ---------------------------------------------------------------------------
# Validate
# ---------------------------------------------------------------------------


def validate_expression(skill_id: str, artifact_root: Path,
                        strict: bool = False) -> tuple[bool, list[str], list[str]]:
    if skill_id not in SKILL_REGISTRY:
        return False, [f"unknown skillId: {skill_id}"], []
    spec = SKILL_REGISTRY[skill_id]

    expr_path = artifact_root / "expression" / f"{skill_id}_expression.json"
    if not expr_path.exists():
        return False, [f"missing expression: {expr_path}"], []
    doc = load_json(expr_path)

    issues: list[str] = []
    warnings: list[str] = []

    for key in ("taskId", "skillName", "skillScope", "executionStage",
                "createdAt", "sourceRefs", "stats", "items", "opportunitySlices"):
        if key not in doc:
            issues.append(f"missing top-level key: {key}")

    if doc.get("skillName") != skill_id:
        issues.append(f"skillName mismatch: declared={doc.get('skillName')} expected={skill_id}")
    if doc.get("skillScope") != spec["scope"]:
        issues.append(f"skillScope mismatch: declared={doc.get('skillScope')} expected={spec['scope']}")

    seen: set[str] = set()
    ready = blocked = skipped = 0

    for item in doc.get("items") or []:
        hid = item.get("handoffId")
        if not hid:
            issues.append("item missing handoffId")
            continue
        if hid in seen:
            issues.append(f"duplicate handoffId: {hid}")
        seen.add(hid)

        st = item.get("status")
        if   st == "ready":   ready   += 1
        elif st == "blocked": blocked += 1
        elif st == "skipped": skipped += 1
        else:                 issues.append(f"[{hid}] invalid status: {st}")

        if st == "ready":
            if not item.get("resolvedSlots"):
                issues.append(f"[{hid}] ready item has empty resolvedSlots")
            dp = item.get("draftPrompt") or {}
            if not dp.get("system") and not dp.get("user"):
                warnings.append(f"[{hid}] ready item has empty draftPrompt (template missing?)")
        elif st == "blocked":
            if not item.get("blockedReasons"):
                issues.append(f"[{hid}] blocked item has empty blockedReasons")

    stats = doc.get("stats") or {}
    if stats.get("ready")   != ready:   issues.append(f"stats.ready mismatch: {stats.get('ready')}!={ready}")
    if stats.get("blocked") != blocked: issues.append(f"stats.blocked mismatch: {stats.get('blocked')}!={blocked}")
    if stats.get("skipped") != skipped: issues.append(f"stats.skipped mismatch: {stats.get('skipped')}!={skipped}")

    slices = doc.get("opportunitySlices")
    if not isinstance(slices, list):
        issues.append("opportunitySlices must be a list")
    else:
        item_ids_by_opp: dict[str, set[str]] = {}
        for item in doc.get("items") or []:
            if not isinstance(item, dict):
                continue
            oid = item.get("opportunityId")
            hid = item.get("handoffId")
            if isinstance(oid, str) and isinstance(hid, str):
                item_ids_by_opp.setdefault(oid, set()).add(hid)
        seen_slice_oids: set[str] = set()
        for idx, opportunity_slice in enumerate(slices):
            if not isinstance(opportunity_slice, dict):
                issues.append(f"opportunitySlices[{idx}] must be object")
                continue
            oid = opportunity_slice.get("opportunityId")
            if not isinstance(oid, str) or not oid:
                issues.append(f"opportunitySlices[{idx}].opportunityId missing")
                continue
            if oid in seen_slice_oids:
                issues.append(f"duplicate opportunitySlices opportunityId: {oid}")
            seen_slice_oids.add(oid)
            slice_items = opportunity_slice.get("items")
            if not isinstance(slice_items, list):
                issues.append(f"opportunitySlices[{oid}].items must be list")
                continue
            slice_ids = {
                item.get("handoffId")
                for item in slice_items
                if isinstance(item, dict) and isinstance(item.get("handoffId"), str)
            }
            if slice_ids != item_ids_by_opp.get(oid, set()):
                issues.append(f"opportunitySlices[{oid}].items mismatch with top-level items")
            slice_stats = opportunity_slice.get("stats") or {}
            if slice_stats.get("total") != len(slice_items):
                issues.append(f"opportunitySlices[{oid}].stats.total mismatch")
        missing_item_oids = set(item_ids_by_opp.keys()) - seen_slice_oids
        if missing_item_oids:
            issues.append(
                f"opportunitySlices missing item opportunityIds: declared={sorted(seen_slice_oids)} "
                f"missing={sorted(missing_item_oids)}"
            )

    refs = doc.get("sourceRefs") or {}
    for label, ref in refs.items():
        if ref and not Path(ref).exists():
            (issues if strict else warnings).append(f"sourceRefs.{label} not found: {ref}")

    md_path = artifact_root / "expression" / f"{skill_id}_expression.md"
    if not md_path.exists():
        issues.append(f"missing expression markdown: {md_path}")

    overall = len(issues) == 0 and (not strict or len(warnings) == 0)
    return overall, issues, warnings


def print_validate_result(skill_id: str, artifact_root: Path, strict: bool) -> int:
    overall, issues, warnings = validate_expression(skill_id, artifact_root, strict=strict)
    print("=" * 60)
    print(f"{skill_id} expression validator   strict={strict}   artifactRoot={artifact_root}")
    print(f"issues:   {len(issues)}")
    for i in issues: print(f"  ISSUE   {i}")
    print(f"warnings: {len(warnings)}")
    for w in warnings: print(f"  WARN    {w}")
    print(f"overallPass: {overall}")
    return 0 if overall else 1
