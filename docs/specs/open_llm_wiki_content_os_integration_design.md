# open_llm_wiki 与 Content OS 能力打通设计规范

日期：2026-06-12  
状态：设计规范  
适用范围：Content OS 机会推理链路与 `open_llm_wiki` 知识编译系统的双向集成。

参考文档：

- `/Users/yichen/Desktop/OntologyBrain/LLM-wiki/open_llm_wiki/docs/open_llm_wiki_technical_report.md`
- `docs/specs/card_reasoning_wiki_unified_evidence_integration.md`
- `docs/specs/unified_evidence_model_p1_design.md`
- `docs/specs/action_card_evaluation_p2_design.md`
- `docs/specs/implementation_roadmap_p0_p1_p2.md`
- `docs/specs/category_onboarding_adaptation_task_plan.md`

## 1. 一句话结论

`open_llm_wiki` 和 Content OS 不应互相替代。推荐用 adapter 和 artifact contract 打通：

```text
Content OS 负责经营事实、机会计算、动作评估和业务报告。
open_llm_wiki 负责知识编译、wiki 页面、semantic units、task index、图谱检索和知识质量治理。
```

标准集成链路：

```text
Content OS artifacts
→ content_os_to_open_llm_wiki_exporter
→ open_llm_wiki project
→ open_llm_wiki ingest / structuring / wiki compile
→ semantic_units / task_index / quality_report / wiki pages
→ open_llm_wiki_to_content_os_importer
→ card reasoning wiki / card_source_mapping / reasoning quality report
```

核心原则：

- `EvidencePack 2.0 / Unified Evidence Model` 仍是 Content OS 的唯一事实边界。
- `open_llm_wiki` 输出的是知识结构、语义单元、任务索引、质量发现和 review item，不直接改写机会分、gate decision 或 action readiness。
- 行业 know-how 可以进入 `purpose.md / schema.md / profiles / wiki rules`，但不能伪装成 evidence。
- 两边通过稳定 artifact contract 打通，不把两个项目的运行时强行合并。

## 2. 两个项目的能力边界

### 2.1 Content OS 负责什么

Content OS 的核心能力是经营链路计算：

```text
多源数据层
→ EvidencePack 2.0
→ normalized_fact_matrix
→ insight_findings
→ lane-first opportunity discovery
→ opportunity optimization / score gate
→ action candidate matrix / action quality report
→ business brief / L2 eval
```

Content OS 保持 ownership：

- raw manifest 和采集状态。
- evidence block、proofPower、signalRole、lineage。
- opportunity identity key、机会去重、score gate。
- action candidate、actionEvidenceBundle、readiness。
- business brief 的正式业务输出。
- L2 指标和回归基线。

### 2.2 open_llm_wiki 负责什么

`open_llm_wiki` 的核心能力是知识编译和知识运营：

```text
source ingest
→ purpose/schema/profile guided structuring
→ wiki pages
→ wikilink graph
→ semantic units
→ task index
→ image index
→ quality report
→ review items
→ query with token/vector/graph/context packing
```

`open_llm_wiki` 适合承接：

- 把 Content OS 产物变成人类可读、可维护的 wiki 资产。
- 把机会推理规则和行业 know-how 编译成 `purpose/schema/profiles`。
- 把卡片 claim、rule、decision、metric、action、exception 变成 semantic units。
- 把动作卡、补数任务、诊断任务变成 task index。
- 对 wiki 断链、冲突、过期、缺页、低质量任务做质量巡检。
- 让业务方用自然语言查询“为什么这个机会成立、缺什么证据、动作为什么可做”。

### 2.3 Adapter 负责什么

Adapter 只做格式转换、索引和 trace，不重判业务。

```text
content_os_to_open_llm_wiki_exporter
- 读取 Content OS artifact
- 生成 open_llm_wiki 项目目录
- 写 purpose.md / schema.md / profiles
- 写 raw/content_os_artifacts/*
- 写 artifact manifest 和 source trace

open_llm_wiki_to_content_os_importer
- 读取 wiki pages / semantic_units / task_index / quality_report
- 生成 card_source_mapping / business_object_cards / reasoning quality report
- 写 review items / learning patch candidates
- 不改 score、gate、readiness
```

