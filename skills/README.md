# Content OS Skills

这是 `content_os` 的独立 skills 层，目标是把机会洞察能力拆成可组合、可观测、可评估、可迁移的 Hermes-compatible skills。

## 接入方式

在 Hermes 配置中加入：

```yaml
skills:
  external_dirs:
    - /Users/yichen/Desktop/OntologyBrain/content_os/skills
```

推荐入口：

```bash
hermes -s industry-opportunity-brain
```

## 第一阶段范围

```text
industry-opportunity-brain
core/data-collection
core/collection-visualization
core/shelf-market-intelligence
core/evidence-pack
core/insight-report
core/opportunity-card
core/opportunity-score-gate
```

`core/collection-visualization` 位于 `data-collection` 和 `evidence-pack` 之间，用于把真实采集产物转成可读卡片和采集预览报告。它只展示采集内容、评论、原始引用和缺口，不生成洞察、机会卡或评分。

`core/shelf-market-intelligence` 是货架侧入口，用于把天空树市场洞察接口数据组织为竞品、价格带、关键词、和自有商品事实，并输出 `shelf_evidence_candidates.json` 供 `evidence-pack` 消费。它不生成最终洞察、机会卡或评分。

## 设计原则

- 不虚构数据。
- 洞察必须引用证据。
- 视觉信号只能提出假设，不能直接等同真实需求。
- 评分必须包含 gate，不做纯热度排序。
- 企业策略、类目参数、历史实验和私有数据不写死在 skill 中。