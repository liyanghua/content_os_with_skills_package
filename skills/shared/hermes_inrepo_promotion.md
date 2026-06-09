# Hermes In-repo Promotion Evaluation

## 适合迁入 Hermes in-repo 的能力

```text
通用 skill 编排方式
通用 EvidencePack 规范
通用 OpportunityScore / Gate 方法
通用 SandboxEvent 协议
通用 training sample schema
通用 skill authoring 模板
```

## 必须保留在 Content OS 的内容

```text
企业私有策略
企业商品、价格、供应链、品牌约束
历史实验原始数据
采集账号、cookie、token、密钥
行业记忆库原始数据
训练样本原始数据
第三方采集工具运行配置
```

## 迁入标准

| 标准 | 要求 |
| --- | --- |
| 通用性 | 不依赖某个企业、类目或私有运行时 |
| 安全性 | 不包含密钥、私有数据、账号配置 |
| 稳定性 | 字段和流程经过至少两个类目验证 |
| 可验证性 | 有模板、示例、评估规则 |
| Hermes 价值 | 对其他 Hermes 用户也有复用价值 |

## 推荐迁入顺序

```text
1. shared/evidence_taxonomy.md
2. shared/opportunity_dimension.md
3. shared/gate_policy.md
4. shared/sandbox_protocol.md
5. shared/training_sample_schema.md
6. industry-opportunity-brain 的通用编排版本
```

## 不建议迁入的原因

Content OS 的行业大脑需要长期保留业务状态、企业策略和训练资产。Hermes 更适合做对话入口、技能发现和可组合执行，不应成为业务数据仓库。