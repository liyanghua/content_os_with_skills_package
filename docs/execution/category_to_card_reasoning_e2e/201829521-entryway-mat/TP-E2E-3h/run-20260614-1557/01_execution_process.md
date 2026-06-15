# Execution Process

## Investigation

TP-E2E-3g 后，真实链路状态为：

```text
optimizer validated opportunity: 1
score gate ranked opportunity: 1
brief validatedOpportunities: 0
brief candidateOpportunities: 1
current visible score: 36
visible threshold: 70
hiddenReason: score_below_threshold
```

The previous renderer filtered hidden candidates out of visible HTML, so users saw no formal opportunity and no useful candidate explanation.

There was also a second issue: `opportunity_optimization_result.json` is upstream of `score_gate_result.json`, so it is naturally older than score gate. The old builder used mtime freshness as a hard condition and therefore ignored optimizer lane summary in real E2E order. TP-E2E-3h changed this: when score gate trace refs point to optimizer and the optimizer file exists, the brief can use optimizer as readable P1 context while freshness risk remains reported by eval.

## Changes

### Low-score candidate rendering

Updated `build_business_brief.py`:

- Formal opportunities still require `score >= 70`.
- Optimizer validated opportunities with `score < 70` are moved into `candidateOpportunities`.
- Candidate groups are now rendered even when `visibleInBusinessBrief=false`.
- The one-line conclusion section now says:

```text
暂无达到 70 分可见阈值的正式机会；本轮已有待补证候选机会，见下方候选区。
```

instead of `暂无结论`.

### Score explanation

Added `scoreExplanation` to candidate groups:

- `displayScore`
- `scoreSource`
- `rawScore`
- `visibleThreshold`
- `thresholdGap`
- `dimensionScores`
- `optimizerScoreTrace`
- `requiredEvidence`
- `why`

The explanation uses existing score gate and optimizer fields only. It does not recalculate or change score.

### Optimizer context loading

Changed optimizer availability logic:

- If score gate `traceRefs.opportunityOptimizationResultRef` points to optimizer, and optimizer exists, builder can consume optimizer context for rendering.
- Staleness is still reported by `build_run_eval_report.py`.

### Tests

Added a builder-level test:

```text
test_business_brief_renders_low_score_candidate_and_score_explanation
```

It verifies low-score candidate rendering, 36-point explanation, score dimensions, optimizer trace and lane summary.

## Commands

```bash
PYTHONDONTWRITEBYTECODE=1 content-os/.venv/bin/python -m pytest \
  tests/test_business_brief_contract.py \
  -k "low_score_candidate_and_score_explanation" -q
```

```bash
PYTHONDONTWRITEBYTECODE=1 content-os/.venv/bin/python -m pytest \
  tests/test_business_brief_contract.py -q
```

```bash
PYTHONDONTWRITEBYTECODE=1 content-os/.venv/bin/python \
  skills/core/opportunity-reasoning-report/scripts/build_business_brief.py \
  --artifact-root projects/entryway-mat/opportunity_tasks/e2e_201829521
```

```bash
PYTHONDONTWRITEBYTECODE=1 content-os/.venv/bin/python \
  skills/core/opportunity-reasoning-report/scripts/validate_business_brief.py \
  --artifact-root projects/entryway-mat/opportunity_tasks/e2e_201829521
```

```bash
PYTHONDONTWRITEBYTECODE=1 content-os/.venv/bin/python \
  skills/shared/eval/scripts/build_run_eval_report.py \
  --artifact-root projects/entryway-mat/opportunity_tasks/e2e_201829521 \
  --fixture-id entryway_mat_201829521
```

