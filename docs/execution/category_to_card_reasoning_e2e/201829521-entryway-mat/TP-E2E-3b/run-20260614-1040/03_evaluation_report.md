# Evaluation Report

## Local Contract Tests

```text
PYTHONDONTWRITEBYTECODE=1 content-os/.venv/bin/python -m pytest \
  tests/test_xhs_content_collection_tikhub.py \
  tests/test_data_collection_optional_runtime_contract.py \
  tests/test_evidence_pack_mapping.py -q

Result: 34 passed
```

## Compile Check

```text
PYTHONDONTWRITEBYTECODE=1 content-os/.venv/bin/python -m py_compile \
  skills/core/data-collection/scripts/collect_xhs_content_tikhub.py \
  skills/core/content-category-aggregation/scripts/build_content_category_candidates.py \
  skills/core/data-collection/scripts/validate_mediacrawler_manifest.py

Result: pass
```

## Skill Adapter Checks

```text
PYTHONDONTWRITEBYTECODE=1 content-os/.venv/bin/python skills/adapters/validate_skill_manifests.py
Result: ok: 43 manifests validated

PYTHONDONTWRITEBYTECODE=1 content-os/.venv/bin/python skills/adapters/hermes_loader.py --check
Result: ok (check); drift=0

PYTHONDONTWRITEBYTECODE=1 content-os/.venv/bin/python skills/adapters/openclaw_loader.py --check
Result: ok (check); drift=0
```

## Live Collection

Status: blocked before execution.

Reason: sandbox escalated network approval failed with 503 settlement/pricing error. No TikHub request was executed from this run.

## Metrics

| Metric | Actual | Status |
|---|---:|---|
| `directDemandFactCount` | not rerun | blocked by missing live raw |
| `commentEvidenceCount` | not generated | blocked by missing live raw |
| `oldCategoryTermLeakageCount` | not rerun | pending live raw + E2E rebuild |
| `standaloneActionLeakageCount` | not rerun | pending live raw + E2E rebuild |
