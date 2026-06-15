# Result Artifacts

## Code Artifacts

- `skills/core/opportunity-vector-optimizer/scripts/build_emergent_lane_candidates.py`
- `skills/core/opportunity-vector-optimizer/scripts/validate_emergent_lane_candidates.py`
- `skills/core/opportunity-vector-optimizer/skill_manifest.json`
- `skills/core/opportunity-vector-optimizer/SKILL.md`
- `tests/test_emergent_lane_candidate_builder.py`

## Generated Entryway Artifacts

Artifact root:

```text
projects/entryway-mat/opportunity_tasks/e2e_201829521
```

Generated files:

| artifact | sha256 |
|---|---|
| `strategy/emergent_lane_candidates.json` | `cdec591d7f9c3728cc9a7388704b5d70efb7d08a4236aab145241132ce56db66` |
| `strategy/emergent_lane_review_report.md` | `90cd421d124610cb63e2a30037e1b755463aeae48adfd1bfd4b3f27647c471b3` |
| `strategy/lane_taxonomy_merge_suggestions.json` | `72d8aa67ebbbb54d875e1426dd843042969e924fda88fae9ac89ec2d21c23e60` |
| `strategy/lane_taxonomy_gap_report.md` | `0e9dc9a66fbb089f8f7e55d229d733fe0fdce5746e4546e4b590843afee7e67b` |

## Candidate Summary

Total candidates: `21`

By boundary:

| boundary | count | meaning |
|---|---:|---|
| `direct_supported` | 2 | 有 direct demand / comment evidence 支撑 |
| `proxy_only` | 5 | 关键词/货架代理，只能作为趋势或召回候选 |
| `context_only` | 14 | 人群/场景画像上下文，不能单独证明需求 |

By lane type:

| laneType | count |
|---|---:|
| `audienceLane` | 5 |
| `problemLane` | 9 |
| `scenarioLane` | 7 |

Representative candidates:

| id | laneType | label | dataBoundary | relation |
|---|---|---|---|---|
| `emergent_lane_001` | `problemLane` | 购买入口/链接询问需求 | `direct_supported` | `rename` |
| `emergent_lane_002` | `problemLane` | 色差问题/顾虑 | `direct_supported` | `new` |
| `emergent_lane_008` | `scenarioLane` | 关键词代理：入户地垫 | `proxy_only` | `merge` |
| `emergent_lane_013` | `audienceLane` | 新家装修/玄关软装用户 | `context_only` | `merge` |
| `emergent_lane_020` | `scenarioLane` | 雨雪湿鞋吸水场景 | `context_only` | `merge` |
