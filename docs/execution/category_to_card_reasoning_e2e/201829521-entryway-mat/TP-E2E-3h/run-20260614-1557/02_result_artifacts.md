# Result Artifacts

## Code

- `skills/core/opportunity-reasoning-report/scripts/build_business_brief.py`
- `tests/test_business_brief_contract.py`

## Generated Artifacts

- `projects/entryway-mat/opportunity_tasks/e2e_201829521/opportunity/business_brief.json`
- `projects/entryway-mat/opportunity_tasks/e2e_201829521/opportunity/business_brief.md`
- `projects/entryway-mat/opportunity_tasks/e2e_201829521/opportunity/business_brief.html`
- `projects/entryway-mat/opportunity_tasks/e2e_201829521/opportunity/business_brief_readability_report.json`
- `projects/entryway-mat/opportunity_tasks/e2e_201829521/opportunity/business_brief_readability_report.md`
- `projects/entryway-mat/opportunity_tasks/e2e_201829521/eval/run_eval_report.json`

## Artifact Hashes

```text
5dc88d0f26c896a35fc2f05cba2c5abf303bbe03c9241f2a2c8164fbd8e7c564  opportunity/business_brief.json
9265221465504add52573d12add8b28f54107653b9f479ccec886188d5e5c1c9  opportunity/business_brief.md
1e4066e2d119ae582dcb5f0fb9823fe9895ed55d348d95de404c975825f00f2c  opportunity/business_brief.html
8a3027b61e8e1418fb609d162f8fa4319b6793b4e570eca2167375d1ce424a5e  opportunity/business_brief_readability_report.json
ec93ba3db30a69223960d4c721d93dbee68e5bb91248ea876ead5ae4f8451651  eval/run_eval_report.json
```

## Business Brief Result

```text
validatedOpportunities: 0
candidateOpportunities: 1
oneLineConclusions: lane_opportunity_purchase_entry / score 36 / hidden score_below_threshold
actionCards: 3
oldCategoryTermLeakageCount: 0
```

## Candidate Score Explanation

```text
displayScore: 36
scoreSource: baseWeightedScore
rawScore: 0.3628
visibleThreshold: 70
thresholdGap: 34
why: 本机会当前为36分，低于70分可见阈值，差34分。主要拉低项：需求强度、趋势确定性、货架承接、竞争差异。需补证：目标类目行业关键词为空，趋势关键词需使用上级类目代理、缺需求信号、缺趋势信号、缺视觉证明。
```

Visible HTML/MD contains:

```text
待补证候选机会
评分为什么是 36 分
36分
低于70分可见阈值
Optimizer 评分轨迹
反向证据惩罚
家用入户/玄关人群
入户门/玄关进门场景
```

Visible HTML/MD no longer contains:

```text
暂无结论
```