## 3. 推荐集成模式

### 3.1 Mode A：Export-only 知识镜像

Content OS 只把当前项目快照导出成 open_llm_wiki 项目。

用途：

- 让业务方浏览和查询机会链路。
- 把证据、机会、动作、评估报告变成 wiki。
- 快速验证 open_llm_wiki 对 Content OS artifact 的编译效果。

边界：

- 不回写 Content OS。
- 不影响机会卡或动作卡结果。

适合第一阶段。

### 3.2 Mode B：Bidirectional review 回流

在 Mode A 基础上，读取 open_llm_wiki 的 semantic units、task index 和 quality report，回流成 Content OS 的 reasoning quality report 和 review items。

用途：

- 发现 unsupported claim、规则冲突、缺证据、动作不可执行。
- 生成 `card_reasoning_quality_report.json`。
- 给后续 P3 / TP-WIKI 做卡片推理质量闭环。

边界：

- 回流结果默认是 review / diagnostic。
- 不自动覆盖机会分、score gate、action readiness。

### 3.3 Mode C：Compiled context pack 运行时接入

把 open_llm_wiki 编译出的 wiki rules、profiles 和 context pack 作为 Content OS LLM builder / validator 的运行时输入。

用途：

- 让 LLM 结构化生成 business object cards。
- 让 validator 使用 wiki 规则检查卡片和边。
- 支持行业 know-how overlay 和 failure book。

边界：

- 需要 P0/P1/P2 主链路稳定后再接。
- context pack 只能约束推理，不能创造事实。

## 4. Content OS 到 open_llm_wiki 的导出合同

### 4.1 推荐目录结构

导出目标是一个标准 open_llm_wiki project：

```text
open_llm_wiki_project/
  purpose.md
  schema.md
  SchemaProfile.yaml
  ExpertGuidanceProfile.yaml
  EvaluationProfile.yaml
  StrategyProfile.yaml

  raw/
    content_os_artifacts/
      content_os_export_manifest.json
      artifact_index.md
      evidence/
        evidence_pack.json
        evidence_pack_summary.md
      insight/
        normalized_fact_matrix.json
        insight_findings.json
        insight_findings_summary.md
      opportunity/
        opportunity_optimization_result.json
        score_gate_result.json
        opportunity_quality_report.json
        opportunity_summary.md
      action/
        action_candidate_matrix.json
        action_quality_report.json
        action_summary.md
      brief/
        business_brief.json
        business_brief.md
      evaluation/
        l2_business_quality_report.json
        l2_business_quality_report.md
      strategy/
        category_profile.json
        lane_taxonomy_resolved.json
        trigger_keyword_plan.json

  wiki/
    index.md optional
    overview.md optional
    log.md optional

  .llm-wiki/
    scene/
      profiles/
```

### 4.2 content_os_export_manifest.json

最小结构：

```json
{
  "schemaVersion": "0.1.0",
  "exportedAt": "2026-06-12T00:00:00Z",
  "contentOsProject": {
    "artifactRoot": "projects/wig_bangs_validation/opportunity_tasks/g1_insight_validation",
    "categoryId": "201829521",
    "categoryName": "入户地垫",
    "industryId": "home_decor"
  },
  "exportMode": "export_only",
  "artifacts": [
    {
      "artifactId": "evidence_pack",
      "artifactType": "evidence_pack",
      "sourcePath": "evidence/evidence_pack.json",
      "exportPath": "raw/content_os_artifacts/evidence/evidence_pack.json",
      "sha256": "sha256:...",
      "lineageAvailable": true,
      "businessRole": "fact_boundary"
    }
  ],
  "traceNamespace": "content_os://projects/wig_bangs_validation/opportunity_tasks/g1_insight_validation",
  "privacyPolicy": {
    "businessFacingReportsHideRawIds": true,
    "tenantRuntimeIdsHidden": true,
    "consumerUserIdsHidden": true
  }
}
```

### 4.3 Source ref URI

