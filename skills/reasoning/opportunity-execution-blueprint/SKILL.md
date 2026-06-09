---
name: opportunity-execution-blueprint
description: "Translate selected scored opportunity cards into pointer-only execution blueprints that downstream execution skills (title / image / detail / video / content / link-fission / new-product) consume directly."
version: 0.1.0
author: "Content OS"
license: Proprietary
platforms: [macos, linux]
metadata:
  hermes:
    tags: [content-os, reasoning, blueprint]
    related_skills: [opportunity-score-gate, opportunity-action-plan, parameter-pack-management]
---

# Opportunity Execution Blueprint

## Overview

Reasoning-side handoff layer between `opportunity-score-gate` and the execution skills. The blueprint stays category-agnostic: every text-shaped slot is a pointer back to upstream signals or an enumerated render key from `shared/visual_expression_render_map.json`. Category-specific copy only appears when the execution skills render the blueprint.

```text
score-gate result
+ candidate opportunity cards
+ demand signals / visual hypotheses / shelf fit report
+ resolvedParameterPack.visualExpressionPolicy
→ execution_blueprint.json          ← per-opportunity, per-scenario pointer struct
```

## When to Use

- After score-gate has produced `rankedOpportunityCards` with `scoreBand`.
- Before `opportunity-action-plan` (which is a thin handoff generator) and before any execution skill.
- When a single opportunity must be split across multiple downstream scenarios (e.g. shelf side vs content side, A/B per persona, separate per SKU).

Do not use it to render copy, generate images, or score opportunities.

## Inputs

```text
opportunity/score_gate_result.json                    required
insight/candidate_opportunity_cards.json              required
reasoning/demand_signals.json                         required
reasoning/visual_hypotheses.json                      required
reasoning/shelf_fit_report.json                       required
strategy/resolved_parameter_pack.json                 required
strategy/analysis_strategy_trace.json                 optional, attached to provenance
```

## Outputs

```text
blueprints/execution_blueprint.json                   per-run, contains all opportunity blueprints
```

## Run

```bash
python skills/reasoning/opportunity-execution-blueprint/scripts/build_execution_blueprint.py \
  --artifact-root <artifactRoot>

python skills/reasoning/opportunity-execution-blueprint/scripts/validate_execution_blueprint.py \
  --artifact-root <artifactRoot>
```

Both scripts only take `--artifact-root`. All inputs are discovered via fixed conventional paths under that root. Optional `--opportunity-id` selects a single opportunity for incremental runs.

## Blueprint Schema (Top Level)

```text
blueprintId
taskId
createdAt
inputRefs                 dict of upstream artifact paths
opportunityBlueprints[]   one per selected opportunity
materialGaps[]            per-opportunity gap list (gapType + sourceRef + missingFieldPath)
qualityEval               overallPass / score / issues / warnings
```

Per opportunity:

```text
opportunityId
sourceCardRef             insight/candidate_opportunity_cards.json#opportunity_001
scoreBand                 high | medium
gateDecision              from score_gate_result.baseGateDecision / clientAdjustedGateDecision
sideRouting               { shelfSide: bool, contentSide: bool }
scenarios[]               splits per side / persona / sku
sourceTrace               { signalIds, evidenceIds, policyTrace }
```

Per scenario (`scenarios[]`):

```text
scenarioId                <opportunityId>__<side>__<sliceKey>
side                      shelf | content
sliceKey                  audience / scene / sku / priceBand
slicePointer              { sliceType, sourceSignalId, evidenceIds }
firstScreen
  headlinePointer         { source: "demand", signalId, field: "desiredOutcome" }
  sublinePointer          { source: "shelf", signalId, field: "proofPoint" }
  objectionHookPointer    { source: "demand", signalId, field: "topObjection" }
shotList                  list of render-map keys, never raw text
detailPageBlocks          { moduleKey: "detail_block_*", pointers: [...] }
videoStoryboard
  storyboardEnums         { hookPattern, mustShow[], painPointFrameSeconds }
  beatsByPointer[]        each beat = pointer + render-map keys
contentScriptHints
  hookEnum                hook_*
  voiceEnum               voice_*
  scenePresetEnums        scene_*
  mustAvoidEnums          claim_*
linkFissionHints
  dimensionsActivated[]   dim_keyword / dim_price / dim_image / dim_audience / dim_scene / dim_selling_point
  splitRationalePointers  references demand / shelf signal that justifies each dimension
newProductHypothesis      optional; only when card carries new_product_validation action
  hypothesisStatement     short pointer-derived sentence
  validationGates         enumerated keys
sourceTrace               per scenario; identical shape as opportunity-level
```

