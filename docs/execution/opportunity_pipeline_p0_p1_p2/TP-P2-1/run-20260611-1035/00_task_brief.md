# TP-P2-1 Task Brief

## Task

`TP-P2-1：action-evaluation skill 骨架`

## Goal

新增 `skills/reasoning/action-evaluation/`，让 P2 动作卡评估层有独立 skill 边界、manifest、OpenClaw/Hermes 注册、builder 和 validator。

## Scope

本轮只做骨架：

- 新建 `SKILL.md`
- 新建 `skill_manifest.json`
- 新建 `openclaw.yaml`
- 新建 `scripts/build_action_evaluation.py`
- 新建 `scripts/validate_action_evaluation.py`
- 新建 `templates/action_evaluation_status.json`
- 写出 `opportunity/action_evaluation_status.json`

本轮不生成：

- `opportunity/action_candidate_matrix.json`
- `opportunity/action_quality_report.json`
- `opportunity/action_quality_report.md`

## Metric

| Metric | Target |
|---|---|
| skill manifest validation | pass |
| Hermes loader check | pass |
| OpenClaw loader check | pass |
| skeleton builder + validator | pass |

## Acceptance

- 新 skill 被 `validate_skill_manifests.py` 计入并通过。
- `hermes_loader.py --check` 无 drift。
- `openclaw_loader.py --check` 无 drift。
- `build_action_evaluation.py --artifact-root <root>` 写出 status。
- `validate_action_evaluation.py --artifact-root <root>` 通过。
- Status 中明确 `actionCandidateMatrix=false`、`actionQualityReport=false`，避免误判 P2-2/P2-3 已完成。
