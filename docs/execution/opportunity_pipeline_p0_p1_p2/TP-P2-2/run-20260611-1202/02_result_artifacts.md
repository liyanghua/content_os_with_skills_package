# TP-P2-2 Result Artifacts

## Changed Files

| File | Purpose | SHA-256 |
|---|---|---|
| `skills/reasoning/action-evaluation/scripts/build_action_evaluation.py` | 生成 action candidate matrix | `b99986dfb5a9caf5edf91e2f07c77602975ce0df322850528c61aea523b9826d` |
| `skills/reasoning/action-evaluation/scripts/validate_action_evaluation.py` | 校验 TP-P2-2 矩阵合同 | `af8fcf60aff523c5d4bb6e3afdf65e74a05b29b83444f8dae2b0ddf85508bd6a` |
| `skills/reasoning/action-evaluation/skill_manifest.json` | 声明 `ActionCandidateMatrix` 产物 | `5f0680f315d762cbe831af64b056828071c67ec5e6d27be4240b7639d78b0716` |
| `skills/reasoning/action-evaluation/SKILL.md` | 记录 action-evaluation 边界 | `309d7ae9d2d49cf5965388f3d6d483a5673e9209776a72369dc5c847a0ee83f5` |
| `skills/reasoning/action-evaluation/openclaw.yaml` | OpenClaw 输出声明 | `31eb88ddbf236509f37d5af6de6a17eb39bd17d2dcb07699d5113ba6301afe91` |
| `skills/shared/schemas.md` | 补充 `ActionCandidateMatrix` schema 摘要 | `76b78a0d06988df10e014973c82dfff50dabf8be5f075023d758b966afb9cf49` |
| `tests/test_action_evaluation_skill_contract.py` | TP-P2-2 合同测试 | `274a0e9b9951b224b33cbcdaa766024703b234945dff3f9767f2fdade38e8bc3` |

## Generated Artifacts

| Artifact | SHA-256 |
|---|---|
| `projects/wig_bangs_validation/opportunity_tasks/g1_insight_validation/opportunity/action_candidate_matrix.json` | `73f75e9754f7b26d4183d62503820c134c1555944e6d1cb4162753266864b263` |
| `projects/wig_bangs_validation/opportunity_tasks/g1_insight_validation/opportunity/action_evaluation_status.json` | `ba58d847e4bc93aeddacfc519c8d95616817eac0f9d5b9dff4ae5e75f74f9fa5` |

## Matrix Summary

| Field | Value |
|---|---:|
| `validatedOpportunityCount` | 5 |
| `actionIntentCount` | 15 |
| `actionCandidateCount` | 15 |
| `actionEvidenceBundleCompleteRate` | 1.0 |
| `readinessFinalized` | false |
| `missingActionIntentOpportunityIds` | 0 |

## Action Type Distribution

| Action Type | Count |
|---|---:|
| `content_script` | 2 |
| `detail_page_builder` | 4 |
| `link_fission` | 3 |
| `main_image_spec` | 3 |
| `modify_product` | 1 |
| `title_optimizer` | 2 |

## Status Artifact

`action_evaluation_status.json` 当前状态：

```json
{
  "phase": "TP-P2-2-action-candidate-matrix",
  "outputsAvailable": {
    "actionCandidateMatrix": true,
    "actionQualityReport": false
  },
  "qualityEval": {
    "overallPass": true,
    "score": 100,
    "issues": [],
    "warnings": [
      "Action candidate matrix is available; final action readiness is deferred to TP-P2-3."
    ]
  }
}
```
