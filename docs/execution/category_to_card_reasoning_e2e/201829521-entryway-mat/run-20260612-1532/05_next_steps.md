# 05 Next Steps

## Recommended Review Decision

Recommended status: `blocked`.

Do not proceed to formal E2E-3 until at least one of the following is true:

- The shelf runner succeeds in a network-enabled environment.
- Real raw files are uploaded into the expected paths and referenced by manifest.
- The user explicitly approves a gap-only dry run for pipeline wiring tests.

## How To Rerun Shelf Collection

Run from repository root in a network-enabled environment:

```bash
python3 skills/core/shelf-market-intelligence/scripts/run_shelf_collection.py \
  --artifact-root projects/entryway-mat/opportunity_tasks/e2e_201829521 \
  --collection-plan projects/entryway-mat/opportunity_tasks/e2e_201829521/shelf/shelf_collection_plan_runtime.json \
  --manifest-output projects/entryway-mat/opportunity_tasks/e2e_201829521/shelf/raw_shelf_manifest.json \
  --timeout-sec 20
```

Then verify:

```bash
python3 -m json.tool projects/entryway-mat/opportunity_tasks/e2e_201829521/shelf/raw_shelf_manifest.json
find projects/entryway-mat/opportunity_tasks/e2e_201829521/shelf/raw -type f | sort
jq '[.toolExecutions[] | select(.status=="success")] | length' \
  projects/entryway-mat/opportunity_tasks/e2e_201829521/shelf/raw_shelf_manifest.json
```

## Content Raw Follow-Up

Define or execute the XHS collector for at least:

- 入户地垫
- 防滑地垫
- 吸水地垫
- 门口地垫

DY can remain `not_executed` if current strategy is XHS-first, but the manifest must explicitly record that boundary.

## Own Goods Follow-Up

Before enabling own goods / own metrics:

- Confirm own brand names.
- Confirm own shop IDs.
- Confirm own goods candidates.
- Confirm excluded brands/shops.

## Proceed / Stop Rule

- If shelf raw and XHS raw are available: rerun E2E-2 and mark as `passed` or `partial_pass`.
- If only shelf raw is available: continue only if content evidence is allowed as a known gap.
- If no raw rows are available: stop before E2E-3 formal generation.
