# Visual Expression Policy（中性视觉规范层）

`visualExpressionPolicy` 把"货架侧 vs 内容侧"的视觉/视频/详情表达约束抽成行业默认 + 品类覆盖 + 租户覆盖三层资产，由 `parameter-pack-management` 解析。Reasoning 层只引用枚举键，Expression 层渲染成可读策略。Skill 主逻辑不写品类语言。

## 为什么要分两侧

```text
货架侧 shelfSide      转化效率优先：白底、商品占比、标题字数、信息密度、合规
内容侧 contentSide    种草触达优先：前 3 秒钩子、痛点帧、真实使用场景、避免硬广术语
共同点                只描述"约束 + 必含元素"，不写"具体广告语 / 镜头脚本"
```

## 三层资产链路

```text
industry default                                行业默认（开源、跨品类）
  skills/strategy/parameter-pack-management/templates/industry_default_parameter_pack.json
    └─ visualExpressionPolicy.{shelfSide, contentSide}

category override                               按品类拍摄/构图/文案约束
  categories/<categoryId>/visual_expression_policy.override.json

tenant override                                 企业品牌/合规/视觉资产
  tenants/<tenantId>/overrides/visual_expression_override.json

resolver leaf-merge                             industry → category → tenant 深度合并
  → resolved_parameter_pack.visualExpressionPolicy
  → policyTrace.visualExpressionPolicy[ruleId] = "industry|category|tenant"
  → fallbackFlags.visualExpressionPolicyMissing 当三层全空时置 true
```

合并策略只做叶子覆盖，不做数组拼接。`mustShow / mustAvoid` 等列表如需"叠加"，必须显式声明 `<key>__append: true`。

## 核心字段（Schema）

```json
{
  "shelfSide": {
    "heroImage": {
      "whiteBackground": true,
      "productOccupancyMin": 0.55,
      "headlineCharLimit": 8,
      "mustShow": ["<enumeratedKey>"],
      "mustAvoid": ["<enumeratedKey>"]
    },
    "skuVariants": {
      "minSkuCount": 3,
      "differentiationDimensions": ["keyword", "price", "image", "audience", "scene", "selling_point"]
    },
    "video": {
      "maxSeconds": 30,
      "mustShow": ["<enumeratedKey>"],
      "captionPolicy": "platformCompliant"
    },
    "detailPage": {
      "modules": [
        "detail_block_selling_proof",
        "detail_block_material_struct",
        "detail_block_objection_q",
        "detail_block_review_proof"
      ],
      "blockOrderPolicy": "fixed | flexible"
    },
    "compliance": {
      "forbiddenPhrasesRef": "<schemaRef>",
      "regulatedClaims": ["medical", "permanent_effect"]
    }
  },
  "contentSide": {
    "videoStoryboard": {
      "maxSeconds": 30,
      "hookFrameSeconds": 3,
      "painPointFrameSeconds": [0, 3],
      "mustShow": ["<enumeratedKey>"],
      "mustAvoid": ["<enumeratedKey>"]
    },
    "script": {
      "hookPattern": "hook_pain_resonance | hook_before_after | hook_question_trap",
      "languageRegister": "register_casual_zh_cn",
      "mustAvoid": ["claim_medical_promise", "claim_permanent_effect"]
    },
    "audienceFraming": {
      "anchorVoices": ["voice_self_talk", "voice_peer_talk", "voice_expert_talk"],
      "scenePresets": ["scene_morning_rush", "scene_business_trip", "scene_date_prep"]
    }
  }
}
```

字段值原则：

```text
布尔/数值/字符串      规则本体，可直接驱动表达
list of enumeratedKey 仅出枚举键；中文短语由 visual_expression_render_map.json 翻译
"<schemaRef>"         指向 shared/ 文档的契约引用，禁止内联长文
```

## 与 Parameter Pack 的关系

```text
parameter pack 已有
  dimensionWeights / factWeights / thresholds / gateRules / fallbackPolicy
本规范新增 leaf
  visualExpressionPolicy.shelfSide
  visualExpressionPolicy.contentSide

resolver 行为
  缺 industry 默认 → fallbackFlags.visualExpressionPolicyMissing = true
  缺 category 覆盖 → policyTrace 标记 "industry"
  缺 tenant 覆盖   → policyTrace 标记前一层
```

## 与 Reasoning / Blueprint / Expression 的关系

```text
reasoning(demand/visual/shelf)   不读 visualExpressionPolicy；只产 evidence + signal
opportunity-execution-blueprint  读 resolved_parameter_pack.visualExpressionPolicy
                                 把约束转成 firstScreen / shotList / detailPageBlocks 等指针
execution/* 七剑客               消费 blueprint，按枚举键查 render_map 翻成中文交付
```

约束自上而下流动，语言只在 expression 层落地。

## Guardrails

```text
不允许在 reasoning 主脚本里出现 "高颅顶 / 油头 / 网底" 等品类语言
不允许在 visualExpressionPolicy 资产里出现自由文案
mustShow / mustAvoid 必须是 render_map 已登记的枚举键
租户合规字段（forbiddenPhrasesRef）只增不删；删除属高风险变更
```

## 验收

```text
[ ] industry_default_parameter_pack.json 含 visualExpressionPolicy.{shelfSide, contentSide}
[ ] resolver 输出 resolved_parameter_pack.visualExpressionPolicy 与 policyTrace.visualExpressionPolicy
[ ] 缺三层全空时 fallbackFlags.visualExpressionPolicyMissing = true
[ ] blueprint 产物中所有视觉相关字段只引用枚举键
[ ] expression 输出文本中不直接出现 "<enumeratedKey>" 字面量
```
