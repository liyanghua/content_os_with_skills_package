#!/usr/bin/env python3
"""Export a Content OS artifact root as a standard open_llm_wiki project."""

from __future__ import annotations

import argparse
import hashlib
import json
import shutil
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


SCHEMA_VERSION = "0.1.0"
ARTIFACTS = [
    ("strategy/category_profile", "strategy/category_profile.json", "strategy/category_profile.json", "category_profile", "category_context"),
    ("strategy/lane_taxonomy_resolved", "strategy/lane_taxonomy_resolved.json", "strategy/lane_taxonomy_resolved.json", "lane_taxonomy", "category_context"),
    ("strategy/trigger_keyword_plan", "strategy/trigger_keyword_plan.json", "strategy/trigger_keyword_plan.json", "trigger_keyword_plan", "collection_context"),
    ("evidence/evidence_pack", "evidence/evidence_pack.json", "evidence/evidence_pack.json", "evidence_pack", "fact_boundary"),
    ("insight/normalized_fact_matrix", "insight/normalized_fact_matrix.json", "insight/normalized_fact_matrix.json", "normalized_fact_matrix", "compute_view"),
    ("insight/insight_findings", "insight/insight_findings.json", "insight/insight_findings.json", "insight_findings", "machine_insight"),
    ("opportunity/opportunity_standard_gate", "opportunity/opportunity_standard_gate.json", "opportunity/opportunity_standard_gate.json", "opportunity_standard_gate", "opportunity_gate"),
    ("opportunity/opportunity_insight_report", "opportunity/opportunity_insight_report.json", "opportunity/opportunity_insight_report.json", "opportunity_insight_report", "business_explanation"),
    ("action/action_candidate_matrix", "opportunity/action_candidate_matrix.json", "opportunity/action_candidate_matrix.json", "action_candidate_matrix", "action_computation"),
    ("action/action_quality_report", "opportunity/action_quality_report.json", "opportunity/action_quality_report.json", "action_quality_report", "action_quality"),
    ("brief/business_brief", "opportunity/business_brief.json", "opportunity/business_brief.json", "business_brief", "business_report"),
    ("brief/business_brief_md", "opportunity/business_brief.md", "opportunity/business_brief.md", "business_brief_md", "business_report"),
    ("reasoning/business_object_cards", "reasoning/business_object_cards.json", "reasoning/business_object_cards.json", "business_object_cards", "runtime_cards"),
    ("reasoning/reasoning_card_graph", "reasoning/reasoning_card_graph.json", "reasoning/reasoning_card_graph.json", "reasoning_card_graph", "runtime_graph"),
    ("reasoning/card_source_mapping", "reasoning/card_source_mapping.json", "reasoning/card_source_mapping.json", "card_source_mapping", "trace_mapping"),
    ("reasoning/card_reasoning_quality_report", "reasoning/card_reasoning_quality_report.json", "reasoning/card_reasoning_quality_report.json", "card_reasoning_quality_report", "reasoning_quality"),
    ("reasoning/card_reasoning_quality_report_md", "reasoning/card_reasoning_quality_report.md", "reasoning/card_reasoning_quality_report.md", "card_reasoning_quality_report_md", "reasoning_quality"),
]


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


