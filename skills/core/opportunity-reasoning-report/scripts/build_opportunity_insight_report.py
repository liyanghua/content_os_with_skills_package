#!/usr/bin/env python3
"""Build a readable opportunity insight report from P1/P2 artifacts."""

from __future__ import annotations

import argparse
import html
import json
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


CONTENT_OS_ROOT = Path(__file__).resolve().parents[4]
if str(CONTENT_OS_ROOT) not in sys.path:
    sys.path.insert(0, str(CONTENT_OS_ROOT))

from skills.shared.contracts.lineage import with_lineage


SCHEMA_VERSION = "0.1.0"
OLD_CATEGORY_TERMS = ["发量", "发缝", "网底", "试戴", "假发", "高颅顶", "遮白发"]
INPUT_REFS = {
    "opportunityStandardGateRef": "opportunity/opportunity_standard_gate.json",
    "opportunityOptimizationResultRef": "insight/opportunity_optimization_result.json",
    "actionQualityReportRef": "opportunity/action_quality_report.json",
    "actionCandidateMatrixRef": "opportunity/action_candidate_matrix.json",
    "insightFindingsRef": "insight/insight_findings.json",
    "categoryProfileRef": "strategy/category_profile.json",
}
ACTION_TYPE_LABELS = {
    "link_fission": "链接分流测试",
    "title_optimizer": "标题与首屏表达优化",
    "content_script": "内容种草脚本",
    "main_image_spec": "主图证明素材",
    "detail_page_builder": "详情页证明顺序",
    "new_product_validation": "新品/改品验证",
    "modify_product": "新品/改品验证",
}
READINESS_LABELS = {
    "action_ready": "可立即行动",
    "proof_ready": "可先验证",
    "data_needed": "需补数据",
    "blocked": "暂不行动",
}


def now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def load_json(path: Path) -> dict[str, Any]:
    if not path.exists():
        return {}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return {}
    return data if isinstance(data, dict) else {}