所有导出内容必须使用稳定 source ref，供 open_llm_wiki 和 Content OS 双向追踪：

```text
content_os://{artifactRoot}/{relativeArtifactPath}#{jsonPointer}
```

示例：

```text
content_os://projects/wig_bangs_validation/opportunity_tasks/g1_insight_validation/evidence/evidence_pack.json#/evidenceBlocks/12
content_os://projects/wig_bangs_validation/opportunity_tasks/g1_insight_validation/opportunity/action_quality_report.json#/actions/3
```

规则：

- `sourceRef` 指向 artifact 和 JSON Pointer，不指向业务简报中的可读标题。
- raw 用户 ID、tenantId、userId、URL token 默认不进入 wiki 正文。
- 如果 artifact 缺 lineage，manifest 必须标记 `lineageAvailable=false` 并进入 quality gap。

### 4.4 Markdown summary 的作用

JSON 是机器可读事实，Markdown summary 是 open_llm_wiki ingest 的可读入口。

每个 summary 至少包含：

```text
title
artifact role
input refs
key metrics
key findings
known gaps
source refs
privacy note
do-not-infer boundaries
```

summary 不允许新增 JSON 中不存在的事实。它只能解释和索引已有 artifact。

## 5. open_llm_wiki 项目配置生成

### 5.1 purpose.md

`purpose.md` 应由 Content OS 项目目标和当前品类自动生成，再允许人工编辑。

必须包含：

- 本 wiki 服务的经营目标。
- 当前品类、行业、租户运行边界。
- 机会卡质量目标：质量、多样性、证据完整、反向证据。
- 动作卡质量目标：可执行、具体、对象明确、验证指标明确。
- 证据边界：direct / proxy / context / reverse / gap。
- 隐私边界：不展示 raw id、用户个人信息、tenant runtime id。

### 5.2 schema.md

`schema.md` 定义 wiki 页面结构和 frontmatter。

推荐页面类型：

```text
source_artifact_page
evidence_boundary_page
finding_page
opportunity_page
action_page
metric_page
category_profile_page
lane_taxonomy_page
quality_report_page
review_item_page
failure_case_page
strategy_rule_page
```

frontmatter 最小字段：

```yaml
---
id: page.opportunity.001
type: opportunity_page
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

### 5.3 SchemaProfile.yaml

`SchemaProfile.yaml` 用于 scene-aware structuring，必须把 Content OS 的业务对象映射给 open_llm_wiki。

推荐字段组：

```text
factBoundary
- evidenceId
- signalRole
- proofPower
- lineage
- visibilityPolicy

reasoningObjects
- demand
- scenario
- audience
- shelfGap
- ownCoverage
- reverseEvidence
- opportunity
- gap
- action
- experiment

opportunityFields
- opportunityIdentityKey
- laneSummary
- evidenceGrounding
- reverseEvidence
- missingProofTasks

actionFields
- actionId
- actionType
- targetObjects
- actionSpecificEvidence
- validationMetric
- exitCriteria
- readiness
```

### 5.4 ExpertGuidanceProfile.yaml

用于约束 LLM 判断顺序。

必须包含：

```text
1. 先判断证据 proofPower，再判断业务含义。
2. proxy/context 不得升级为 direct demand。
3. 人群画像只支持 audience/scenario/context。
4. 关键词和货架指标只能作为 proxy。
5. 机会卡先判断 identityKey 和 lane 差异，再判断标题表达。
6. 动作卡必须区分机会依据和动作专属依据。
7. know-how 只能生成 proof requirement、ruleApplied、missingProofTask。
8. 缺证据时输出 data gap，不补写事实。
```

### 5.5 EvaluationProfile.yaml

用于 open_llm_wiki quality report 与 Content OS L2 对齐。

推荐指标：

```text
cardTraceCoverageRate
rawTraceCoverageRate
semanticUnitCoverageRate
taskActionMatchRate
proxyMisuseViolationCount
unsupportedClaimCount
knowhowAsEvidenceViolationCount
categoryRuleLeakageCount
actionSpecificityReviewRate
qualityReportImportableRate
```

### 5.6 StrategyProfile.yaml

用于把动作卡、补数任务、诊断任务编译成 task index。

必须区分：

```text
formalOpportunityAction
- 来源：action_quality_report 中 action_ready / proof_ready 的动作。
- 用途：业务简报正式行动卡。

