# Content OS Skills Package

This repository is the outer Content OS skills package. It contains the skills,
validators, tests, sample artifacts, and business-brief reporting outputs used by
the opportunity reasoning workflow.

The nested `content-os/` application repository is intentionally not included in
this package. It is large, has its own Git history, and contains local app
runtime data. Treat it as an optional external dependency, not as part of this
repository.

## Install

Create a Python environment for the outer skills package:

```bash
python3 -m venv .venv
. .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -r requirements-dev.txt
```

Most builders and validators use only the Python standard library. `pytest` is
needed for the regression tests.

## Core Validation

Run the business brief validator:

```bash
python3 skills/core/opportunity-reasoning-report/scripts/validate_business_brief.py \
  --artifact-root projects/wig_bangs_validation/opportunity_tasks/g1_insight_validation
```

Run the focused regression tests:

```bash
python3 -m pytest \
  tests/test_opportunity_vector_optimizer.py \
  tests/test_business_brief_contract.py \
  tests/test_reasoning_canvas_clickable_report.py -q
```

Run skill manifest checks:

```bash
python3 skills/adapters/validate_skill_manifests.py
python3 skills/adapters/hermes_loader.py --check
python3 skills/adapters/openclaw_loader.py --check
```

## Generate Evidence Pack

When shelf raw data exists, rebuild the full shelf candidate layer before
building `EvidencePack`. `shelf_evidence_candidates.json` is a full raw-backed
candidate layer; it should not be sampled or denoised.

```bash
python3 skills/core/shelf-market-intelligence/scripts/build_shelf_evidence_candidates.py \
  --artifact-root .
python3 skills/core/evidence-pack/scripts/build_evidence_pack.py \
  --artifact-root projects/wig_bangs_validation/opportunity_tasks/g1_insight_validation
python3 skills/core/evidence-pack/scripts/build_evidence_pack_report.py \
  --artifact-root projects/wig_bangs_validation/opportunity_tasks/g1_insight_validation
```

Normal quality output should show `rawSupplementCount=0`. If the quality report
contains `candidateCoverageGaps`, rebuild or fix the shelf candidate mapper.

## Generate the Business Brief

For multi-opportunity reports, regenerate the full structured chain before
opening `business_brief.html`. Running only the final brief renderer can leave
older single-opportunity score, blueprint, action-plan, or canvas artifacts in
place.

```bash
python3 skills/core/insight-report/scripts/build_insight_report.py \
  --artifact-root projects/wig_bangs_validation/opportunity_tasks/g1_insight_validation
python3 skills/core/opportunity-score-gate/scripts/build_score_gate_result.py \
  --artifact-root projects/wig_bangs_validation/opportunity_tasks/g1_insight_validation
python3 skills/reasoning/opportunity-execution-blueprint/scripts/build_execution_blueprint.py \
  --artifact-root projects/wig_bangs_validation/opportunity_tasks/g1_insight_validation
python3 skills/core/opportunity-action-plan/scripts/build_opportunity_action_plan.py \
  --artifact-root projects/wig_bangs_validation/opportunity_tasks/g1_insight_validation
python3 skills/execution/title-optimizer/scripts/build_title_optimizer_brief.py \
  --artifact-root projects/wig_bangs_validation/opportunity_tasks/g1_insight_validation
python3 skills/execution/main-image-spec/scripts/build_main_image_spec_brief.py \
  --artifact-root projects/wig_bangs_validation/opportunity_tasks/g1_insight_validation
python3 skills/execution/detail-page-builder/scripts/build_detail_page_builder_brief.py \
  --artifact-root projects/wig_bangs_validation/opportunity_tasks/g1_insight_validation
python3 skills/execution/video-storyboard/scripts/build_video_storyboard_brief.py \
  --artifact-root projects/wig_bangs_validation/opportunity_tasks/g1_insight_validation
python3 skills/execution/content-script/scripts/build_content_script_brief.py \
  --artifact-root projects/wig_bangs_validation/opportunity_tasks/g1_insight_validation
python3 skills/execution/link-fission-planner/scripts/build_link_fission_planner_brief.py \
  --artifact-root projects/wig_bangs_validation/opportunity_tasks/g1_insight_validation
python3 skills/execution/new-product-validation/scripts/build_new_product_validation_brief.py \
  --artifact-root projects/wig_bangs_validation/opportunity_tasks/g1_insight_validation
python3 skills/core/opportunity-expression/scripts/build_opportunity_expression.py \
  --artifact-root projects/wig_bangs_validation/opportunity_tasks/g1_insight_validation
python3 skills/core/opportunity-reasoning-report/scripts/build_opportunity_reasoning_report.py \
  --artifact-root projects/wig_bangs_validation/opportunity_tasks/g1_insight_validation
python3 skills/core/opportunity-reasoning-canvas/scripts/build_reasoning_canvas.py \
  --artifact-root projects/wig_bangs_validation/opportunity_tasks/g1_insight_validation
python3 skills/core/opportunity-vector-optimizer/scripts/build_opportunity_vector_optimizer.py \
  --artifact-root projects/wig_bangs_validation/opportunity_tasks/g1_insight_validation
python3 skills/core/opportunity-reasoning-report/scripts/build_business_brief.py \
  --artifact-root projects/wig_bangs_validation/opportunity_tasks/g1_insight_validation
```

The business brief keeps all opportunities in JSON but renders them as
`正式机会`, `待补证候选机会`, and `被合并变体` in HTML/Markdown, so weaker or
overlapping emergent themes do not look like equally validated opportunities.
If upstream candidate, score, blueprint, action-plan, reasoning report, or canvas
artifacts are regenerated, rerun `opportunity-vector-optimizer` before building
the business brief. The business brief renderer ignores stale optimizer outputs
instead of consuming old grouping decisions.

Use `evaluation/opportunity_quality_report.json/html` to inspect measurable
quality changes: visible opportunity count, duplicate opportunity rate, reverse
evidence visibility, lane evidence coverage, and validated/candidate/variant
grouping.

Outputs are written under:

```text
projects/wig_bangs_validation/opportunity_tasks/g1_insight_validation/opportunity/
  business_brief.json
  business_brief.md
  business_brief.html
```

## Optional Inner App Dependencies

The outer package can run the report and reasoning validators without the inner
`content-os/` app repository.

Data collection and frontend workflows may depend on external app/runtime
components such as MediaCrawler. Configure those only when needed:

```bash
export CONTENT_OS_APP_ROOT=/path/to/content-os-app
export MEDIACRAWLER_ROOT=/path/to/MediaCrawler
```

If these environment variables are not set, the core skills package remains
usable for reasoning, report generation, business brief rendering, and manifest
validation. Real platform collection should be treated as an optional adapter
workflow.

Historical artifact JSON may contain source paths that point to a local
`content-os/` app checkout. Those paths are preserved as trace text and are not
required for the default business brief validation flow.

## Optional Third-Party Skills

Third-party skill clones such as `external_skills/taste-skill` are not committed
with this package. They have separate upstream Git history and should be
installed independently when needed. The bundled `report-taste-adapter` skill is
self-contained for the current report workflow.
