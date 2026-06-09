# Hermes P2 双质量验收说明

## 目标

本验收用于确认 Content OS 机会洞察链路已经从“validator 表面通过”升级为“执行闭环可解释”：

- `execution_blueprint.qualityEval` 判断蓝图结构是否有效。
- `opportunity_action_plan.qualityEval` 判断执行链是否存在真实阻断。
- execution brief 可以从 handoff 反查到五维信号和 material gap。
- 人读报告能看出机会卡和动作卡质量提升。

固定样例：

```text
artifactRoot=/Users/yichen/Desktop/OntologyBrain/content_os/projects/wig_bangs_validation/opportunity_tasks/g1_insight_validation
```

## Hermes 执行步骤

从 `opportunity/score_gate_result.json` 已存在开始：

```bash
cd /Users/yichen/Desktop/OntologyBrain/content_os

python3 skills/reasoning/opportunity-execution-blueprint/scripts/build_execution_blueprint.py \
  --artifact-root projects/wig_bangs_validation/opportunity_tasks/g1_insight_validation
python3 skills/reasoning/opportunity-execution-blueprint/scripts/validate_execution_blueprint.py \
  --artifact-root projects/wig_bangs_validation/opportunity_tasks/g1_insight_validation

python3 skills/core/opportunity-action-plan/scripts/build_opportunity_action_plan.py \
  --artifact-root projects/wig_bangs_validation/opportunity_tasks/g1_insight_validation
python3 skills/core/opportunity-action-plan/scripts/validate_opportunity_action_plan.py \
  --artifact-root projects/wig_bangs_validation/opportunity_tasks/g1_insight_validation
```

然后依次生成并验证 7 个 execution brief：

```bash
for sk in title-optimizer main-image-spec detail-page-builder video-storyboard content-script link-fission-planner new-product-validation; do
  underscored="${sk//-/_}"
  python3 "skills/execution/$sk/scripts/build_${underscored}_brief.py" \
    --artifact-root projects/wig_bangs_validation/opportunity_tasks/g1_insight_validation
  python3 "skills/execution/$sk/scripts/validate_${underscored}_brief.py" \
    --artifact-root projects/wig_bangs_validation/opportunity_tasks/g1_insight_validation
done
```

## 双质量判读

g1 是 blocked smoke，不要求 action-plan 业务全绿：

| 产物 | 期望 | 判读 |
| --- | --- | --- |
| `blueprints/execution_blueprint.json` | `qualityEval.overallPass=true` | 蓝图结构、pointer、五维 trace、scoreSnapshotRef 有效 |
| `opportunity/opportunity_action_plan.json` | `qualityEval.overallPass=false` | 存在真实阻断，不是假绿 |
| `opportunity_action_plan.qualityEval.derivation` | `b1_superset` | 执行质量由 gapImpactGraph + handoff 状态派生 |
| blocked handoff | 有 `blockedReasons` 和 `materialGapRefs[].gapId` | 可反查到 rollup、gapImpactGraph、brief |
| ready handoff | required dimensions 可解析 | 能从 `decisionContextRoot` 回到五维 trace |

补充 all-ready 分支：

```bash
python3 skills/examples/cross-tenant-smoke/tenant_c_all_ready/case_f_all_ready_smoke.py \
  --upstream projects/wig_bangs_validation/opportunity_tasks/g1_insight_validation \
  --work /private/tmp/content_os_case_f_acceptance/work
```

期望：blueprint/action-plan 都 `overallPass=true`，所有 handoff 为 `ready`，`materialGapsRollup` 为空。

## 机会卡与动作卡质量对照

| 维度 | 旧 baseline | P2 新链路 | 验收标准 |
| --- | --- | --- | --- |
| 机会质量 | 主要能看到机会结论和部分证据 | 机会能反查评分卡和需求、趋势、视觉、关键指标、货架五维信号 | `scoreSnapshotRef` 和 `fiveDimensionTrace` 可解析 |
| 动作卡可执行性 | action-plan 容易停留在建议文本 | 每个 handoff 指向明确 execution skill、输入 slice、required/context dimensions | brief validator 通过，ready item 不带空 pointer |
| 阻断诚实度 | 缺材料可能被文案掩盖 | high+blocks material gap 会派生 blocked handoff | g1 `overallPass=false` 且 gapId 可反查 |
| 企业适配度 | 容易把天空树/假发样例写进逻辑 | tenant/category 只通过配置影响输出 | cross-tenant smoke 只改配置，不改 `skills/*` |
| 报告可读性 | 人读报告不易看出证据链 | Markdown/HTML 展示 scoreSnapshotRef、五维覆盖、traceCoverage、gapId | 业务验收可直接定位“为什么做/为什么不能做” |

## 失败信号

- action-plan validator 只给 warning 但退出码为 0，且 warning 是 `qualityEval` 漂移。
- brief validator 只检查字段存在，不能发现 `decisionContextRef` 或 `fiveDimensionTraceRef` 断链。
- ready brief item 的 required dimension 是 `qualityStatus=missing`。
- blocked item 的 `materialGapRefs[].gapId` 不在当前 handoff 的 `mode=blocks` gapImpactGraph 边上。
- 报告里看不到 `scoreSnapshotRef`、`fiveDimensionTrace`、`traceCoverage`、`gapId`。