dataCompletionTask
- 来源：data_needed / missingProofTasks。
- 用途：待补材料 / 基础诊断任务。

diagnosticTask
- 来源：quality report / validator / unsupported claim。
- 用途：链路质量修复。

learningPatchTask
- 来源：失败案例、人工 review、实验结果。
- 用途：更新 wiki rule / category know-how。
```

## 6. open_llm_wiki 到 Content OS 的回流合同

### 6.1 可回流产物

推荐读取：

```text
wiki/**/*.md
.llm-wiki/semantic-units/index.json
.llm-wiki/task-index.json
.llm-wiki/quality-report.json
.llm-wiki/review-items.json optional
```

### 6.2 semantic_units 映射

`semantic_units_v1` 可以映射为 Content OS 的 reasoning card / rule / review item。

| semantic unit type | Content OS 映射 | 默认用途 |
|---|---|---|
| `claim` | business object card claim | 需要 evidence/fact refs 才能进入卡片 |
| `rule` | wiki compiled rule candidate | 人工审核后进入 Card Reasoning Wiki |
| `decision_point` | opportunity/action reasoning checkpoint | 作为解释或 review |
| `metric_definition` | eval metric definition | 对齐 L2/P2 指标 |
| `action_recommendation` | action/task review candidate | 不直接覆盖 action candidate |
| `exception` | boundary / forbidden usage / risk | validator 规则候选 |
| `evidence_case` | positive/negative example | failure book / example registry |

### 6.3 task_index 映射

`task_index_v1` 可以回流为任务视角，但不能自动覆盖 P2 动作卡。

| task index field | Content OS 映射 | 边界 |
|---|---|---|
| `taskId` | externalTaskRef | 保留 open_llm_wiki 来源 |
| `taskModule` | action/diagnostic module | 需要映射表 |
| `targetObject` | targetObject candidate | 不能覆盖 P2 targetObjects |
| `problemEvidence` | review evidence refs | 必须能追到 sourceRef |
| `actionSteps` | draft action steps | 默认为建议，不是正式动作 |
| `acceptanceMetrics` | validationMetric candidate | 需 P2 evaluator 审核 |
| `qualityBand` | review priority | 不等同 readiness |
| `missingElements` | missingProofTasks candidate | 可进入补数任务 |

### 6.4 quality_report 映射

`open_llm_wiki` quality report 回流到：

```text
reasoning/card_reasoning_quality_report.json
reasoning/card_reasoning_quality_report.md
evaluation/l2_business_quality_report.json optional diagnostic section
```

只允许新增 diagnostic，不允许直接改 L2 核心指标。

### 6.5 回流产物：open_llm_wiki_import_report.json

推荐新增：

```text
reasoning/open_llm_wiki_import_report.json
```

最小结构：

```json
{
  "schemaVersion": "0.1.0",
  "importedAt": "2026-06-12T00:00:00Z",
  "openLlmWikiProjectPath": "/path/to/open_llm_wiki_project",
  "inputRefs": {
    "semanticUnitsRef": ".llm-wiki/semantic-units/index.json",
    "taskIndexRef": ".llm-wiki/task-index.json",
    "qualityReportRef": ".llm-wiki/quality-report.json"
  },
  "mappedCounts": {
    "semanticUnits": 0,
    "taskEntries": 0,
    "reviewItems": 0,
    "qualityFindings": 0
  },
  "diagnostics": {
    "unsupportedClaimCount": 0,
    "unmappedTaskCount": 0,
    "missingSourceRefCount": 0,
    "proxyMisuseViolationCount": 0
  },
  "writeTargets": [
    "reasoning/card_reasoning_quality_report.json",
    "reasoning/card_source_mapping.json"
  ]
}
```

## 7. 与 Card Reasoning Wiki 的关系

`docs/specs/card_reasoning_wiki_unified_evidence_integration.md` 定义的是 Content OS 内部的卡片推理协议层。本文定义 open_llm_wiki 如何成为这层协议的知识编译引擎。

Runtime ownership 以 `content-os/docs/card_reasoning_wiki_design_implementation.md` §2.2 为准：

```text
open_llm_wiki 管卡片知识、规则、示例、失败案例、semantic units、task index 和质量巡检。
Content OS 管真实证据下的卡片实例、关系图、机会卡、动作卡、score、readiness 和业务报告。
```

因此，open_llm_wiki 可以生成和运营 `compiled_rules / context_packs`，但运行时 `business_object_cards / reasoning_card_graph / card_source_mapping / opportunity / action_quality_report` 仍由 Content OS 基于真实 artifacts 生成。

推荐关系：

```text
Card Reasoning Wiki source pages
→ export to open_llm_wiki purpose/schema/profiles/wiki pages
→ open_llm_wiki compiles semantic units / task index / quality report
→ import back as compiled rule candidates / review items / reasoning quality diagnostics
```

短期：

- Card Reasoning Wiki 规范仍保存在 Content OS `docs/specs` 和未来 `skills/core/card-reasoning-wiki/`。
- open_llm_wiki 作为外部知识工作台消费 Content OS 导出的项目。

长期：

- open_llm_wiki 可成为 Card Reasoning Wiki 的编辑、检索、lint、review 和发布工作台。
- Content OS 运行时只消费已审核的 compiled rules/context packs，不直接消费未审核 wiki 草稿。

## 8. 与 P1/P2 链路的关系

### 8.1 P1 机会发现

open_llm_wiki 可以帮助 P1：

- 把 evidence/finding/opportunity 解释成可读 wiki。
- 把 demand/scenario/audience/gap/reverse evidence 抽成 semantic units。
- 检查 opportunity claim 是否有 evidence/fact/sourceRef。
- 发现 proxy misuse 和 unsupported claim。

open_llm_wiki 不能：

- 直接生成 validated opportunity。
- 直接修改 `opportunityIdentityKey`。
- 直接修改 score gate。
- 用 wiki rule 替代 direct evidence。

### 8.2 P2 动作卡

open_llm_wiki 可以帮助 P2：

- 把 action_quality_report 编译成任务索引。
- 区分正式动作、补数任务、诊断任务、learning patch。
- 用 quality report 发现动作依据重复、对象不明确、验证指标缺失。
- 沉淀行业 action proof standard。

open_llm_wiki 不能：

- 直接把 task index 的任务变成 action card。
- 直接把 action quality 改成 `action_ready`。
- 用 strategy profile 替代 action-specific evidence。

## 9. 新品类适配中的使用方式

对新品类，例如 `入户地垫 / 201829521 / 家居饰品`：

Content OS 先完成：

```text
CategoryProfile
Trigger Keyword Plan
Shelf Collection Plan
Lane Taxonomy optional
EvidencePack
Findings
Opportunity
Action
Brief
L2 Eval
```

然后导出到 open_llm_wiki：

```text
purpose.md      说明新品类目标、证据边界、旧品类词泄露风险
schema.md       说明页面类型和 trace 字段
profiles        注入入户地垫 proof standard 和评估规则
raw artifacts   注入 Content OS JSON/MD summary
```

open_llm_wiki 输出：

- 入户地垫类目知识页。
- 机会推理页。
- 动作任务页。
- semantic units。
- task index。
- quality report。
- review items。

回流 Content OS 后只作为：

- reasoning quality diagnostics。
- category know-how rule candidates。
- failure book candidates。
- learning patch candidates。

## 10. 隐私、安全与权限边界

必须遵守：

- 不在 wiki 正文展示 tenantId、userId、接口 baseUrl、token、消费者用户 ID、red_id。
- sourceRef 可以存在于机器可读 manifest，但业务页面默认只展示摘要。
- open_llm_wiki 项目目录如果用于团队共享，必须先脱敏或接入权限控制。
- raw artifact 中如含用户昵称、评论、IP、店铺信息，必须按 Content OS `visibilityPolicy` 处理。
- 回流 importer 不执行 open_llm_wiki 生成的任意脚本或命令，只读 JSON/MD。

## 11. 质量指标

### 11.1 Export 质量

| 指标 | 公式 | 目标 |
|---|---|---|
| `artifactExportCoverageRate` | 已导出关键 artifact 数 / 应导出关键 artifact 数 | `>= 0.95` |
| `sourceRefCoverageRate` | 带 `content_os://` sourceRef 的导出条目数 / 导出条目总数 | `>= 0.95` |
| `profileGenerationPass` | purpose/schema/profiles 是否齐备 | `true` |
| `privacyRedactionPass` | 业务 wiki 正文是否隐藏 raw sensitive ids | `true` |

