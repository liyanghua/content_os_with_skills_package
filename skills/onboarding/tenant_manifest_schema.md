# Tenant Manifest Schema

`tenant_manifest.json` 是新企业接入到 Content OS 的唯一入口。它把"企业带来的原始策略文档 + 业务规则 + 视觉/品牌覆盖"折叠成一份配置文件，由 `client-opportunity-policy` 与 `parameter-pack-management` 两个脚本统一消费。

接入新企业时只改 `content_os/tenants/<tenantId>/` 下的资产，不允许改 `skills/*/scripts/*.py`。

## 文件位置

```text
content_os/tenants/<tenantId>/
  tenant_manifest.json            必填：本文件
  raw_docs/                       必填：客户原始策略文档（不规定文件名）
    *.md
  overrides/                      可选：企业覆盖资产
    visual_expression_override.json
    gate_overrides.json
    enterprise_profile.json
```

`tenant_manifest.json` 中所有 `path` 字段都相对于 `content_os/tenants/<tenantId>/` 解析。

## Top-level 字段

```text
tenantId                  string    必填  企业唯一 ID（小写下划线）
tenantName                string    必填  企业展示名
version                   string    必填  manifest 版本
rawDocs[]                 array     必填  原始文档清单
policyRuleBindings[]      array     必填  规则绑定，至少 1 条 productDecision，至少 1 条 linkFission（若客户有该方法论）
visualTaxonomyBindings[]  array     可选  视觉规则抽取绑定
guardrailsExtra[]         array     可选  企业额外 guardrail 句子
requiredConclusions[]     array     可选  客户要求的最终结论清单
inferenceTasks[]          array     可选  客户要求的推理任务清单
categoryRefs[]            array     必填  本企业关联的 categoryId 列表（指向 content_os/categories/<id>/）
visualExpressionOverrideRef  string 可选  指向 overrides/visual_expression_override.json
gateOverridesRef          string    可选  指向 overrides/gate_overrides.json
enterpriseProfileRef      string    可选  指向 overrides/enterprise_profile.json
```

## rawDocs 项

```text
alias            string    必填  文档别名，policyRuleBindings.extractFrom 通过该别名引用
path             string    必填  相对 tenant 根目录的 markdown 路径
description      string    可选  文档用途说明
```

`alias` 必须在 manifest 内唯一。若客户后续替换某文档（例如换了一份"链接裂变方法论"），只需保持 `alias` 不变、替换 `path` 指向，规则无需重写。

## policyRuleBindings 项

```text
ruleId                   string    必填  规则 ID（小写下划线，例如 rule_modify_existing_product）
ruleType                 enum      必填  见 policy_rule_dictionary.json#/ruleTypes
recommendedActionType    enum      必填  见 policy_rule_dictionary.json#/recommendedActionTypes
trigger                  string    必填  规则触发条件的人话描述
extractFrom[]            array     必填  rawDocs.alias 列表，决定从哪些文档抽取摘录
matchKeywords[]          array     必填  关键词列表，用于在文档中定位 sourceExcerpt
dimensionDictRef         string    可选  当 ruleType=linkFission 时，引用维度字典 JSON pointer
```

允许的 `ruleType` 枚举集合由 `onboarding/templates/policy_rule_dictionary.template.json` 定义，目前包含：
`productDecision` / `linkFission` / `contentValidation` / `priceBandAdjustment` / `shelfRepair` / `newProductIncubation`。

允许的 `recommendedActionType` 集合：
`modify_existing_product` / `new_product_validation` / `link_fission_test` / `content_validation` / `price_band_adjustment` / `shelf_repair`。

二者的合法组合关系也在 `policy_rule_dictionary.template.json` 中以矩阵形式给出。`build_client_opportunity_policy.py` 校验该约束。

## visualTaxonomyBindings 项

```text
label             string    必填  视觉规则展示名
extractFrom       string    必填  rawDocs.alias，单值
matchKeyword      string    必填  关键词（用于定位摘录）
```

如果客户没有视觉策略文档，整段省略；脚本会写空数组，并在 `qualityEval.warnings` 标记 `visualTaxonomyMissing`。

## overrides

```text
visual_expression_override.json
  shelfSide   { whiteBackground, productOccupancy, headlineCharLimit, ... }
  contentSide { hookFrameSeconds, painPointFrameSeconds, ... }

gate_overrides.json
  [
    { "gate": "<gateId>", "action": "activate|tighten" }
  ]

enterprise_profile.json
  enterpriseId
  enterpriseName
  enterpriseIdentity { ownBrandNames, ownShopNames, ... }
```

`gate_overrides.json` 不允许 `deactivate` 高风险 gate（`noDemandEvidence` / `weakDataQuality` / `complianceRisk` / `promiseProofGap`）；resolver 会强制忽略并写入 trace。

## 字段消费关系

```text
tenant_manifest.json
  ├─ rawDocs[]                      → client-opportunity-policy 抽取摘录
  ├─ policyRuleBindings[]           → client-opportunity-policy 生成 policyRules
  ├─ visualTaxonomyBindings[]       → client-opportunity-policy 生成 visualDemandRules
  ├─ guardrailsExtra[]              → client-opportunity-policy guardrails 追加
  ├─ requiredConclusions / inferenceTasks → client-opportunity-policy 直拷
  ├─ categoryRefs[]                 → industry-opportunity-brain 路由 + parameter-pack-management
  ├─ visualExpressionOverrideRef    → parameter-pack-management resolver leaf-merge
  ├─ gateOverridesRef               → parameter-pack-management resolver activeGates
  └─ enterpriseProfileRef           → parameter-pack-management resolver enterpriseIdentity
```

## 校验

`client-opportunity-policy` 脚本启动时执行：

```text
1. tenantId 非空，与目录名一致
2. 至少 1 条 productDecision rule
3. 每条 rule 的 extractFrom 在 rawDocs.alias 集合内
4. 每条 rule 的 (ruleType, recommendedActionType) ∈ 字典合法组合
5. categoryRefs[] 中每个 id 在 content_os/categories/ 下存在
6. 所有 ref*.json 文件可读
```

任一失败时不生成 `client_opportunity_policy.json`，并在 `qualityEval.issues` 写入失败原因。