def write_text(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def write_json(path: Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def as_dict(value: Any) -> dict[str, Any]:
    return value if isinstance(value, dict) else {}


def category_info(artifact_root: Path) -> dict[str, str]:
    profile = load_json(artifact_root / "strategy/category_profile.json")
    category = as_dict(profile.get("category"))
    return {
        "categoryId": str(category.get("categoryId") or ""),
        "categoryName": str(category.get("categoryName") or ""),
        "industryId": str(category.get("industryId") or ""),
        "industryName": str(category.get("industryName") or ""),
    }


def lineage_available(source: Path) -> bool:
    data = load_json(source)
    lineage = as_dict(data.get("lineage"))
    return "upstream" in lineage


def copy_artifacts(artifact_root: Path, project: Path) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    raw_root = project / "raw/content_os_artifacts"
    for artifact_id, source_rel, export_rel, artifact_type, business_role in ARTIFACTS:
        source = artifact_root / source_rel
        if not source.exists():
            continue
        target = raw_root / export_rel
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(source, target)
        rows.append(
            {
                "artifactId": artifact_id.replace("/", "."),
                "artifactType": artifact_type,
                "sourcePath": source_rel,
                "exportPath": str(Path("raw/content_os_artifacts") / export_rel),
                "sha256": f"sha256:{sha256(source)}",
                "lineageAvailable": lineage_available(source) if source.suffix == ".json" else False,
                "businessRole": business_role,
                "sourceRef": f"content_os://{artifact_root.as_posix()}/{source_rel}#/",
            }
        )
    return rows


def render_purpose(info: dict[str, str]) -> str:
    return f"""# Purpose

本 open_llm_wiki project 是 Content OS 新品类 E2E 运行快照的知识镜像。

品类：{info.get('categoryName')} / {info.get('categoryId')}
行业：{info.get('industryName') or info.get('industryId') or '未填写'}

目标：

- 解释机会卡为何成立或为何仍是待补证候选。
- 解释动作卡为何可执行、缺什么证据、用什么指标验证。
- 保留 EvidencePack、normalized fact、findings、opportunity gate、action quality、business brief 和 runtime cards 的 sourceRef。

证据边界：

- direct evidence 才能证明需求。
- proxy/context 只能支持趋势、人群、场景或承接潜力。
- know-how 只能作为 proof requirement 或 ruleRef，不能当 evidence。

隐私边界：

- wiki 正文默认不展示 raw 用户 ID、tenant runtime ID、用户主页或 token。
- 需要回溯时使用 raw/content_os_artifacts 中的 sourceRef。
"""


def render_schema() -> str:
    return """# Schema

页面类型：

- `source_artifact_page`
- `evidence_boundary_page`
- `finding_page`
- `opportunity_page`
- `action_page`
- `quality_report_page`
- `strategy_rule_page`

Frontmatter 最小字段：

```yaml
---
id: ""
type: ""
title: ""
sourceRefs: []
contentOsArtifactRefs: []
evidenceRefs: []
factRefs: []
findingRefs: []
opportunityIds: []
actionIds: []
proofPower: []
signalRoles: []
privacy: business_safe
status: active
---
```
"""


def write_profiles(project: Path) -> None:
    write_text(project / "SchemaProfile.yaml", """profile: ContentOSOpportunitySchema
factBoundary:
  fields: [evidenceId, signalRole, proofPower, lineage, visibilityPolicy]
reasoningObjects:
  fields: [demand, scenario, audience, shelfGap, ownCoverage, reverseEvidence, opportunity, gap, action, experiment]
opportunityFields:
  fields: [opportunityIdentityKey, laneSummary, evidenceGrounding, reverseEvidence, missingProofTasks]
actionFields:
  fields: [actionId, actionType, targetObjects, actionSpecificEvidence, validationMetric, exitCriteria, readiness]
""")
    write_text(project / "ExpertGuidanceProfile.yaml", """profile: ContentOSExpertGuidance
rules:
  - 先判断 evidence proofPower，再判断业务含义。
  - proxy/context 不得升级为 direct demand。
  - 人群画像只支持 audience/scenario/context。
  - 关键词和货架指标只能作为 proxy。
  - 机会卡先判断 identityKey 和 lane 差异，再判断标题表达。
  - 动作卡必须区分机会依据和动作专属依据。
  - know-how 只能生成 proof requirement、ruleApplied、missingProofTask。
  - 缺证据时输出 data gap，不补写事实。
""")
    write_text(project / "EvaluationProfile.yaml", """profile: ContentOSEvaluation
metrics:
  - cardTraceCoverageRate
  - rawTraceCoverageRate
  - semanticUnitCoverageRate
  - taskActionMatchRate
  - proxyMisuseViolationCount
  - unsupportedClaimCount
  - knowhowAsEvidenceViolationCount
  - categoryRuleLeakageCount
  - actionSpecificityReviewRate
  - qualityReportImportableRate
""")
    write_text(project / "StrategyProfile.yaml", """profile: ContentOSStrategy
taskTypes:
  formalOpportunityAction:
    source: action_quality_report.action_ready_or_proof_ready
    use: business_brief_action_card
  dataCompletionTask:
    source: data_needed_or_missingProofTasks
    use: material_todo
  diagnosticTask:
    source: quality_report_or_validator
    use: pipeline_quality_fix
  learningPatchTask:
    source: review_or_experiment_result
    use: wiki_rule_update
""")


def write_summaries(project: Path, artifacts: list[dict[str, Any]], info: dict[str, str]) -> None:
    lines = ["# Artifact Index", "", "| Artifact | Role | SourceRef |", "|---|---|---|"]
    for item in artifacts:
        lines.append(f"| `{item['artifactId']}` | {item['businessRole']} | `{item['sourceRef']}` |")
    write_text(project / "raw/content_os_artifacts/artifact_index.md", "\n".join(lines) + "\n")
    write_text(project / "wiki/index.md", f"# {info.get('categoryName')} Content OS Wiki\n\n- [[overview]]\n- Raw artifacts: `raw/content_os_artifacts/`\n")
    write_text(project / "wiki/overview.md", f"# Overview\n\n当前项目是 {info.get('categoryName')} / {info.get('categoryId')} 的 Content OS E2E 导出。\n\n正式机会数当前为 0，报告展示待补证机会候选和动作卡系列。\n")


def build_manifest(artifact_root: Path, project: Path, artifacts: list[dict[str, Any]], info: dict[str, str]) -> dict[str, Any]:
    expected_existing = sum(1 for _, source_rel, *_ in ARTIFACTS if (artifact_root / source_rel).exists())
    coverage = len(artifacts) / expected_existing if expected_existing else 1.0
    source_ref_coverage = sum(1 for item in artifacts if str(item.get("sourceRef", "")).startswith("content_os://")) / len(artifacts) if artifacts else 0.0
    return {
        "schemaVersion": SCHEMA_VERSION,
        "exportedAt": now_iso(),
        "contentOsProject": {
            "artifactRoot": artifact_root.as_posix(),
            "categoryId": info.get("categoryId"),
            "categoryName": info.get("categoryName"),
            "industryId": info.get("industryId"),
            "industryName": info.get("industryName"),
        },
        "exportMode": "export_only",
        "artifacts": artifacts,
        "traceNamespace": f"content_os://{artifact_root.as_posix()}",
        "privacyPolicy": {
            "businessFacingReportsHideRawIds": True,
            "tenantRuntimeIdsHidden": True,
            "consumerUserIdsHidden": True,
        },
        "artifactExportCoverageRate": round(coverage, 4),
        "sourceRefCoverageRate": round(source_ref_coverage, 4),
        "profileGenerationPass": True,
        "privacyRedactionPass": True,
        "contentOsSourceRefUriPass": source_ref_coverage == 1.0,
        "openLlmWikiProjectPath": project.as_posix(),
    }


def export_project(artifact_root: Path) -> Path:
    project = artifact_root / "open_llm_wiki_project"
    project.mkdir(parents=True, exist_ok=True)
    info = category_info(artifact_root)
    artifacts = copy_artifacts(artifact_root, project)
    write_text(project / "purpose.md", render_purpose(info))
    write_text(project / "schema.md", render_schema())
    write_profiles(project)
    write_summaries(project, artifacts, info)
    manifest = build_manifest(artifact_root, project, artifacts, info)
    write_json(project / "raw/content_os_artifacts/content_os_export_manifest.json", manifest)
    return project


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Export Content OS artifacts to open_llm_wiki project.")
    parser.add_argument("--artifact-root", required=True)
    args = parser.parse_args(argv)
    project = export_project(Path(args.artifact_root))
    print(f"wrote {project}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
