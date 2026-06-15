# TP-E2E-3f-d Evaluation Report

## Tests

```bash
PYTHONDONTWRITEBYTECODE=1 content-os/.venv/bin/python -m pytest \
  tests/test_evidence_pack_mapping.py::test_artifact_root_prefers_clean_social_persona_segments -q
```

Result:

```text
1 passed
```

```bash
PYTHONDONTWRITEBYTECODE=1 content-os/.venv/bin/python -m pytest \
  tests/test_evidence_pack_mapping.py -q
```

Result:

```text
19 passed
```

## Validators

```bash
python3 skills/core/opportunity-vector-optimizer/scripts/validate_opportunity_vector_optimizer.py \
  --artifact-root projects/entryway-mat/opportunity_tasks/e2e_201829521
```

Result:

```text
OK opportunity vector optimizer outputs valid
```

## Metrics

| Metric | Target | Actual | Status |
|---|---:|---:|---|
| `cleanPersonaPreferred` | `true` | `true` | pass |
| `personaSourceRefClean` | `true` | `true` | pass |
| `oldPersonaLeakageCountInEvidence` | `0` | `0` | pass |
| `oldPersonaLeakageCountInMatrix` | `0` | `0` | pass |
| `oldPersonaLeakageCountInFindings` | `0` | `0` | pass |
| `oldPersonaLeakageCountInOptimizer` | `0` | `0` | pass |

## Current Findings Snapshot

After rebuild, audience/scenario findings now use entryway-mat semantics:

- 人群画像：门缝高度、不卡门、吸水、湿鞋、防滑、移位、难清洗。
- 场景偏好：浴室/厨房延展、入户门/玄关、雨雪湿鞋、泥沙除尘。

No formal opportunity improvement is claimed in this task.
