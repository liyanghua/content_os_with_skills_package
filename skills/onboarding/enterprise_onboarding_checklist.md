# 新企业接入清单（Enterprise Onboarding Checklist）

接入新企业到 Content OS 时，目标是只改 `content_os/tenants/<tenantId>/` 下的资产，不改任何 `skills/*/scripts/*.py`。

## 前置条件

- 客户至少提供 1 份 markdown 策略文档；docx/pdf 需先转为 markdown 再放入 `raw_docs/`。
- 已知客户主要业务品类（categoryId），且品类 profile 已存在或一并新建。

## 步骤

```text
1. 建目录
   mkdir -p content_os/tenants/<tenantId>/raw_docs
   mkdir -p content_os/tenants/<tenantId>/overrides

2. 复制原始文档
   cp 客户提供的 *.md → raw_docs/
   保留客户原始文件名；视觉/链接裂变等子主题可建子目录

3. 基于 tenant_manifest.template.json 创建 tenant_manifest.json
   - tenantId / tenantName 填写
   - rawDocs[] 列出每份 md 并取 alias
   - policyRuleBindings[] 至少 1 条 productDecision；其余按客户文档内容选填
   - visualTaxonomyBindings[] 若有视觉策略文档则填写
   - categoryRefs[] 必填，至少 1 个

4. （可选）建 overrides/
   - 视觉合规色 / 商品占比 / 标题字数特殊要求 → visual_expression_override.json
   - 必须强制激活的 gate → gate_overrides.json
   - 自有品牌 / 店铺 ID → enterprise_profile.json

5. 校验
   python skills/strategy/client-opportunity-policy/scripts/build_client_opportunity_policy.py \
     --tenant-manifest content_os/tenants/<tenantId>/tenant_manifest.json \
     --artifact-root <artifactRoot>

   python skills/strategy/client-opportunity-policy/scripts/validate_client_opportunity_policy.py \
     --artifact-root <artifactRoot>

6. 跑一次完整链路验收（见 cross_industry_acceptance.md）
   产物中不应再出现旧企业的 enterpriseId / enterpriseName 字面量
```

## 必填确认

```text
[ ] tenant_manifest.json 通过 schema 校验
[ ] rawDocs 至少 1 份且全部可读
[ ] policyRuleBindings 至少 1 条 productDecision
[ ] categoryRefs[] 中每个 id 在 content_os/categories/ 下存在
[ ] qualityEval.overallPass = true
[ ] resolved_parameter_pack.clientOpportunityPolicyRef 指向新企业 policy
[ ] resolved_parameter_pack.enterpriseIdentity 来自本企业 profile（若提供）
```

## 反例

```text
×  在 skills/* 下新增 if tenantId == "<new>": 分支
×  在 build_client_opportunity_policy.py 增加新企业关键词字面量
×  把企业自有品牌名写进 category_profile.json
×  把企业 gate override 写进 industry_default_parameter_pack.json
```

## 常见坑

- **alias 与文档物理路径耦合**：客户后续替换某份文档时，保持 alias 不变、只换 path，规则无需重写。
- **同时 onboarding 多个企业**：每个 tenant 独立目录，互不引用；公共内容应进 `categories/` 或 `industry_default`。
- **客户没有链接裂变方法论**：`policyRuleBindings` 中省略 `linkFission` 条目即可，下游 `link-fission-planner` 会按通用维度退化。