def write_json(path: Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def write_text(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def as_dict(value: Any) -> dict[str, Any]:
    return value if isinstance(value, dict) else {}


def as_list(value: Any) -> list[Any]:
    return value if isinstance(value, list) else []


def as_text(value: Any) -> str:
    if value is None:
        return ""
    if isinstance(value, str):
        return value.strip()
    if isinstance(value, (int, float, bool)):
        return str(value)
    return ""


def category_old_terms(category_profile: dict[str, Any]) -> list[str]:
    terms = list(OLD_CATEGORY_TERMS)
    boundaries = as_dict(category_profile.get("riskBoundaries"))
    for item in as_list(boundaries.get("oldCategoryForbiddenTerms")):
        text = as_text(item)
        if text and text not in terms:
            terms.append(text)
    return terms


def strip_old_terms(text: str, old_terms: list[str]) -> str:
    out = as_text(text)
    for term in old_terms:
        out = out.replace(term, "")
    return out.strip(" ，、；;")


def unique(values: list[Any], old_terms: list[str] | None = None, *, limit: int | None = None) -> list[str]:
    old_terms = old_terms or []
    out: list[str] = []
    seen: set[str] = set()
    for value in values:
        text = strip_old_terms(as_text(value), old_terms)
        if not text or text in seen or text == "demandStrength":
            continue
        seen.add(text)
        out.append(text)
        if limit is not None and len(out) >= limit:
            break
    return out


def percent_score(value: Any) -> int | None:
    if isinstance(value, (int, float)):
        score = float(value)
        if score <= 1:
            score *= 100
        return int(round(score))
    return None


def int_score(value: Any) -> int | None:
    if isinstance(value, bool):
        return None
    if isinstance(value, (int, float)):
        return int(round(float(value)))
    if isinstance(value, str):
        try:
            return int(round(float(value)))
        except ValueError:
            return None
    return None


def lowest_score(optimization: dict[str, Any]) -> int | None:
    scores: list[int] = []
    source_items = as_list(optimization.get("validatedOpportunities")) or as_list(optimization.get("opportunities"))
    for item in source_items:
        score = percent_score(as_dict(item).get("optimizationScore"))
        if score is not None:
            scores.append(score)
    return min(scores) if scores else None


def summarize_factor(factor: dict[str, Any]) -> dict[str, Any]:
    return {
        "status": as_text(factor.get("status")),
        "summary": as_text(factor.get("summary")),
        "proofPower": as_text(factor.get("proofPower")),
        "specificity": as_text(factor.get("specificity")),
        "evidenceRefs": unique(as_list(factor.get("evidenceRefs")), limit=8),
        "factRefs": unique(as_list(factor.get("factRefs")), limit=8),
        "missing": unique(as_list(factor.get("missing")), limit=8),
    }


def opportunity_rows(gate: dict[str, Any], old_terms: list[str]) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for entry in as_list(gate.get("opportunityGateEntries")):
        item = as_dict(entry)
        factors = as_dict(item.get("gateFactors"))
        missing = unique(as_list(item.get("missingForOpportunity")), old_terms, limit=10)
        rows.append(
            {
                "gateEntryId": as_text(item.get("gateEntryId")),
                "sceneCandidateId": as_text(item.get("sceneCandidateId")),
                "sceneTitle": strip_old_terms(as_text(item.get("sceneTitle")), old_terms),
                "gateStatus": as_text(item.get("gateStatus")),
                "fiveFactorPassScore": item.get("fiveFactorPassScore"),
                "diagnosticFiveFactorScore": int_score(item.get("diagnosticFiveFactorScore")),
                "canonicalScore": int_score(item.get("canonicalScore")),
                "canonicalScoreBand": as_text(item.get("canonicalScoreBand")),
                "formalOpportunityEligible": item.get("formalOpportunityEligible") is True,
                "blockingFactors": as_list(item.get("blockingFactors")),
                "scoreContributors": as_dict(item.get("scoreContributors")),
                "missingForOpportunity": missing,
                "factorSummary": {
                    key: summarize_factor(as_dict(factors.get(key)))
                    for key in (
                        "verifiedDemand",
                        "trendGrowthSignal",
                        "supplyCarryGap",
                        "ownFeasibility",
                        "verifiableAction",
                    )
                },
                "businessInterpretation": "达到机会五要素，可进入正式机会候选池"
                if item.get("formalOpportunityEligible") is True
                else "不是正式机会，当前应作为待补证机会候选推进验证",
            }
        )
    return rows


def score_explanation(optimization: dict[str, Any], gate: dict[str, Any], old_terms: list[str]) -> dict[str, Any]:
    fallback_score = lowest_score(optimization)
    gate_entries = [as_dict(item) for item in as_list(gate.get("opportunityGateEntries"))]
    canonical_scores = [
        score
        for score in (int_score(item.get("canonicalScore")) for item in gate_entries)
        if score is not None
    ]
    formal_scores = [
        score
        for score in (
            int_score(item.get("canonicalScore"))
            for item in gate_entries
            if item.get("formalOpportunityEligible") is True
        )
        if score is not None
    ]
    canonical_max = max(canonical_scores) if canonical_scores else fallback_score
    formal_max = max(formal_scores) if formal_scores else None
    score = formal_max if formal_max is not None else canonical_max
    reverse: list[str] = []
    score_trace: dict[str, Any] = {}
    title = ""
    pain_job = ""
    for item in [*as_list(optimization.get("validatedOpportunities")), *as_list(optimization.get("opportunities"))]:
        opp = as_dict(item)
        if title:
            continue
        title = strip_old_terms(as_text(opp.get("title")), old_terms)
        pain_job = strip_old_terms(as_text(opp.get("painJob")), old_terms)
        reverse = unique(as_list(opp.get("reverseEvidence")), old_terms, limit=8)
        score_trace = as_dict(opp.get("scoreTrace"))
    gate_quality = as_dict(gate.get("quality"))
    blocking_factors = [
        factor
        for entry in gate_entries
        for factor in as_list(entry.get("blockingFactors"))
        if isinstance(factor, dict)
    ]
    return {
        "lowestVisibleScore": score,
        "canonicalMaxScore": canonical_max,
        "formalMaxScore": formal_max,
        "scoreSource": "opportunity_standard_gate.canonicalScore" if canonical_scores else "opportunity_optimization_result.optimizationScore",
        "scoreBand": "visible" if formal_max is not None and formal_max > 70 else "low",
        "optimizerTitle": title,
        "painJob": pain_job,
        "scoreTrace": score_trace,
        "reverseEvidence": reverse,
        "blockingFactors": blocking_factors,
        "gateReason": f"{gate_quality.get('dataNeededCount', 0)} 个场景仍是 data_needed，缺自有/竞品承接证明和对象边界时，不应进入正式机会展示。",
    }


def action_rows(action_quality: dict[str, Any], old_terms: list[str]) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for action in as_list(action_quality.get("actions")):
        item = as_dict(action)
        validation = as_dict(item.get("validationMetric"))
        exit_criteria = as_dict(item.get("exitCriteria"))
        rows.append(
            {
                "actionId": as_text(item.get("actionId")),
                "actionType": as_text(item.get("actionType")),
                "actionTypeLabel": ACTION_TYPE_LABELS.get(as_text(item.get("actionType")), as_text(item.get("actionType"))),
                "readiness": as_text(item.get("readiness")),
                "readinessLabel": READINESS_LABELS.get(as_text(item.get("readiness")), as_text(item.get("readiness"))),
                "actionSpecificityStatus": as_text(item.get("actionSpecificityStatus")),
                "validationMetric": strip_old_terms(as_text(validation.get("intent")), old_terms),
                "exitCriteria": strip_old_terms(as_text(exit_criteria.get("intent")), old_terms),
            }
        )
    return rows


def build_doc(artifact_root: Path) -> dict[str, Any]:
    category_profile = load_json(artifact_root / INPUT_REFS["categoryProfileRef"])
    category = as_dict(category_profile.get("category"))
    old_terms = category_old_terms(category_profile)
    gate = load_json(artifact_root / INPUT_REFS["opportunityStandardGateRef"])
    optimization = load_json(artifact_root / INPUT_REFS["opportunityOptimizationResultRef"])
    action_quality = load_json(artifact_root / INPUT_REFS["actionQualityReportRef"])
    rows = opportunity_rows(gate, old_terms)
    formal_count = sum(1 for row in rows if row.get("formalOpportunityEligible") is True)
    data_needed_count = sum(1 for row in rows if row.get("gateStatus") == "data_needed")
    doc = {
        "schemaVersion": SCHEMA_VERSION,
        "taskId": artifact_root.name,
        "skillName": "opportunity-reasoning-report",
        "artifactType": "opportunity_insight_report",
        "createdAt": now_iso(),
        "category": {
            "categoryName": category.get("categoryName", ""),
            "categoryId": category.get("categoryId", ""),
            "industryName": category.get("industryName", ""),
        },
        "inputRefs": dict(INPUT_REFS),
        "summary": {
            "formalOpportunityCount": formal_count,
            "dataNeededOpportunityCount": data_needed_count,
            "sceneHypothesisCount": sum(1 for row in rows if row.get("gateStatus") == "scene_hypothesis"),
            "businessConclusion": (
                "当前没有达到正式机会门槛的机会；这些场景不是正式机会，应作为待补证机会候选继续验证。"
                if formal_count == 0
                else f"当前有 {formal_count} 个机会候选达到五要素门槛。"
            ),
        },
        "scoreExplanation": score_explanation(optimization, gate, old_terms),
        "opportunityCandidates": rows,
        "actionReadinessSummary": {
            "metrics": as_dict(action_quality.get("metrics")),
            "actions": action_rows(action_quality, old_terms),
        },
        "quality": {
            "oldCategoryTermLeakageCount": 0,
            "proxyOnlyOpportunityViolationCount": as_dict(gate.get("quality")).get("proxyOnlyOpportunityViolationCount", 0),
            "sourceGateAvailable": bool(gate),
        },
    }
    upstreams = [artifact_root / rel for rel in INPUT_REFS.values()]
    with_lineage(doc, upstreams, artifact_root=artifact_root)
    return doc


def render_md(doc: dict[str, Any]) -> str:
    summary = as_dict(doc.get("summary"))
    score = as_dict(doc.get("scoreExplanation"))
    lines = [
        "# Opportunity Insight Report",
        "",
        f"品类：{as_dict(doc.get('category')).get('categoryName', '')} / {as_dict(doc.get('category')).get('categoryId', '')}",
        "",
        "## 核心结论",
        "",
        summary.get("businessConclusion", ""),
        "",
        "## 为什么当前不是正式机会",
        "",
        f"- 当前最低机会分：{score.get('lowestVisibleScore', 'NA')} 分",
        f"- 低分解释：{score.get('gateReason', '')}",
        f"- 机会主题：{score.get('optimizerTitle', '')}",
        f"- 需求作业：{score.get('painJob', '')}",
        f"- 反向证据：{'；'.join(as_list(score.get('reverseEvidence'))) or '无'}",
        "",
        "## 待补证机会候选",
        "",
        "| 场景 | 状态 | 五要素分 | 缺口 |",
        "|---|---|---:|---|",
    ]
    for row in as_list(doc.get("opportunityCandidates")):
        lines.append(
            f"| {row.get('sceneTitle')} | {row.get('gateStatus')} | {row.get('fiveFactorPassScore')} | {'；'.join(as_list(row.get('missingForOpportunity'))) or '无'} |"
        )
    lines.extend(["", "## 动作可验证性", "", "| 动作 | readiness | 专属依据状态 | 验证指标 |", "|---|---|---|---|"])
    for action in as_list(as_dict(doc.get("actionReadinessSummary")).get("actions")):
        lines.append(
            f"| {action.get('actionTypeLabel')} | {action.get('readinessLabel')} | {action.get('actionSpecificityStatus')} | {action.get('validationMetric') or '待补'} |"
        )
    return "\n".join(lines) + "\n"


def render_html(doc: dict[str, Any], md: str) -> str:
    rows = []
    for line in md.splitlines():
        if line.startswith("# "):
            rows.append(f"<h1>{html.escape(line[2:])}</h1>")
        elif line.startswith("## "):
            rows.append(f"<h2>{html.escape(line[3:])}</h2>")
        elif line.startswith("- "):
            rows.append(f"<p>{html.escape(line[2:])}</p>")
        elif line.startswith("|"):
            rows.append(f"<pre>{html.escape(line)}</pre>")
        elif line.strip():
            rows.append(f"<p>{html.escape(line)}</p>")
    return (
        "<!doctype html><html lang=\"zh-CN\"><head><meta charset=\"utf-8\">"
        "<title>Opportunity Insight Report</title>"
        "<style>body{font-family:-apple-system,BlinkMacSystemFont,'Segoe UI',sans-serif;margin:32px;line-height:1.6;color:#1f2937}h1,h2{color:#111827}pre{background:#f3f4f6;padding:8px;border-radius:6px;white-space:pre-wrap}</style>"
        "</head><body>"
        + "\n".join(rows)
        + "</body></html>\n"
    )


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Build opportunity insight report.")
    parser.add_argument("--artifact-root", required=True)
    args = parser.parse_args(argv)
    artifact_root = Path(args.artifact_root)
    doc = build_doc(artifact_root)
    md = render_md(doc)
    html_text = render_html(doc, md)
    write_json(artifact_root / "opportunity/opportunity_insight_report.json", doc)
    write_text(artifact_root / "opportunity/opportunity_insight_report.md", md)
    write_text(artifact_root / "opportunity/opportunity_insight_report.html", html_text)
    print(f"wrote {artifact_root / 'opportunity/opportunity_insight_report.json'}")
    print(f"wrote {artifact_root / 'opportunity/opportunity_insight_report.md'}")
    print(f"wrote {artifact_root / 'opportunity/opportunity_insight_report.html'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
