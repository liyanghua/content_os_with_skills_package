# E2E-5 Task Brief

Task: `E2E-5：Content OS 导出 open_llm_wiki Project`

Roadmap ref: `docs/specs/category_to_card_reasoning_end_to_end_implementation_guide.md#E2E-5`

## Goal

把 `入户地垫 / 201829521` 当前 Content OS E2E 快照导出成标准 `open_llm_wiki_project/`，用于后续 open_llm_wiki ingest、semantic units、task index 和质量诊断。

## Scope

本轮只做 export-only：

- 复制 Content OS 关键 artifacts 到 `open_llm_wiki_project/raw/content_os_artifacts/`。
- 生成 open_llm_wiki 项目入口文档和 profiles。
- 保留 `content_os://...` sourceRef，支持后续回溯。
- 验证导出覆盖、sourceRef 覆盖、profile 生成和可见层隐私边界。

本轮不执行 open_llm_wiki ingest，也不回流 semantic units 或 quality report。

## Inputs

- `strategy/category_profile.json`
- `strategy/lane_taxonomy_resolved.json`
- `strategy/trigger_keyword_plan.json`
- `evidence/evidence_pack.json`
- `insight/normalized_fact_matrix.json`
- `insight/insight_findings.json`
- `opportunity/opportunity_standard_gate.json`
- `opportunity/opportunity_insight_report.json`
- `opportunity/action_candidate_matrix.json`
- `opportunity/action_quality_report.json`
- `opportunity/business_brief.json`
- `opportunity/business_brief.md`
- `reasoning/business_object_cards.json`
- `reasoning/reasoning_card_graph.json`
- `reasoning/card_source_mapping.json`
- `reasoning/card_reasoning_quality_report.json`
- `reasoning/card_reasoning_quality_report.md`

## Outputs

- `open_llm_wiki_project/purpose.md`
- `open_llm_wiki_project/schema.md`
- `open_llm_wiki_project/SchemaProfile.yaml`
- `open_llm_wiki_project/ExpertGuidanceProfile.yaml`
- `open_llm_wiki_project/EvaluationProfile.yaml`
- `open_llm_wiki_project/StrategyProfile.yaml`
- `open_llm_wiki_project/raw/content_os_artifacts/content_os_export_manifest.json`
- `open_llm_wiki_project/raw/content_os_artifacts/artifact_index.md`
- `open_llm_wiki_project/raw/content_os_artifacts/**/*`
- `open_llm_wiki_project/wiki/index.md`
- `open_llm_wiki_project/wiki/overview.md`

## Metrics

| Metric | Target |
|---|---:|
| `artifactExportCoverageRate` | `>= 0.95` |
| `sourceRefCoverageRate` | `>= 0.95` |
| `profileGenerationPass` | `true` |
| `privacyRedactionPass` | `true` |
| `contentOsSourceRefUriPass` | `true` |

## Acceptance

- 导出的项目具备标准 open_llm_wiki 入口文件、profile 文件和 raw artifact index。
- Manifest 中每个导出 artifact 都有 `content_os://` sourceRef。
- 可见 wiki/profile 文件不暴露 bearer token、tenant/user query 或消费者用户 ID。
- 业务洞察报告和商业洞察简报路径可直接打开检查。
