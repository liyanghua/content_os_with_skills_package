# Shelf Market Intelligence Acceptance

## Case 1: Protocol-only setup

Expected files:

```text
SKILL.md
references/sky_tree_market_tools.md
references/shelf_evidence_mapping.md
references/acceptance.md
templates/shelf_collection_plan.json
templates/raw_shelf_manifest.json
templates/shelf_market_snapshot.json
templates/shelf_evidence_candidates.json
```

Pass criteria:

```text
SKILL.md has Hermes frontmatter name and description.
All JSON templates are valid JSON.
The skill documents fixed tenant/user identity and dynamic category/date params.
The skill does not generate opportunity cards or scores.
```

## Case 2: One category shelf plan

Input:

```text
tenantId: 008385
userId: 1992156223758704642
categoryId: 50023285
categoryName: 刘海片
businessDate: 2026-04-01
weekStartDate: 2026-05-04
```

Expected behavior:

```text
Generate shelf_collection_plan.json.
Select Sky Tree tools from sky_tree_market_tools.md.
Record raw output paths.
Keep raw API execution separate from derived snapshots.
```

## Case 3: Evidence candidate mapping

Expected behavior:

```text
Monthly top goods become shelfEvidence/productEvidence candidates.
Price bands become shelfEvidence candidates.
Own goods become enterpriseEvidence candidates.
Refund/conversion/diagnosis issues become riskEvidence candidates.
Every candidate has sourceRef.
```

## Case 4: Multi-category support

Expected behavior:

```text
Switching categoryId/categoryName should not require a new skill.
Category-specific keywords, brands, shops, and price policies live in CategoryProfile.
Empty API results are reported as gaps, not silently ignored.
```

## Non-goals

```text
No final demand conclusion.
No opportunity card.
No opportunity score.
No gate decision.
No hidden hardcoded category behavior.
```