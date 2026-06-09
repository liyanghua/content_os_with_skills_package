# 新品类接入清单（Category Onboarding Checklist）

接入新品类到 Content OS 时，目标是只改 `content_os/categories/<categoryId>/` 下的资产，不改任何 `skills/*/scripts/*.py`。

## 前置条件

- 已知品类 ID（categoryId 推荐用平台叶子类目英文 slug 或数字 ID）
- 已盘点 demand / trend / visual / shelf 四套 taxonomy（通常来自历史项目或客户访谈）

## 步骤

```text
1. 建目录
   mkdir -p content_os/categories/<categoryId>

2. 写 category_profile.json（必填）
   - categoryId / categoryName / industryId
   - demandTaxonomy.painTypes / demandTypes
   - trendTaxonomy.trendDimensions
   - visualPromiseTaxonomy.visualPromiseTypes / proofContentPatterns
   - shelfFitTaxonomy.shelfFields / skuFitFields
   - opportunityThemeTaxonomy（推荐）

3. 写 category_best_parameter_pack.json（可选）
   - dimensionOverrides / factOverrides / thresholdOverrides
   - 缺则 fallback 到 industry_default_parameter_pack.json

4. 写 visual_expression_policy.override.json（可选）
   - 品类级拍摄/构图覆盖（如美妆需特殊色管，3C 需 360° 旋转）

5. 校验
   - 跑现有 examples/ 回归
   - resolved_parameter_pack.json 应正确合并行业默认 + 本品类 + 任一 tenant 覆盖
```

## 必填确认

```text
[ ] category_profile.json 包含 4 套 taxonomy 中至少 demand + visual + shelf
[ ] industryId 与 industry_default_parameter_pack.industryId 一致
[ ] opportunityThemeTaxonomy.themeAnchors 至少 2 个（避免 fallback 到通用 merge）
[ ] visual_expression_policy.override.json（若存在）通过 visual_expression_policy.md schema
[ ] resolved_parameter_pack.fallbackFlags.categoryStrategyFallback = false
```

## 反例

```text
×  在 category_profile.json 写入企业自有品牌名
×  在 category_best_parameter_pack.json 写入企业 gate override
×  把品类术语硬编码进 demand-analysis / visual-demand-probe / shelf-fit-analysis 脚本
×  在 evidence-pack USABLE_FOR 字典里加品类专属 evidence type（应改 evidence taxonomy）
```

## 常见坑

- **industryId 缺失会静默 fallback**：必须在 category_profile.json 顶层显式写 industryId，resolver 才能跨行业切换。
- **themeAnchors 太少**：少于 2 个会导致 insight-report 默认走 merge_to_primary，跨场景机会被合并。
- **shelfFitTaxonomy 缺失**：shelf-fit-analysis 没有判定字段时会全量降级，整条货架链失真。