### 11.2 open_llm_wiki 编译质量

| 指标 | 公式 | 目标 |
|---|---|---|
| `wikiCompilePass` | ingest/compile 是否完成 | `true` |
| `semanticUnitCoverageRate` | 可映射 semantic units 数 / 应映射核心对象数 | `>= 0.80` |
| `taskIndexActionMatchRate` | 可追到 Content OS actionId 的 task 数 / formal action task 数 | `>= 0.90` |
| `qualityReportAvailable` | `.llm-wiki/quality-report.json` 是否存在 | `true` |

### 11.3 Import 质量

| 指标 | 公式 | 目标 |
|---|---|---|
| `importableSemanticUnitRate` | 可回流 semantic units 数 / semantic units 总数 | `>= 0.80` |
| `missingSourceRefCount` | 缺 sourceRef 的回流对象数 | `= 0` for formal card claim |
| `unsupportedClaimCount` | 无 evidence/fact/sourceRef 的事实 claim 数 | `= 0` |
| `proxyMisuseViolationCount` | proxy/context 被当作 direct demand 的次数 | `= 0` |
| `knowhowAsEvidenceViolationCount` | know-how 被当成事实证据的次数 | `= 0` |

## 12. 推荐任务包

### TP-OLW-1：Content OS artifact export contract

