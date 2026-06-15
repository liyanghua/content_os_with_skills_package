# 01 Execution Process

## TDD Flow

先新增 `tests/test_insight_findings.py`，确认红测：

- Synthetic matrix 测试失败，因为 optimizer 尚未写出 `insight/insight_findings.json`。
- WIG acceptance 测试失败，因为真实 g1 artifact root 下也没有 `insight_findings.json`。

红测结果：

```text
2 failed
assert findings_path.exists()
FileNotFoundError: insight/insight_findings.json
```

随后实现最小闭环，再跑同一测试确认变绿。

## Implementation Notes

### 1. Normalized fact row 增加结构化 payload

在 `skills/core/evidence-pack/scripts/build_normalized_fact_matrix.py` 的 `row_from_block()` 中新增：

```text
factPayload = block.facts
```

目的：

- 后续洞察计算可以从 normalized matrix 消费结构化字段。
- 避免 `opportunity-vector-optimizer` 为画像/关键词再次读取 raw 或 `social_persona_segments.json`。
- 不新增事实，不重判事实真伪。

### 2. Optimizer 新增 `discover_findings(matrix)`

在 `skills/core/opportunity-vector-optimizer/scripts/build_opportunity_vector_optimizer.py` 中新增 finding builder：

- `matrix_rows / group_rows`：按 `factGroups` 消费事实分组。
- `make_finding`：统一输出 finding 最小字段。
- `discover_findings`：生成 TP-P1-4 需要的机器可读洞察数组。

输出数组：

```text
demandConcentrations
scenarioPreferences
audienceProfileSignals
purchaseBarriers
negativeExpressionFindings
keywordDemandSignals
shelfGapFindings
competitiveReferenceFindings
ownCoverageFindings
reverseEvidenceFindings
dataGaps
```

每条 finding 包含：

```text
findingId
findingType
summary
supportingFactRefs
supportingEvidenceRefs
proofPowerMix
sampleStats
metricStats
proxyOnly
confidence
findingStrength
missingProofTasks
reverseEvidenceRefs
```

### 3. 证明力边界

本轮规则：

- `verifiedDemand + direct` 进入 `demandConcentrations`。
- `audienceLaneSupport / scenarioPreference + context` 进入画像/场景 finding。
- 负向表达从 direct demand、persona context、scenario context 中抽取，进入 `purchaseBarriers / negativeExpressionFindings`。
- `keywordProxyFacts` 只进入 `keywordDemandSignals`，并强制 `proxyOnly=true`。
- shelf/competitor/price/visual 类 finding 都保留 proxy 边界，不证明 direct demand。
- reverse evidence 进入 `ownCoverageWeakness / reverseEvidenceFinding`。

### 4. Build flow 接入

`build_all()` 新增：

- 读取 `insight/normalized_fact_matrix.json`。
- 调用 `discover_findings(normalized_matrix)`。
- 写出 `insight/insight_findings.json`。
- `insight_findings.lineage.upstream[]` 只指向 `insight/normalized_fact_matrix.json`。

没有让 `insight_findings` 参与当前机会分组，避免提前实施 TP-P1-5。

### 5. Contract and adapter updates

更新：

- optimizer validator：要求 `insight/insight_findings.json` 存在并包含核心数组与 quality 字段。
- optimizer manifest：新增 output `InsightFindings`，新增 optional consume `NormalizedFactMatrix`。
- OpenClaw descriptor：通过 loader 重新生成。
- shared schema：补充 `NormalizedFactMatrix` 与 `InsightFindings` 合同摘要。
- optimizer SKILL.md：链路中加入 `NormalizedFactMatrix → InsightFindings`。

## Commands Executed

```bash
content-os/.venv/bin/python -m pytest tests/test_insight_findings.py -q
```

红测确认后：

```bash
content-os/.venv/bin/python -m pytest tests/test_insight_findings.py -q
content-os/.venv/bin/python -m pytest tests/test_insight_findings.py tests/test_normalized_fact_matrix.py tests/test_opportunity_vector_optimizer.py -q
content-os/.venv/bin/python skills/core/evidence-pack/scripts/build_normalized_fact_matrix.py --artifact-root projects/wig_bangs_validation/opportunity_tasks/g1_insight_validation
content-os/.venv/bin/python skills/core/opportunity-vector-optimizer/scripts/build_opportunity_vector_optimizer.py --artifact-root projects/wig_bangs_validation/opportunity_tasks/g1_insight_validation
content-os/.venv/bin/python skills/core/opportunity-vector-optimizer/scripts/validate_opportunity_vector_optimizer.py --artifact-root projects/wig_bangs_validation/opportunity_tasks/g1_insight_validation
content-os/.venv/bin/python skills/adapters/validate_skill_manifests.py
content-os/.venv/bin/python skills/adapters/hermes_loader.py --check
content-os/.venv/bin/python skills/adapters/openclaw_loader.py --check
```

## Notes

- 本轮工作区已有 TP-P0/TP-P1 前序未提交改动；本执行包只记录 TP-P1-4 直接新增和触达的内容。
- `skills/core/evidence-pack/scripts/build_normalized_fact_matrix.py` 在当前 git 状态中仍是未跟踪文件，来源是 TP-P1-2，本轮只在其上增加 `factPayload`。
- 本轮没有提交 git commit。
