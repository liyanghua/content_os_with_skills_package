---
name: evidence-pack
description: "Use when normalizing category-aligned content and shelf evidence candidates into traceable evidence blocks before any insight, opportunity card, or score is generated."
version: 0.1.0
author: "Content OS"
license: Proprietary
platforms: [macos, linux]
metadata:
  hermes:
    tags: [content-os, evidence]
    related_skills: [data-collection, content-category-aggregation, shelf-market-intelligence, insight-report]
---

# Evidence Pack

## Overview

This skill turns category-aligned evidence candidates into a normalized `EvidencePack`. It is the evidence boundary for the whole opportunity chain.

It can merge content-side candidates from `content-category-aggregation` and shelf-side candidates from `shelf-market-intelligence` into one category-scoped pack.

It does not decide whether an opportunity is good. It prepares facts for later judgment.

For shelf data, the normal path is full `shelf_evidence_candidates.json` from `shelf-market-intelligence`. Raw supplement fallback is only a protection mechanism: if raw shelf records exist in `raw_shelf_manifest.json` but candidates are missing, `evidence-pack` may temporarily promote the missing records and must mark `quality.rawSupplementCount` plus `candidateCoverageGaps`.

## When to Use

Use when the user has:

- category-aligned content evidence candidates
- shelf evidence candidates
- raw data manifests
- collection manifests
- manual uploads
- third-party collection outputs

Do not use when the user only wants a final business recommendation.

## Inputs

```text
CategoryProfile
category/category_content_manifest.json optional
category/content_evidence_candidates.json optional
shelf/raw_shelf_manifest.json optional
shelf/shelf_evidence_candidates.json optional
RawDataManifest optional
CollectionPlan optional
DataSourceProfile[] optional
```

## Outputs

```text
evidence/evidence_pack.json
evidence/evidence_quality_report.json
insight/normalized_fact_matrix.json optional
evidence/evidence_pack_report.html optional
```

## Category Alignment Contract

EvidencePack is built per category:

```text
content query -> explicit CategoryProfile -> shelf category -> EvidencePack
```

The skill must not infer category from keyword similarity. Content candidates should already contain `categoryRef`; shelf candidates should contain `categoryProfile` or `sourceRef.categoryId`.

Required category facts:

```text
categoryId
categoryName
contentQueries[]
shelfTaskId optional
```

## Candidate Normalization Contract

```text
content-category-aggregation evidenceCandidates[] -> evidenceBlocks[]
shelf-market-intelligence evidenceCandidates[] -> evidenceBlocks[]
```

Each output evidence block must preserve:

```text
evidenceId
type
subType
source
sourceRef
categoryRef
facts or metrics
confidence
usableFor
limitations
```

## Quick Start

```bash
python3 <skill_dir>/scripts/build_evidence_pack.py \
  --content-candidates category/content_evidence_candidates.json \
  --shelf-candidates shelf/shelf_evidence_candidates.json \
  --category-content-manifest category/category_content_manifest.json \
  --shelf-manifest shelf/raw_shelf_manifest.json \
  --output-dir evidence
```

To render the EvidencePack as a standalone browser report:

```bash
python3 <skill_dir>/scripts/build_evidence_pack_report.py \
  --artifact-root projects/wig_bangs_validation/opportunity_tasks/g1_insight_validation
```

This writes `evidence/evidence_pack_report.html`. It does not mutate
`evidence_pack.json` and does not add new facts or judgment.

To rebuild the shelf candidate layer before EvidencePack:

```bash
python3 skills/core/shelf-market-intelligence/scripts/build_shelf_evidence_candidates.py \
  --artifact-root .
python3 skills/core/evidence-pack/scripts/build_evidence_pack.py \
  --artifact-root projects/wig_bangs_validation/opportunity_tasks/g1_insight_validation
```

To derive the computation-facing fact matrix from EvidencePack 2.0:

```bash
python3 skills/core/evidence-pack/scripts/build_normalized_fact_matrix.py \
  --artifact-root projects/wig_bangs_validation/opportunity_tasks/g1_insight_validation
```

This writes `insight/normalized_fact_matrix.json`. It is a derived view of
`evidence/evidence_pack.json`: it groups by `signalRole`, `proofPower`,
`joinKeys`, entity, and candidate lane terms, but it must not reclassify fact
truth or promote proxy evidence into direct demand evidence.

In the sample outer skills package, `category/` and `shelf/` inputs live at the repository root, while the generated `EvidencePack` is written under the project artifact root. The builder falls back to root `category/` and `shelf/` only when the project artifact root has no local evidence inputs.

## Evidence Types

```text
contentEvidence
engagementEvidence
commentEvidence
productEvidence
shelfEvidence
visualEvidence
enterpriseEvidence
riskEvidence
```

## Pitfalls

- **Directory structure mismatch between content and shelf artifacts**: Content artifacts (collection, category, evidence) live under `content-os/` subdirectory, but shelf artifacts live at the **project root** one level up. Do not assume they share the same parent:
  ```text
  Content: /Users/yichen/Desktop/OntologyBrain/content_os/content-os/collection/
  Content: /Users/yichen/Desktop/OntologyBrain/content_os/content-os/category/
  Content: /Users/yichen/Desktop/OntologyBrain/content_os/content-os/evidence/
  Shelf:   /Users/yichen/Desktop/OntologyBrain/content_os/shelf/          (NOT content-os/shelf/)
  ```
  Before running the build script, **always check both paths** for shelf files:
  ```python
  shelf_candidates = (
      project_root / "shelf" / "shelf_evidence_candidates.json"   # primary
      or content_os_dir / "shelf" / "shelf_evidence_candidates.json"  # fallback
  )
  ```
  If you only check `content-os/shelf/`, you will incorrectly report shelf data as missing.

