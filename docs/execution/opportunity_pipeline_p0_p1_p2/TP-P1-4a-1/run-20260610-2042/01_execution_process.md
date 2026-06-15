# 01 Execution Process

## Red Test

新增测试：

```text
tests/test_insight_findings.py::test_demand_concentration_filters_emotion_tokens_and_prioritizes_business_terms
```

Synthetic normalized matrix 中故意让以下噪声高频出现：

```text
流泪、黑脸、捂脸、泪奔、黄脸祈祷、可怜、笑哭
```

同时保留业务词：

```text
怕假发感、厚重、不自然、购买入口、色差、色号、轻薄、高颅顶
```

红测失败原因：

```text
KeyError: 'businessDemandTerms'
```

说明当前 `demandConcentration` 没有输出业务词清洗字段。

## Implementation

### 1. 需求噪声词

在 optimizer 中新增 `DEMAND_NOISE_TERMS`：

```text
流泪、黑脸、捂脸、泪奔、黄脸祈祷、可怜、笑哭、哈哈、啊啊啊、求求、哭
```

### 2. 业务需求优先词

新增 `BUSINESS_DEMAND_PRIORITY_TERMS`，当前覆盖：

```text
怕假发感、假发感、厚重、不自然、色差、遮白发、白发、高颅顶、发缝、发际线、发量焦虑、轻薄、自然、购买入口、购买链接、链接、色号、掉、不稳、闷、油、贵、头顶、真发
```

### 3. 需求词统计

新增 `demand_term_stats(rows)`：

- 从 direct demand rows 中匹配业务词。
- 记录被过滤的噪声词。
- 对每个业务词输出：
  - `term`
  - `hitFactCount`
  - `hitEvidenceCount`
  - `likeCount`
  - `subCommentCount`
  - `score`
  - `supportingFactRefs`
  - `supportingEvidenceRefs`

### 4. Finding 输出

`demandConcentration` 现在额外输出：

```text
businessDemandTerms[]
filteredNoiseTerms[]
termEvidenceStats[]
```

`summary` 使用清洗后的业务词，而不是通用 token 频次。

### 5. WIG 验收固化

`tests/test_wig_insight_findings_acceptance_counts` 增加断言：

- `demandConcentrations[0].summary` 不含表情/语气词。
- `businessDemandTerms` 至少 3 个。
- `filteredNoiseTerms` 命中噪声词。
- `termEvidenceStats` 非空。

## Notes

- 本轮没有使用 LLM。
- 本轮没有改变 opportunity score、score gate、action plan 或 business brief。
- 当前是规则型清洗，后续仍可在 `TP-P1-4a` 中继续引入 TF-IDF / IDF / 用户数 / 笔记数。
