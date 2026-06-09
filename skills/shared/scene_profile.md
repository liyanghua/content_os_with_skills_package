# Scene Profile

场景 Profile 描述同一类目下不同经营场景的判断重点。

## SceneProfile

```json
{
  "sceneId": "string",
  "sceneName": "string",
  "businessObjective": "opportunity_discovery|new_product_incubation|content_strategy|product_diagnosis|price_optimization|competitor_monitoring|business_review",
  "primaryObjects": [],
  "requiredEvidenceTypes": [],
  "decisionOutputs": [],
  "evaluationFocus": []
}
```

## 场景迁移规则

- 商机洞察重视需求、趋势、竞争空档。
- 新品立项重视企业承接、供应链、风险 gate。
- 内容策略重视内容种草力、视觉证明、实验动作。
- 商品诊断重视货架承接、主图、SKU、价格带。
- 经营复盘重视历史实验、策略反馈和参数更新。