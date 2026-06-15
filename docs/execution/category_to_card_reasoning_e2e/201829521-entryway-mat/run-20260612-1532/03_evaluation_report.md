# 03 Evaluation Report

## Status

`blocked`

The E2E-2 artifact contract is present, but real raw data collection did not succeed. The run should not be promoted to E2E-3 until shelf/content raw rows are available or the team explicitly accepts a gap-only dry run.

## Metrics

| Metric | Target | Actual | Status |
|---|---:|---:|---|
| `rawManifestPresent` | `true` | `true` | pass |
| `shelfManifestPresent` | `true` or gap | `true` | pass |
| `mustCollectKeywordRawCoverageRate` | `>= 0.80` or gap | `0.0` | blocked_with_gap |
| `apiFailureReasonRecordedRate` | `1.0` | `1.0` | pass |
| `sampleDataSubstitutionCount` | `0` | `0` | pass |
| `readyForE2E3` | `true` | `false` | blocked |

## Validation Commands

```bash
python3 -m json.tool projects/entryway-mat/opportunity_tasks/e2e_201829521/collection/raw_data_manifest.json
python3 -m json.tool projects/entryway-mat/opportunity_tasks/e2e_201829521/shelf/raw_shelf_manifest.json
rg -n "rawManifestPresent|shelfManifestPresent|mustCollectKeywordRawCoverageRate|apiFailureReasonRecordedRate|sampleDataSubstitutionCount|readyForE2E3" \
  projects/entryway-mat/opportunity_tasks/e2e_201829521/collection/raw_data_manifest.json
shasum -a 256 \
  projects/entryway-mat/opportunity_tasks/e2e_201829521/collection/raw_data_manifest.json \
  projects/entryway-mat/opportunity_tasks/e2e_201829521/collection/data_gap_report.md \
  projects/entryway-mat/opportunity_tasks/e2e_201829521/shelf/raw_shelf_manifest.json
```

## Command Results

- `raw_data_manifest.json` parses as JSON.
- `raw_shelf_manifest.json` parses as JSON.
- Core quality fields are present.
- Hashes were generated for the three key artifacts.

## Baseline Comparison

There was no successful prior E2E-2 baseline for `入户地垫 / 201829521`.

Compared with E2E-0/E2E-1:

- Configuration and plan artifacts exist.
- Raw collection did not progress because the environment blocked network access.
- No sample data was introduced, preserving fact quality boundaries.
