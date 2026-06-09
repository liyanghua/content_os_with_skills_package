# Data Source Profile

数据源 Profile 定义不同来源能支持什么判断，以及不能支持什么判断。

## DataSourceProfile

```json
{
  "sourceId": "string",
  "sourceType": "content_platform|comment_qa|commerce_platform|own_product|enterprise_strategy|historical_experiment|manual_upload",
  "reliability": "low|medium|high",
  "usableFor": [],
  "limitations": [],
  "collectionTool": "string|null",
  "normalizationRuleRef": "string|null"
}
```

## 来源角色

```text
内容平台：内容种草、趋势扩散、视觉表达
评论 / 问大家：真实需求、痛点、疑虑
竞品商品：货架承接、价格带、SKU、竞争空档
自有商品：企业承接力、库存、价格带、卖点能力
企业策略：品牌边界、风险偏好、经营目标
历史实验：企业策略校准、参数更新、失败模式
```