- scope：定义并生成 `content_os_export_manifest.json` 和 raw artifact mirror。
- inputs：Content OS artifact root。
- outputs：open_llm_wiki project `raw/content_os_artifacts/*`。
- metric：`artifactExportCoverageRate >= 0.95`，`sourceRefCoverageRate >= 0.95`。
- verify：检查 manifest、sha256、sourceRef、隐私字段。

### TP-OLW-2：purpose/schema/profile generator

- scope：从 Content OS specs、category profile、P1/P2 rules 生成 open_llm_wiki 项目配置。
- inputs：P1/P2 specs、category profile、lane taxonomy、action quality rules。
- outputs：`purpose.md`、`schema.md`、`SchemaProfile.yaml`、`ExpertGuidanceProfile.yaml`、`EvaluationProfile.yaml`、`StrategyProfile.yaml`。
- metric：`profileGenerationPass = true`。
- verify：静态检查必须包含 proofPower、signalRole、opportunityIdentityKey、actionEvidenceBundle、readiness。

### TP-OLW-3：open_llm_wiki ingest pilot

- scope：用一个 Content OS 项目导出物跑 open_llm_wiki ingest。
- inputs：TP-OLW-1/2 产物。
- outputs：`wiki/`、`.llm-wiki/semantic-units/index.json`、`.llm-wiki/task-index.json`、`.llm-wiki/quality-report.json`。
- metric：`wikiCompilePass = true`，`qualityReportAvailable = true`。
- verify：open_llm_wiki 项目可查询机会、动作、证据缺口。

### TP-OLW-4：semantic units importer

- scope：读取 semantic units 并映射到 Content OS reasoning cards / review candidates。
- inputs：`.llm-wiki/semantic-units/index.json`。
- outputs：`reasoning/open_llm_wiki_import_report.json`、`reasoning/business_object_cards.json` optional。
- metric：`importableSemanticUnitRate >= 0.80`，`unsupportedClaimCount = 0`。
- verify：每个 formal claim 有 sourceRef/evidenceRef/factRef。

### TP-OLW-5：task index importer