- **shelfTaskId CLI gap**: `build_evidence_pack.py` has **no** `--shelf-task-id` flag. When `--shelf-candidates` and `--shelf-manifest` are omitted but the user specifies a target shelfTaskId, the output `categoryProfile.shelfTaskId` defaults to empty string `""`. After running the script, manually patch the output JSON to set the correct value:
  ```python
  pack['categoryProfile']['shelfTaskId'] = user_specified_id
  ```
- **shelf_candidates_pending gap**: When running content-only (no shelf files), the quality report does not automatically record a `shelf_candidates_pending` gap. Add it manually:
  ```python
  gaps.append({
      "gapType": "shelf_candidates_pending",
      "severity": "info",
      "description": "shelfTaskId=<id> specified but shelf candidates not yet collected.",
      "blocking": False
  })
  ```
- **Top-level key naming**: The script uses `categoryProfile` (not `categoryRef`) at the top level of `evidence_pack.json`. Verification scripts must check `pack["categoryProfile"]`, not `pack["categoryRef"]`.
- **Judgment words in raw text**: User-generated comment text may contain words like "建议" or "recommend" — these are raw excerpts, not system judgment. When checking for forbidden judgment language, only inspect system-generated fields (`claim`, `usableFor`, `limitations`, `confidence`), not `rawExcerpt` or comment content.
- **engagementEvidence count increases when merging shelf**: When shelf candidates are merged with content candidates, the total `engagementEvidence` count can exceed the content-side-only count. Shelf-side `keyword_price_demand_proxy` records are normalized as `engagementEvidence`. Do not flag this as an error — verify by checking `source` field on blocks: content-side blocks have `source=content-category-aggregation`, shelf-side blocks have `source=shelf-market-intelligence`.
- **raw supplement fallback should normally be zero**: If `quality.rawSupplementCount > 0` or `evidence_quality_report.sourceSummary.candidateCoverageGaps` is non-empty, the upstream `shelf_evidence_candidates.json` missed raw shelf records. Treat this as a candidate-layer coverage gap, not as the desired steady state.
- **usableFor must cover ALL strategy dimensions, not just the obvious ones**: When assigning `usableFor` to evidence blocks, verify that every strategy dimension defined in `analysis_strategy.md` has at least one evidence block covering it. Common trap: speed/velocity evidence (e.g. `monthly_speed_goods` with `salesRevenueMoM`/`salesRevenueYoY`) is only tagged `["shelfFit"]` when it should also include `"trendStrength"`. Similarly, `keyword_price_demand_proxy` blocks are only tagged `["contentPotential"]` when they also carry price-band trend signals. Before considering an evidence pack complete, run a dimension coverage check:
  ```python
  required_dimensions = [
      'demandStrength', 'trendStrength', 'contentPotential',
      'shelfFit', 'ownProductFit', 'visualConsistency', 'riskGate'
  ]
  for dim in required_dimensions:
      count = sum(1 for b in blocks if dim in b.get('usableFor', []))
      if count == 0:
          blocks_with_potential = [b for b in blocks if has_relevant_data(b, dim)]
          # Expand usableFor for these blocks
  ```
  If any dimension has 0 blocks but the pack contains data that could serve it (speed metrics for trend, keyword revenue for trend proxy), expand `usableFor` — do not let the gap go unrecorded. Also populate `quality.knownGaps` when dimensions have no coverage.

## Hermes Usage Pattern

When running via Hermes terminal:

1. Determine whether shelf candidates exist. If not, run content-only first.
2. After script completes, patch `shelfTaskId` if user specified one.
3. Add shelf gap to quality report if shelf data is pending.
4. Validate the output before reporting success.

## Guardrails

- Normalize facts, not opinions.
- Every evidence block must have a source reference.
- Every evidence block must have a category reference.
- Do not infer category from content keywords.
- Mark low-confidence or incomplete evidence clearly.
- Content engagement cannot verify demand alone.
- Visual evidence can support hypotheses but cannot verify demand alone.
- Shelf revenue, rank, and price band can support shelf and product evidence, not final opportunity judgment.
- Missing data must be preserved in the quality report.
- `normalized_fact_matrix.json` is not a new fact source. It must only regroup
  EvidencePack facts. `quality.missingJoinKeyCount` should be 0 for complete P1
  fixtures, and proxy rows must not be placed into direct `demandFacts`.

## Verification Checklist

- [ ] Every block has `evidenceId`.
- [ ] Every block has source and sourceRef.
- [ ] Every block has categoryRef.
- [ ] Every block has `signalRole`, `proofPower`, `joinKeys`, `quality`, and `visibilityPolicy`.
- [ ] `insight/normalized_fact_matrix.json.quality.missingJoinKeyCount == 0` after matrix build.
- [ ] Evidence types are assigned.
- [ ] Content and shelf candidates with matching category are merged into one pack.
- [ ] Known gaps are exposed.
- [ ] No opportunity score is produced.
