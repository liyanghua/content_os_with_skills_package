# Hermes Integration

## 外部目录接入

在 Hermes 配置中加入：

```yaml
skills:
  external_dirs:
    - /Users/yichen/Desktop/OntologyBrain/content_os/skills
```

Hermes 会递归发现该目录下的 `SKILL.md`。

## 激活方式

```bash
hermes -s industry-opportunity-brain
hermes -s evidence-pack
```

对话内：

```text
/industry-opportunity-brain
/evidence-pack
/insight-report
/opportunity-score-gate
/opportunity-action-plan
```

## 标准机会链路

Hermes 默认验收链路：

```text
/insight-report artifactRoot=projects/{project_id}/opportunity_tasks/{task_id}
/opportunity-score-gate artifactRoot=projects/{project_id}/opportunity_tasks/{task_id}
/opportunity-action-plan artifactRoot=projects/{project_id}/opportunity_tasks/{task_id} opportunityId=opportunity_001
```

职责边界：

```text
insight-report:
  综合洞察、候选机会卡、opportunity evaluation matrix

opportunity-score-gate:
  消费 evaluation matrix，应用权重、gate、排序和解释

opportunity-action-plan:
  只为 score-gate 后 high/medium 或指定机会生成具体动作

opportunity-card:
  renderer / legacy compatibility，不再是必跑分析阶段

opportunity-translation:
  deprecated as mandatory stage；动作生成能力迁移到 opportunity-action-plan
```

`/insight-report` 自动发现或生成 `metrics/metric_matrix.json`，并输出：

```text
insight/candidate_opportunity_cards.json
insight/candidate_opportunity_cards.html
insight/opportunity_evaluation_matrix.json
insight/opportunity_evaluation_eval.json
```

`/opportunity-score-gate` 优先消费这些新产物；缺失时可进入 legacy mode，但报告必须标记。

## Skill 边界

```text
Hermes skill：能力协议、触发条件、输入输出、验收标准、对话引导
scripts：schema 校验、格式转换、轻量适配
content_os API：任务状态、产物存储、评估、沙盘事件流
第三方采集工具：实际采集执行
```

## 不进入 skill 的内容

```text
账号、cookie、token、密钥
企业私有策略全文
历史实验原始数据
行业记忆库原始数据
训练样本原始数据
```

## 产物路径

```text
/Users/yichen/Desktop/OntologyBrain/content_os/projects/{project_id}/opportunity_tasks/{task_id}/
```

Hermes 对话中只传递 `projectId`、`taskId`、当前阶段和上游产物路径，不把大体量数据塞进 prompt。

## 迁入 Hermes in-repo 的标准

适合迁入：通用协议、通用编排、通用评分与 gate、通用沙盘协议。

不适合迁入：企业私有数据、类目私有参数包、采集凭据、运行时状态和训练数据。