- scope：读取 task index，映射为动作 review、补数任务、诊断任务。
- inputs：`.llm-wiki/task-index.json`。
- outputs：`reasoning/open_llm_wiki_task_review.json`。
- metric：`taskIndexActionMatchRate >= 0.90`。
- verify：formal action task 必须追到 Content OS actionId；补数任务不得进入正式 action card。

### TP-OLW-6：quality report 回流

- scope：把 open_llm_wiki quality report 回流为 Content OS reasoning quality diagnostics。
- inputs：`.llm-wiki/quality-report.json`。
- outputs：`reasoning/card_reasoning_quality_report.json/md`。
- metric：`missingSourceRefCount = 0`，`proxyMisuseViolationCount = 0`。
- verify：质量问题只作为 diagnostic，不改 score/readiness。

### TP-OLW-7：Card Reasoning Wiki 发布闭环

- scope：把人工审核后的 semantic rules / failure cases 写入 Card Reasoning Wiki。
- inputs：import report、review items、人工审核结果。
- outputs：compiled rule candidates、failure book candidates、learning patches。
- metric：`knowhowAsEvidenceViolationCount = 0`。
- verify：未审核 wiki 草稿不得进入运行时 compiled rules。

### TP-OLW-8：新品类集成验收

- scope：以 `入户地垫 / 201829521` 跑完整 export → ingest → import → diagnostics。
- inputs：新品类 Content OS artifact root。
- outputs：open_llm_wiki 项目、Content OS reasoning diagnostics。
- metric：`categoryRuleLeakageCount = 0`，`privacyRedactionPass = true`。
- verify：wiki 中不泄露 `刘海/假发/高颅顶/遮白发` 等旧品类词，除非出现在历史对比文档的明确禁用词章节。

## 13. 实施顺序建议

推荐顺序：

```text
TP-OLW-1
→ TP-OLW-2
→ TP-OLW-3
→ TP-OLW-4 / TP-OLW-5
→ TP-OLW-6
→ TP-OLW-7
→ TP-OLW-8
```

第一阶段只做 Mode A：

```text
Content OS → open_llm_wiki
```

第二阶段做 Mode B：

```text
open_llm_wiki diagnostics → Content OS
```

第三阶段再讨论 Mode C：

```text
compiled context pack → Content OS LLM builder / validator
```

## 14. 与现有 P0/P1/P2 的依赖关系

推荐在 P0/P1/P2 当前主线之后接入。

最低前置：

- P0 lineage/freshness 可用。
- P1 EvidencePack 2.0、normalized_fact_matrix、insight_findings 可用。
- P2 action_quality_report 可用。

如果前置不齐：

- 可以先导出已有 artifact，但 manifest 必须标记缺口。
- open_llm_wiki 输出只能作为知识浏览，不参与回流诊断。

## 15. 验收清单

静态检查：

```bash
rg -n "content_os_to_open_llm_wiki_exporter|open_llm_wiki_to_content_os_importer|content_os_export_manifest|SchemaProfile|semanticUnitCoverageRate|taskIndexActionMatchRate|proxyMisuseViolationCount" \
  docs/specs/open_llm_wiki_content_os_integration_design.md
```

设计一致性检查：

- Content OS 仍是事实、机会、动作、评分的 source of truth。
- open_llm_wiki 负责知识编译和查询，不直接改业务结果。
- adapter 用 artifact contract 打通，不强耦合两个运行时。
- profile 生成包含 P1/P2 证据边界和动作边界。
- 回流产物默认是 diagnostic/review，不是正式机会或动作。
- 新品类验收必须检查旧品类词泄露和隐私脱敏。

后续实现验收：

- `artifactExportCoverageRate >= 0.95`
- `sourceRefCoverageRate >= 0.95`
- `profileGenerationPass = true`
- `wikiCompilePass = true`
- `semanticUnitCoverageRate >= 0.80`
- `taskIndexActionMatchRate >= 0.90`
- `unsupportedClaimCount = 0`
- `proxyMisuseViolationCount = 0`
- `knowhowAsEvidenceViolationCount = 0`
- `privacyRedactionPass = true`
