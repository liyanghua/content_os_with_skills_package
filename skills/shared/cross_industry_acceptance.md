# Cross-industry Acceptance（跨行业通用化验收）

衡量"商机洞察技能包"是否真的跨行业可用，不靠看代码，靠跑回归看产物。本文档定义统一的回归集与产物级断言，所有 examples/ 跨品类样例都按本表跑。

## 回归集组织

```text
content_os/skills/examples/
  cross-category-validation/
    wig_*.example.json                       现有，发型品类
    children_desk_mat_*.example.json         现有，儿童家居品类
    <third_category>_*.example.json          新增，建议小厨电品类做第三个验收锚

content_os/tenants/<tenantId>/
  examples_smoke/                            可选，租户专属脱敏冒烟集
```

每个 example 至少包含：

```text
category_profile.example.json
parameter_pack.example.json
expected_chain_artifacts.json                列出本品类预期产物路径与关键字段断言
```

## 三类断言

### A. 产物覆盖（必有）

```text
strategy/resolved_parameter_pack.json
strategy/analysis_strategy_trace.json
reasoning/demand_signals.json
reasoning/trend_signals.json
reasoning/visual_hypotheses.json
reasoning/shelf_fit_report.json
reports/insight_report.json
opportunities/candidate_opportunity_cards.json
opportunities/opportunity_evaluation_matrix.json
gates/score_gate_result.json
blueprints/execution_blueprint.json
plans/opportunity_action_plan.json
```

### B. 中性化（绝不出现）

`reasoning / strategy / blueprint / handoff` 产物中不允许出现以下字面量：

```text
- 品类语言       "假发 / 高颅顶 / 网底 / 暗发际线 / 油头" 等
- 客户名         "天空树 / sky_tree" 等
- 店铺/品牌名    出现位置仅限 enterpriseProfile 与 ownIdentity 字段
- 视觉枚举键裸露 expression 报告中不得出现 "shot_*"/"hook_*"/"scene_*" 原值
- 文档路径硬编码 不得出现 "content-os/docs/clients_policy/<file>" 字面量
```

跨品类回归脚本以 grep 黑名单方式扫描这些产物。

### C. 链路反查（必通）

```text
score_gate_result.gateDecisions[].traceTo                指向至少一个 candidate card
candidate_opportunity_cards[].evidenceChain.{demand,visual,shelf}.signalIds
                                                        每个 signalId 在对应 reasoning 产物里可解
execution_blueprint.scenarios[].sourceTrace             指向 candidate cardId + signalIds + policyTrace
opportunity_action_plan.executionHandoffs[].blueprintRefs   指向 blueprint scenarioId
materialGaps[].source                                   有缺项时给出可操作的补集来源（gapType 取自 shared/gap_type_labels.json）
```

## 资产侧限制（仅可改资产）

按计划要求，跨行业/跨企业 onboarding **只允许**改以下文件，不允许改 `skills/`：

```text
content_os/categories/<categoryId>/
  category_profile.json                    必填
  category_best_parameter_pack.json        可选
  visual_expression_policy.override.json   可选
  visual_taxonomy.override.json            可选

content_os/tenants/<tenantId>/
  tenant_manifest.json                     必填
  raw_docs/*.md                            必填（manifest 指向）
  overrides/visual_expression_override.json    可选
  overrides/visual_taxonomy.override.json      可选
  overrides/gate_overrides.json                可选
  overrides/enterprise_profile.json            可选
```

回归脚本会在跑完链路后做 `git status`，只允许变动出现在以上目录与 `projects/<runId>/`。

## 验收等级

```text
L0  能跑通                  全链工具调用零异常返回
L1  契约对齐                A 类产物全部存在；schema validator 通过
L2  跨行业中性               B 类断言全部为 false（即上述黑名单字面量未出现）
L3  链路反查通过             C 类断言全部可解；至少 80% 卡片 sourceTrace 完整
L4  跨企业互不污染           换 tenant 后产物 diff 仅出现在 enterpriseProfile / tenantOverrides 派生字段
L5  可重入                   重新跑同一 runId 产物字节级一致（除时间戳与 createdAt）
```

新行业接入要求达到 L3，新企业接入要求达到 L4，发版基线要求达到 L5。

## materialGaps 与 fallbackFlags

```text
fallbackFlags.categoryProfileMissing       品类资产缺失，已 fallback industry default
fallbackFlags.visualExpressionPolicyMissing 三层视觉表达资产全空
fallbackFlags.tenantManifestMissing         未提供 tenant manifest
fallbackFlags.enterpriseProfileMissing      未提供 enterprise profile
materialGaps[].gapType                      唯一允许集 + 中文标签来源：
                                            shared/gap_type_labels.json
                                            （示例：render_map_missing /
                                             visual_expression_policy_missing /
                                             shelf_sku_missing /
                                             *_signal_unresolved）
```

任何 fallback / gap 必须出现在 `analysis_strategy_trace.json`。L3 验收要求 trace 中的 fallback 数量与 plan 摘要一致，避免静默回退。

## 自动化骨架（建议落地）

```text
scripts/run_cross_category_smoke.py        遍历 examples/cross-category-validation/*；按品类与租户笛卡尔积跑全链
scripts/assert_no_blacklist.py             B 类黑名单扫描器；输入：产物根、黑名单
scripts/assert_link_traceability.py        C 类反查器；输入：产物根；输出：可解率 + 缺项明细
scripts/assert_no_skill_change.py          确认 git status 中 skills/* 无修改
```

不要求一次性全部落地；先有 examples 与断言文档，回归脚本随 batch 3 后实装。

## 与 cross_industry_enterprise_onboarding.md 的关系

```text
cross_industry_enterprise_onboarding.md     描述"什么资产可以替换、什么主逻辑不能改"
cross_industry_acceptance.md（本文）         描述"如何用产物级断言衡量上者落实情况"
两者必须一起更新；任一文档单独修改视为协议漂移
```