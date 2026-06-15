# Execution Process

## Planned Steps

1. 写 RED 测试：使用 synthetic XHS posted notes，要求 cleanup builder 在 `--rebuild-category-labels` 下生成入户地垫类目化标签。
2. 实现 raw posted notes 读取和 category-aware label rebuild。
3. 重建真实 entryway clean persona/report。
4. 运行单测、真实 validator、manifest/loader 校验和旧词扫描。

## Process Log

- Started at `2026-06-14 19:06 Asia/Shanghai`.
- Inspected real `xhs_user_posted_notes_2026-06-14.jsonl`; raw notes contain entryway category signals such as `入户门地垫`, `玄关`, `防滑`, `吸水`, `浴室门口`, `宠物地垫`, and `颜值/氛围感`.
- Added RED test `test_xhs_persona_cleanup_rebuilds_category_aware_labels_from_posted_notes`; first failure was expected because `--rebuild-category-labels` did not exist.
- Extended `build_xhs_persona_relevance_cleanup.py` with:
  - JSONL posted-note reader.
  - category/lane/proof-standard label mappings.
  - raw posted-note distribution builder.
  - `--rebuild-category-labels` CLI flag.
- Rebuilt entryway clean persona with `--rebuild-category-labels`.
- Ran tests, validator, skill manifest and loader checks.

## Implementation Notes

- Rebuild is opt-in. Default cleanup behavior from TP-E2E-3a-1 stays available.
- Rebuilt labels use `proofPower=context` and `sourceType=raw_posted_note_category_rebuild`.
- Persona output still does not write `demandStrength`.
- Old category words are excluded from clean segment business content.

## Commands Run

```bash
PYTHONDONTWRITEBYTECODE=1 content-os/.venv/bin/python -m pytest \
  tests/test_xhs_persona_relevance_cleanup.py::test_xhs_persona_cleanup_rebuilds_category_aware_labels_from_posted_notes -q

PYTHONDONTWRITEBYTECODE=1 content-os/.venv/bin/python -m pytest \
  tests/test_xhs_persona_relevance_cleanup.py -q

python3 skills/core/social-persona-segments/scripts/build_xhs_persona_relevance_cleanup.py \
  --artifact-root projects/entryway-mat/opportunity_tasks/e2e_201829521 \
  --rebuild-category-labels

PYTHONDONTWRITEBYTECODE=1 content-os/.venv/bin/python -m pytest \
  tests/test_xhs_persona_relevance_cleanup.py \
  tests/test_social_persona_segments.py -q

python3 skills/core/social-persona-segments/scripts/validate_xhs_persona_relevance_cleanup.py \
  --artifact-root projects/entryway-mat/opportunity_tasks/e2e_201829521

python3 skills/adapters/validate_skill_manifests.py
python3 skills/adapters/hermes_loader.py --check
python3 skills/adapters/openclaw_loader.py --check

rg -n "发量|发缝|网底|试戴|假发|高颅顶|遮白发|demandStrength" \
  projects/entryway-mat/opportunity_tasks/e2e_201829521/insight/social_persona_segments_clean.json
```
