# Evaluation Report

## Metrics

| Metric | Target | Actual | Status |
|---|---:|---:|---|
| `audiencePersonaGroupCount` | `>= 1` | `5` | pass |
| `personaGroupEvidenceCoverageRate` | `>= 0.90` | `1.0` | pass |
| `dominantPersonaGroupCoverageRate` | `>= 0.90` | `1.0` | pass |
| `oldCategoryPersonaLeakageCount` | `0` | `0` | pass |
| `personaGroupDemandStrengthLeakageCount` | `0` | `0` | pass |
| `rawProfileCount` | diagnostic | `75` | info |
| `categoryRelevantHistoryNoteCount` | diagnostic | `363` | info |

Attribute coverage:

```json
{
  "gender": 1.0,
  "ageTags": 1.0,
  "regions": 1.0
}
```

## Commands

```bash
PYTHONDONTWRITEBYTECODE=1 content-os/.venv/bin/python -m pytest \
  tests/test_audience_persona_groups.py -q
```

Result: `1 passed in 0.10s`.

```bash
python3 skills/core/social-persona-segments/scripts/build_audience_persona_groups.py \
  --artifact-root projects/entryway-mat/opportunity_tasks/e2e_201829521
```

Result: generated `audience_persona_groups.json` and `audience_persona_groups_report.md`.

```bash
python3 skills/core/social-persona-segments/scripts/validate_audience_persona_groups.py \
  --artifact-root projects/entryway-mat/opportunity_tasks/e2e_201829521
```

Result: `OK projects/entryway-mat/opportunity_tasks/e2e_201829521/insight/audience_persona_groups.json`.

```bash
PYTHONDONTWRITEBYTECODE=1 content-os/.venv/bin/python -m pytest \
  tests/test_audience_persona_groups.py \
  tests/test_xhs_persona_relevance_cleanup.py \
  tests/test_social_persona_segments.py \
  -q
```

Result: `7 passed in 0.48s`.

```bash
python3 skills/adapters/validate_skill_manifests.py
```

Result: `ok: 43 manifests validated`.

```bash
python3 skills/adapters/hermes_loader.py --check
python3 skills/adapters/openclaw_loader.py --check
```

Result:

```text
ok (check); drift=0
ok (check); drift=0
```

```bash
rg -n "发量|发缝|网底|试戴|假发|高颅顶|遮白发|demandStrength" \
  projects/entryway-mat/opportunity_tasks/e2e_201829521/insight/audience_persona_groups.json
```

Result: no matches.

## Review Feedback Update

After review feedback, the artifact and report now expose group-level attribute summaries:

- JSON adds `groups[].audienceAttributeSummary`.
- JSON adds `groups[].attributeCombinationDistribution`.
- JSON adds `groups[].dominantPersonaGroup`, built from top observed gender, age tag, and region plus group label.
- Markdown group rows show `属性：性别 / 年龄 / 地域`.
- Markdown group rows show `主画像：性别 · 年龄 · 地域 · 人群组`.

Age labels remain sparse XHS raw profile tags and should be treated as weak diagnostic context, not hard scoring evidence.

Follow-up review fix:

- Earlier `dominantPersonaGroup` used the largest exact gender-age-region combination, so missing-age users could suppress an observed top age tag.
- The current rule uses top marginal gender, top marginal age tag, and top marginal region for business-readable naming.
- Exact combinations remain in `attributeCombinationDistribution` for audit.
