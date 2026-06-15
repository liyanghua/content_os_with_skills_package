# Evaluation Report

## Status

`partial_pass`

The scene assembler meets the mechanical TP acceptance criteria: it produces traceable six-dimensional scene candidates and keeps opportunity scoring out of this task. The run is marked `partial_pass` because direct demand is currently attached through broad demand concentration lanes, so the next Opportunity Standard Gate must test whether each scene truly has scene-specific verified demand, trend, supply gap, own feasibility, and verifiable action.

## Metrics

| metric | target | actual | status |
|---|---:|---:|---|
| `sceneCandidateCount` | `>= 1` | `10` | pass |
| `sixDimensionCompletenessRate` | `>= 0.80` | `1.0` | pass |
| `sceneDimensionTraceCoverageRate` | `>= 0.90` | `1.0` | pass |
| `singleLaneAsCompleteSceneViolationCount` | `0` | `0` | pass |
| `opportunityGateLeakageCount` | `0` | `0` | pass |
| `oldCategorySceneLeakageCount` | `0` | `0` | pass |
| `directDemandLinkedSceneCandidateCount` | diagnostic | `10` | diagnostic |

## Verification Commands

```text
PYTHONDONTWRITEBYTECODE=1 content-os/.venv/bin/python -m pytest tests/test_scene_candidate_assembler.py -q
Result: 1 passed

PYTHONDONTWRITEBYTECODE=1 content-os/.venv/bin/python -m pytest tests/test_scene_candidate_assembler.py tests/test_emergent_lane_candidate_builder.py tests/test_opportunity_vector_optimizer.py tests/test_audience_persona_groups.py -q
Result: 17 passed

python3 skills/core/opportunity-vector-optimizer/scripts/validate_scene_candidate_matrix.py --artifact-root projects/entryway-mat/opportunity_tasks/e2e_201829521
Result: ok: scene candidate matrix valid

python3 skills/adapters/validate_skill_manifests.py
Result: ok: 43 manifests validated

python3 skills/adapters/hermes_loader.py --check
Result: ok (check); drift=0

python3 skills/adapters/openclaw_loader.py --check
Result: ok (check); drift=0
```

Leakage scan:

```text
rg -n "opportunityScore|opportunityFactors|scoreBand|action_ready|proof_ready|business_brief|发量|发缝|网底|试戴|假发|高颅顶|遮白发|demandStrength" ...
Result: no matches
```

## Interpretation

- The system now has a computable scene layer between emergent lane atoms and opportunity generation.
- Each scene has all six v2 dimensions with trace refs.
- Persona and keyword signals remain bounded as context/proxy support.
- Scene candidates are not opportunities. They must pass the next five-factor opportunity gate before entering formal opportunity cards.
