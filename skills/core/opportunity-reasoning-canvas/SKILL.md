---
name: opportunity-reasoning-canvas
description: "把机会链组合为画布版推理报告，输出 graph 机器版 + 折叠版 markdown/html，提供机会的场景→需求/趋势/视觉→机会→事实→GAP→动作链路。"
version: 0.1.0
author: "Content OS"
license: Proprietary
platforms: [macos, linux]
metadata:
  hermes:
    tags: [content-os, opportunity-reasoning, canvas]
    related_skills: [opportunity-reasoning-report, opportunity-card, opportunity-score-gate, opportunity-execution-blueprint, opportunity-action-plan, opportunity-expression]
---

# opportunity-reasoning-canvas

## 功能

将机会推理过程从多个离散产物（candidate_opportunity_cards / score_gate_result / execution_blueprint / opportunity_action_plan / expression / evidence_pack）汇聚成**推理画布**：

- **reasoning_canvas_graph.json** — 机器版图：nodes（场景/需求/趋势/视觉/机会/事实/GAP/动作） + edges（relationType 边） + adjacencyMap
- **reasoning_canvas_view.json** — 表达层 view model：固定 lanes、cards、detailSections、visibleEdges，供静态 HTML 渲染
- **reasoning_canvas_report.md** — 人话版卡片报告：同主行折叠 + 消歧后缀 + 推理链上溯
- **reasoning_canvas_report.html** — 静态可点击画布版：卡片 summary 展示标题 + 一句话摘要，点击展开结构化详情

## 设计决策

- **无 LLM**：纯数据聚合 + 模板渲染，不调用任何模型
- **向后兼容**：与 `opportunity-reasoning-report` 并存，后者 deprecation 留到下个 P 周期
- **事实/表达解耦**：`reasoning_canvas_graph.json` 是事实层，`reasoning_canvas_view.json` 和 HTML 是表达层，不改 score、gate、GAP 或 action 状态
- **固定链路**：默认画布按 场景 → 需求/趋势/视觉承诺 → 机会 → 用户/竞品/我方事实 → GAP → 动作 展示
- **卡片详情**：每张卡按卡片类型渲染结构化详情；动作卡展示七剑客、目标对象、具体动作、验收指标和 blocked 缺口
- **fold 规则**：同 (cardType, severity-or-scenario, primaryMessage) 折叠为主行 + details 子行；details 子行保留各自 sourceRef 后缀防止信息丢失
- **消歧后缀**：标题统一带 ` · <scenarioKey?> · <severity?> · <sourceRefShort?>` 防止视觉重复

## 输入

从 `artifact-root` 读取：

```
insight/candidate_opportunity_cards.json
opportunity/score_gate_result.json
blueprints/execution_blueprint_<opportunityId>.json  (N 个，按 opportunityId 遍历)
opportunity/opportunity_action_plan.json
expression/*_expression.json                          (7 个 skill)
evidence/evidence_pack.json
reasoning/demand_signals.json
reasoning/visual_hypotheses.json
reasoning/shelf_fit_report.json
reasoning/trend_signals.json
metrics/metric_matrix.json
```

## 输出

```
opportunity/reasoning_canvas_graph.json       graph schema v0.1.0
opportunity/reasoning_canvas_view.json        静态画布 view model
opportunity/reasoning_canvas_report.md        markdown 人话版
opportunity/reasoning_canvas_report.html      静态可点击画布版
```

## 契约

- `reasoning_canvas_graph.json` 必须通过 `validate_reasoning_canvas.py` 校验：
  - node id 唯一
  - edge from/to 可解析（指向有效 node）
  - 每个 action node 至少有一个 GAP 边（blocks）或 demand/visual/shelf 边（supports/derives_from）
  - 不允许 trend/visual/content 直接 → action（必须经过 opportunity）
  - blocks 边的目标 node 状态必须 ready=false
- qualityEval 复用 validator 结果：overallPass=true 表示 graph 结构有效，不表示业务无阻断
- `reasoning_canvas_view.json` 的 cardId 必须指向 graph node；visibleEdges 的 from/to 必须指向同一 opportunity canvas 中的 card
- 默认 HTML 可见区不得暴露 `hook_ / shot_ / detail_block_ / sourceRef / gapId / handoffId` 等工程 token；原始指针保留在折叠技术溯源中

## 依赖

- `skills/shared/gap_type_labels.json` — GAP 类型人话映射
- `skills/shared/reasoning_canvas_render_map.json` — 画布表达层文案映射
- `skills/shared/opportunity_report_render_map.json` — 复用动作素材、hook、detail block 等 enum 的业务标签

## 执行

```bash
python3 scripts/build_reasoning_canvas.py --artifact-root <path>
python3 scripts/validate_reasoning_canvas.py --artifact-root <path>
```

## E2E Runtime Cards

新品类 E2E 链路可以从 P1/P2 真实产物生成运行时业务对象卡和 source mapping：

```text
reasoning/business_object_cards.json
reasoning/reasoning_card_graph.json
reasoning/card_source_mapping.json
reasoning/card_reasoning_quality_report.json
reasoning/card_reasoning_quality_report.md
```

运行：

```bash
python3 scripts/build_runtime_card_artifacts.py --artifact-root <path>
python3 scripts/validate_runtime_card_artifacts.py --artifact-root <path>
```

边界：

- Content OS 生成运行时卡片实例、关系图和 source mapping。
- open_llm_wiki 只运营规则、wiki 页面、semantic units 和质量巡检。
- proxy/context 不得被映射成 direct demand。
- 行业 know-how 只能进入 ruleRefs/proof standard，不能当 evidenceRefs。

## open_llm_wiki Export

E2E-5 将当前 Content OS 项目快照导出成标准 open_llm_wiki project：

```text
open_llm_wiki_project/
  purpose.md
  schema.md
  SchemaProfile.yaml
  ExpertGuidanceProfile.yaml
  EvaluationProfile.yaml
  StrategyProfile.yaml
  raw/content_os_artifacts/content_os_export_manifest.json
  raw/content_os_artifacts/**/*
  wiki/index.md
  wiki/overview.md
```

运行：

```bash
python3 scripts/export_open_llm_wiki_project.py --artifact-root <path>
python3 scripts/validate_open_llm_wiki_export.py --artifact-root <path>
```

导出器只做格式转换、复制、索引和 sourceRef，不改机会分、gate 或 action readiness。

## 不在范围

- Phase 3 动态画布（Next app + Canvas Overlay）— 列入 P6
- Phase 4 动态执行联动 — 列入 P7
