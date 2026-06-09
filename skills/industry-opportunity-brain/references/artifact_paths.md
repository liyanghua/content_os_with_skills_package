# Artifact Paths

## 根路径

```text
/Users/yichen/Desktop/OntologyBrain/content_os/projects/{project_id}/opportunity_tasks/{task_id}/
```

## 当前实际布局

Content artifacts 和 shelf artifacts 在不同的目录层级。引用时必须用绝对路径：

```text
/Users/yichen/Desktop/OntologyBrain/content_os/          ← Content OS project root
├── content-os/                                          ← content-side pipeline
│   ├── collection/                                      ← collection_plan, raw_data_manifest, visual cards, feed HTML
│   ├── category/                                        ← category_content_manifest, content_evidence_candidates, quality report
│   ├── evidence/                                        ← evidence_pack, evidence_quality_report
│   └── third_party/MediaCrawler/data/{platform}/jsonl/  ← raw JSONL (douyin, xhs)
├── shelf/                                               ← shelf-side pipeline (NOT inside content-os/)
│   ├── raw/                                             ← Sky Tree raw per-interface JSON files
│   ├── raw_shelf_manifest.json
│   ├── shelf_evidence_candidates.json
│   ├── shelf_visual_dashboard.html
│   └── shelf_collection_plan.json
├── category/                                            ← may also exist at root level
├── skills/                                              ← skill definitions (core, reasoning, strategy, shared, etc.)
└── projects/{project_id}/opportunity_tasks/{task_id}/   ← per-task artifact root (future)
```

## 目录约定

```text
task_brief.json
collection/collection_plan.json
collection/raw_data_manifest.json
collection/data_gap_report.json
evidence/evidence_pack.json
evidence/evidence_quality_report.json
reasoning/demand_signals.json
reasoning/trend_signals.json
reasoning/visual_hypotheses.json
reasoning/shelf_fit_report.json
insight/insight_report.md
insight/insight_eval.json
opportunity/opportunity_cards.json
opportunity/score_gate_result.json
strategy/parameter_pack.json
strategy/enterprise_strategy.json
sandbox/events.jsonl
sandbox/review_decision.json
memory/memory_items.jsonl
training/samples.jsonl
```

## Hermes 对话只需要维护

```text
projectId
taskId
currentStage
artifactRoot
upstreamArtifactRefs
nextArtifactRefs
humanReviewPoints
```
