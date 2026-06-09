# Universal Taxonomy（跨行业通用分类协议）

行业默认 + 品类覆盖 + 租户覆盖三层资产共同支撑 reasoning 层"主逻辑不写品类语言"。本文件给出四套通用 taxonomy 的契约结构，所有品类按相同 schema 落地各自的 `category_profile.json`。

> 资产路径：`content_os/categories/<categoryId>/category_profile.json`
> 行业默认：`content_os/skills/strategy/parameter-pack-management/templates/industry_default_parameter_pack.json`
> 机器翻译表：`shared/visual_expression_render_map.json`

## 四套 taxonomy 总览

```text
demandTaxonomy            需求/痛点/购买理由分桶
trendTaxonomy             风格/工艺/品类增长方向分桶
visualPromiseTaxonomy     视觉承诺与表达分桶（送给 visual-demand-probe）
shelfFitTaxonomy          货架结构与占位分桶（送给 shelf-fit-analysis）
```

可选第五套：

```text
opportunityThemeTaxonomy  机会主题分桶；缺省时由前四套自动派生
```

## 共用结构

每个 taxonomy 元素都遵循统一对象：

```json
{
  "key": "snake_case_unique_id",
  "label": "人类可读名（中文短语，仅用于报告）",
  "tier": 1,
  "parentKey": null,
  "synonyms": ["同义关键词", "用户语料"],
  "factTypes": ["explicitPain", "purchaseIntent"],
  "guardrails": ["不允许医疗承诺"],
  "renderMapKeys": ["shot_close_up", "scene_morning_rush"]
}
```

字段约定：

```text
key             跨 taxonomy 唯一；reasoning 主脚本只见 key，不见 label
label           只在 expression / 报告 / 卡片层使用
tier            1 大类 / 2 子类 / 3 细分（不强制 3 层）
parentKey       支持单亲层级
synonyms        证据匹配的关键词扩展，evidence-pack 与 reasoning 用它做对齐
factTypes       该类目允许的 fact type 白名单，约束 evidence 流向
guardrails      该类目级别的禁区
renderMapKeys   引用 visual_expression_render_map.json 的枚举键，进入 blueprint
```

`renderMapKeys` 的存在保证：reasoning → blueprint 的链路只跑枚举键，行业语言只在 expression 落地。

## demandTaxonomy

按购买理由分桶，是 demand-analysis 的核心字典。

```text
tier1（示例命名空间，不是行业绑定）
  appearance_modifier             外观修饰类
  efficiency_helper               效率工具类
  scene_dressing                  场景装扮类
  protection_alternative          保护替代类
  trial_low_risk                  低风险试新类
tier2 / tier3                     由各品类按 tier1 命名空间自由细分
```

`category_profile.json.demandTaxonomy[].factTypes` 必须出现在 `shared/evidence_taxonomy.md` 列表内，否则 evidence-pack 拒绝消费。

## trendTaxonomy

聚焦"什么风格/工艺/价位段在涨"，是 trend-insight 的字典。

```text
metricChannels[]                  必填  每条 trend key 标注观察窗口
  channel                         search / shelf / content / community
  windowDays                      14 / 30 / 90
  minSampleSize                   防止噪声
  fallback                        缺数据时的退让策略
```

trend item 形态：

```json
{
  "key": "minimal_natural_curl",
  "label": "极简自然卷",
  "tier": 2,
  "parentKey": "natural_style",
  "metricChannels": [
    {"channel": "content", "windowDays": 30, "minSampleSize": 50}
  ],
  "synonyms": ["自然卷", "微卷"],
  "factTypes": ["contentEngagement", "transactionEvidence"],
  "guardrails": []
}
```

## visualPromiseTaxonomy

visual-demand-probe 的字典；强调"视觉只能证明视觉承诺"，不允许直接结论需求。

```json
{
  "key": "promise_volume_top",
  "label": "高颅顶/蓬松感",
  "tier": 2,
  "synonyms": ["高颅顶", "头顶蓬"],
  "factTypes": ["visualPromise"],
  "guardrails": ["不能单独证明真实需求"],
  "renderMapKeys": ["shot_close_up", "shot_before_after"]
}
```

`factTypes` 限定为 `visualPromise / proofPattern` 之一，禁止直接接 `purchaseIntent`。

## shelfFitTaxonomy

shelf-fit-analysis 的字典；按"货架可承接结构"分桶。

```json
{
  "key": "shelf_band_mid_premium",
  "label": "中高端价格带",
  "tier": 2,
  "parentKey": "price_band",
  "synonyms": [],
  "factTypes": ["transactionEvidence", "ownProductCoverage"],
  "guardrails": ["缺自有商品时不输出具体动作"]
}
```

强制字段：每个 shelfFit key 至少绑定一个 `transactionEvidence` 或 `ownProductCoverage` 类型的 fact type，否则不进入评分。

## 三层 override 合并

```text
industry default                 通用大类 + 通用 fact type 白名单
category override                按品类细化 tier2 / tier3 + synonyms + renderMapKeys
tenant override                  企业语言、品牌禁区、内部别名（不进入对外报告）

合并算法
  按 key 主键深度合并；同 key 则 tenant > category > industry
  数组字段（synonyms / factTypes / renderMapKeys）用 union；如要覆盖必须显式 "<key>__replace": true
  guardrails 永远 union，不允许删除上层 guardrail
```

## 与 reasoning 主逻辑的边界

```text
demand-analysis              只读 key / synonyms / factTypes / guardrails
trend-insight                同上 + metricChannels
visual-demand-probe          同上 + renderMapKeys
shelf-fit-analysis           同上

允许行为                      按 synonyms 聚合 evidence；按 factTypes 校验来源；按 guardrails 拒绝结论
禁止行为                      把 label 当字典；把 tier1 名当业务规则；硬编码品类专属 key
```

## 验收

```text
[ ] 任何品类的 category_profile.json 都按本契约提供四套 taxonomy
[ ] reasoning 脚本中检索不到品类专有 label 字面量
[ ] taxonomy 的 factTypes 全部命中 shared/evidence_taxonomy.md
[ ] override 合并产物 traced 在 resolved_parameter_pack.policyTrace.taxonomy
[ ] 缺品类时 fallback 到 industry default 并标记 fallbackFlags.categoryProfileMissing
```
