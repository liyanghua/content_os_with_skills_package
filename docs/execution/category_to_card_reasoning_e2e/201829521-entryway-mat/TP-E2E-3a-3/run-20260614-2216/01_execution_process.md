# Execution Process

## Planned Steps

1. Confirm TP-E2E-3a-3 scope and input artifacts.
2. Write RED test for six-dimensional scene candidate output.
3. Implement builder and validator.
4. Generate real entryway scene artifacts.
5. Run tests, validator, manifest/loader checks, and leakage scans.

## Process Log

- Started at `2026-06-14 22:16 Asia/Shanghai`.
- Confirmed TP-E2E-3a-3 should assemble scenes only, not opportunities.
- Used TDD:
  - Added `tests/test_scene_candidate_assembler.py`.
  - Verified RED: builder script missing, test failed as expected.
  - Implemented builder and validator, then verified GREEN.
- Added `build_scene_candidate_matrix.py` under `opportunity-vector-optimizer`.
  - Reads emergent lane candidates, audience persona groups, insight findings, normalized fact matrix, category profile, and lane taxonomy.
  - Assembles six-dimensional scene candidates:
    `audienceRole / taskTrigger / usageContext / constraints / desiredOutcome / concernsProofStandard`.
  - Preserves trace refs on each dimension.
  - Sets `opportunityGateStatus=not_evaluated_in_this_task`.
- Added `validate_scene_candidate_matrix.py`.
  - Checks required files.
  - Enforces six dimensions, trace refs, no single-lane-as-scene, no opportunity gate leakage, and no old category leakage.
- Registered the new commands and outputs in `skills/core/opportunity-vector-optimizer/skill_manifest.json`.
- Updated `skills/core/opportunity-vector-optimizer/SKILL.md` with Scene Candidate Assembler usage and guardrails.
- Generated real entryway mat artifacts under `projects/entryway-mat/opportunity_tasks/e2e_201829521/strategy/`.
- Refined proof-standard wording to keep `购买入口/链接询问` out of scene proof standards; it belongs to later action/link readiness reasoning.

## Commands Run

```bash
PYTHONDONTWRITEBYTECODE=1 content-os/.venv/bin/python -m pytest \
  tests/test_scene_candidate_assembler.py -q

python3 skills/core/opportunity-vector-optimizer/scripts/build_scene_candidate_matrix.py \
  --artifact-root projects/entryway-mat/opportunity_tasks/e2e_201829521

python3 skills/core/opportunity-vector-optimizer/scripts/validate_scene_candidate_matrix.py \
  --artifact-root projects/entryway-mat/opportunity_tasks/e2e_201829521

PYTHONDONTWRITEBYTECODE=1 content-os/.venv/bin/python -m pytest \
  tests/test_scene_candidate_assembler.py \
  tests/test_emergent_lane_candidate_builder.py \
  tests/test_opportunity_vector_optimizer.py \
  tests/test_audience_persona_groups.py -q

python3 skills/adapters/validate_skill_manifests.py
python3 skills/adapters/hermes_loader.py --check
python3 skills/adapters/openclaw_loader.py --check

rg -n "opportunityScore|opportunityFactors|scoreBand|action_ready|proof_ready|business_brief|发量|发缝|网底|试戴|假发|高颅顶|遮白发|demandStrength" \
  projects/entryway-mat/opportunity_tasks/e2e_201829521/strategy/scene_candidate_matrix.json \
  projects/entryway-mat/opportunity_tasks/e2e_201829521/strategy/scene_candidate_review_report.md
```
