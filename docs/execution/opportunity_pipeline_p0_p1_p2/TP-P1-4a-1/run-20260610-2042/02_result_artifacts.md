# 02 Result Artifacts

## Code Artifacts

| Path | Change |
|---|---|
| `skills/core/opportunity-vector-optimizer/scripts/build_opportunity_vector_optimizer.py` | 新增需求词清洗、业务词优先级和 term evidence stats |
| `tests/test_insight_findings.py` | 新增 synthetic 噪声词测试；WIG 验收增加需求词清洗断言 |
| `skills/shared/schemas.md` | `InsightFindings` 补充 `businessDemandTerms / filteredNoiseTerms / termEvidenceStats` 字段说明 |

## Generated Artifacts

| Path | SHA256 |
|---|---|
| `projects/wig_bangs_validation/opportunity_tasks/g1_insight_validation/insight/insight_findings.json` | `62fc7979013c0c6b69b90c49ce1fb8adcc34f982e9ca988a99762906515f5288` |
| `projects/wig_bangs_validation/opportunity_tasks/g1_insight_validation/insight/opportunity_optimization_result.json` | `26e6c12cc005925c596724eda87ed125189fbedc7300c7e9375aaa2e7270cc9e` |

## WIG Demand Finding After Fix

```json
{
  "summary": "用户原话需求集中在：链接、贵、自然、掉、发际线、头顶。",
  "businessDemandTerms": [
    "链接",
    "贵",
    "自然",
    "掉",
    "发际线",
    "头顶",
    "油",
    "闷",
    "轻薄",
    "色差",
    "发缝"
  ],
  "filteredNoiseTerms": [
    "可怜",
    "哈哈",
    "哭",
    "捂脸",
    "求求",
    "泪奔",
    "流泪",
    "笑哭",
    "黄脸祈祷",
    "黑脸"
  ]
}
```

## Top Term Evidence Stats

```json
[
  {
    "term": "链接",
    "hitFactCount": 27,
    "hitEvidenceCount": 27,
    "likeCount": 108,
    "subCommentCount": 64,
    "score": 276.0533
  },
  {
    "term": "贵",
    "hitFactCount": 21,
    "hitEvidenceCount": 21,
    "likeCount": 9315,
    "subCommentCount": 208,
    "score": 219.4616
  },
  {
    "term": "自然",
    "hitFactCount": 10,
    "hitEvidenceCount": 10,
    "likeCount": 72,
    "subCommentCount": 36,
    "score": 105.8913
  }
]
```

## Optimizer Regression

```json
{
  "overallPass": true,
  "validated": 1,
  "duplicateVariants": 2
}
```
