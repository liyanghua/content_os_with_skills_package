# Result Artifacts

## Code Artifacts

- `skills/core/opportunity-vector-optimizer/scripts/build_scene_candidate_matrix.py`
- `skills/core/opportunity-vector-optimizer/scripts/validate_scene_candidate_matrix.py`
- `skills/core/opportunity-vector-optimizer/skill_manifest.json`
- `skills/core/opportunity-vector-optimizer/SKILL.md`
- `tests/test_scene_candidate_assembler.py`

## Generated Entryway Artifacts

Artifact root:

```text
projects/entryway-mat/opportunity_tasks/e2e_201829521
```

Generated files:

| artifact | sha256 |
|---|---|
| `strategy/scene_candidate_matrix.json` | `0787780ad766613de64836fc884730da96563b5688eab1d2ab598d36da290cc9` |
| `strategy/scene_candidate_review_report.md` | `3d645999217cafc04fffce72a88ce8a8b758bbf1fa1357f020c4adc495087fe5` |

## Scene Candidate Summary

Total scene candidates: `10`

By quality:

| metric | value |
|---|---:|
| `sixDimensionCompletenessRate` | `1.0` |
| `sceneDimensionTraceCoverageRate` | `1.0` |
| `completeSceneCandidateCount` | `10` |
| `singleLaneAsCompleteSceneViolationCount` | `0` |
| `opportunityGateLeakageCount` | `0` |
| `oldCategorySceneLeakageCount` | `0` |

Generated scene titles:

| id | scene |
|---|---|
| `scene_candidate_001` | 新家装修/玄关软装用户 × 入户门/玄关进门场景 |
| `scene_candidate_002` | 新家装修/玄关软装用户 × 雨雪湿鞋吸水场景 |
| `scene_candidate_003` | 颜值氛围型家居用户 × 入户门/玄关进门场景 |
| `scene_candidate_004` | 颜值氛围型家居用户 × 雨雪湿鞋吸水场景 |
| `scene_candidate_005` | 浴室/湿区防滑吸水用户 × 入户门/玄关进门场景 |
| `scene_candidate_006` | 浴室/湿区防滑吸水用户 × 雨雪湿鞋吸水场景 |
| `scene_candidate_007` | 宠物家庭入户清洁用户 × 入户门/玄关进门场景 |
| `scene_candidate_008` | 宠物家庭入户清洁用户 × 雨雪湿鞋吸水场景 |
| `scene_candidate_009` | 雨雪泥沙清洁用户 × 入户门/玄关进门场景 |
| `scene_candidate_010` | 雨雪泥沙清洁用户 × 雨雪湿鞋吸水场景 |

## Important Boundary

This artifact is a scene candidate matrix, not an opportunity matrix. It intentionally does not include opportunity score, score band, action readiness, or business brief content.
