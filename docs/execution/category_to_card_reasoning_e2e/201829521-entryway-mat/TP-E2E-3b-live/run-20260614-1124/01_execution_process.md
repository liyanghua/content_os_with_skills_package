# Execution Process

## 1. 验收 XHS live 采集

用户本机返回：

```text
status=available
searchPages=1
searchPageSize=20
commentsMaxPages=1
maxCommentNotes=10
contentNoteCount=51
commentCount=36
commentSuccessNoteCount=10
searchFailureCount=0
commentFailureCount=0
```

本轮检查到 manifest 中 `xhs_content_notes_2026-06-14.jsonl` 为 51 条，`xhs_note_comments_2026-06-14.jsonl` 为 36 条，source loader 为 `tikhub_xhs_content_loader`。

## 2. 重建下游链路

执行顺序：

```bash
PYTHONDONTWRITEBYTECODE=1 content-os/.venv/bin/python skills/core/evidence-pack/scripts/build_evidence_pack.py --artifact-root projects/entryway-mat/opportunity_tasks/e2e_201829521
PYTHONDONTWRITEBYTECODE=1 content-os/.venv/bin/python skills/core/evidence-pack/scripts/build_normalized_fact_matrix.py --artifact-root projects/entryway-mat/opportunity_tasks/e2e_201829521
PYTHONDONTWRITEBYTECODE=1 content-os/.venv/bin/python skills/core/opportunity-vector-optimizer/scripts/build_opportunity_vector_optimizer.py --artifact-root projects/entryway-mat/opportunity_tasks/e2e_201829521
PYTHONDONTWRITEBYTECODE=1 content-os/.venv/bin/python skills/core/opportunity-score-gate/scripts/build_score_gate_result.py --artifact-root projects/entryway-mat/opportunity_tasks/e2e_201829521
PYTHONDONTWRITEBYTECODE=1 content-os/.venv/bin/python skills/reasoning/action-evaluation/scripts/build_action_evaluation.py --artifact-root projects/entryway-mat/opportunity_tasks/e2e_201829521
PYTHONDONTWRITEBYTECODE=1 content-os/.venv/bin/python skills/core/opportunity-reasoning-report/scripts/build_business_brief.py --artifact-root projects/entryway-mat/opportunity_tasks/e2e_201829521
PYTHONDONTWRITEBYTECODE=1 content-os/.venv/bin/python skills/shared/eval/scripts/build_run_eval_report.py --artifact-root projects/entryway-mat/opportunity_tasks/e2e_201829521 --fixture-id entryway_mat
```

## 3. 修复 score gate fallback

发现问题：

- optimizer 已输出 `validatedOpportunityCount=1`。
- score gate 因缺少 legacy `resolved_parameter_pack.json` 直接走 `optimizer_gap`，导致 `rankedOpportunityCards=[]`。
- business brief validator 随后按 gap-only 规则阻止 action cards。

修复：

- 新增 `optimizer_validated` fallback。
- 当 `opportunity_optimization_result.json` 有 `validatedOpportunities` 或 `opportunities[].status=validated` 时，score gate 输出 ranked list。
- 仅当 optimizer 确实没有 validated opportunity 时保留 `optimizer_gap`。

新增回归测试：

```text
tests/test_opportunity_score_gate_contract.py::test_score_gate_ranks_optimizer_validated_opportunities_without_legacy_resolved_pack
```

## 4. 修复 brief 旧类目词泄露

发现问题：

- 入户地垫 brief 的链接裂变方案仍出现 `高颅顶 / 遮白发 / 发缝/网底 / 真人试戴` 等假发类目模板。

修复：

- `build_business_brief.py` 读取 `strategy/category_profile.json`。
- 当 profile 含 `keywordSeeds/proofStandards/riskBoundaries.oldCategoryForbiddenTerms` 时，链接裂变和材料 todo 从类目配置生成。
- 空 profile 不覆盖旧假发 fixture，保证既有 wig 合同不被破坏。

新增回归测试：

```text
tests/test_business_brief_contract.py::test_entryway_category_link_and_material_helpers_do_not_leak_wig_terms
```

## 5. 验证

通过：

```text
26 passed in 4.66s
5 passed in 4.28s
ok: 43 manifests validated
hermes_loader.py --check: ok drift=0
openclaw_loader.py --check: ok drift=0
```

未通过：

```text
validate_business_brief.py: failed, 36 issues
build_run_eval_report.py: overallPass=false
```

失败原因见 `03_evaluation_report.md` 和 `04_gap_to_target.md`。