`*Pointer` objects always carry `{source, signalId, field}`; downstream execution skills resolve them by reading the cited signal file and extracting the field. The blueprint never inlines the resolved string.

## Routing Rules

```text
sideRouting.shelfSide     true if score_gate.baseGateDecision != "reject" AND
                          shelf_fit_report has any matching skuFit entry
sideRouting.contentSide   true if demand_signals has at least one strong signal AND
                          visual_hypotheses has at least one consistent visualPromise

每条 opportunity 至少产出 1 个 scenario。无对应 side 时返回 sideRouting=false 并 materialGaps 标记。
```

## Slot-Filling Source Rules

```text
firstScreen.headlinePointer       demand.desiredOutcome 或 demand.painOrJob 二选一（强信号优先）
firstScreen.sublinePointer        shelf.priceBand / ownProductCoverage 中的可量化承诺
firstScreen.objectionHookPointer  demand.objections[0]
shotList                          按 visualExpressionPolicy.shelfSide.video.mustShow / contentSide.videoStoryboard.mustShow 取并集
detailPageBlocks                  按 visualExpressionPolicy.shelfSide.detailPage.modules 顺序
linkFissionHints.dimensionsActivated  按 evidenceChain 中可证明的维度过滤 dim_*
newProductHypothesis              仅在 candidate card 含 new_product_validation action 时生成
```

## materialGaps 触发

`materialGaps[].gapType` 唯一允许集 + 中文标签由
[../../../shared/gap_type_labels.json](../../../shared/gap_type_labels.json) 定义；
推理产物只写 `gapType / sourceRef / missingFieldPath / expectedSignalIds /
evidenceOverlap / severity`，不写 `description`。

```text
demand stage 解析 unresolved                gapType = "demand_signal_unresolved"
visual stage 解析 unresolved                gapType = "visual_signal_unresolved"
shelf  stage 解析 unresolved                gapType = "shelf_signal_unresolved"
visual_promise.missingEvidence 非空         gapType = "visual_proof_missing"
shelf_fit ownShelfFit ∈ {weak, missing}     gapType = "shelf_sku_missing"
sideRouting 全 false                         gapType = "side_routing_empty"
切片数量超 side 上限                         gapType = "over_split"
linkFissionHints 维度不足 2 个               gapType = "link_fission_dimensions_insufficient"
visualExpressionPolicy 三层全空              gapType = "visual_expression_policy_missing"
render-map 缺键                              gapType = "render_map_missing"
gateDecision == reject                       gapType = "gate_rejected"
```

`materialGaps` 不阻塞产物，但写入 quality 警告且会传染到下游 action-plan 的 handoff。

## Guardrails

- 蓝图脚本主体不出现品类语言（"假发 / 高颅顶 / 网底" 等）；只能用 signalId/render-map key。
- 蓝图永远不会自己发明 "热销卖点" 或 "种草话术" 字符串。
- 同一 opportunity 多场景时，每个 scenario 独立拥有自己的 sourceTrace 与 materialGaps。
- 蓝图不读 enterprise-specific evidence 字段，企业身份和合规走 resolvedParameterPack 已 traced 字段。
- 蓝图不重新打分；只引用 score-gate 已写入的 scoreBand 与 gateDecision。

## Effect Evaluation

Pass when:

- 每个 high/medium band opportunity 至少产出 1 个 scenario。
- 全部 pointer 在对应上游产物里可以解析（signalId 必须落在 `demand_signals / trend_signals / visual_hypotheses / shelf_fit_report` 中）。
- `shotList / hookEnum / voiceEnum / scenePresetEnums / mustAvoidEnums / dimensionsActivated` 全部命中 `shared/visual_expression_render_map.json` 已登记的枚举键。
- `qualityEval.overallPass=true` 当且仅当 issues 为空；warnings 不阻塞。
- 当三层 visualExpressionPolicy 都缺失时，`fallbackFlags.visualExpressionPolicyMissing` 必须出现在 sourceTrace 中。

## Support Files

- `references/strategy_enum.md` — render-map key allow-list per blueprint field
- `references/scenario_split_policy.md` — how to split into scenarios per side / sku / persona
- `templates/execution_blueprint.json` — blueprint schema template
