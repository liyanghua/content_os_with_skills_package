# 06 Derived Task Packages

## Summary

本轮没有发现阻塞 TP-P0-3 的新任务包。

记录一个非阻塞清理任务：历史 eval layer 文档仍使用 legacy `reverseEvidenceAttachedRate` 名称，后续应统一成 canonical `reverseEvidenceCoverageRate`。

## Derived Tasks

| Task ID | Title | Source gap | Priority | Blocking | Acceptance |
|---|---|---|---|---|---|
| TP-P0-4-doc-reverse-name-cleanup | eval layer 文档字段名清理 | TP-P0-3 gap: `skills/shared/eval/eval_layers.md` 仍有 legacy name | P2 | no | 文档主字段改为 `reverseEvidenceCoverageRate`，`reverseEvidenceAttachedRate` 仅作为 legacy alias |

## Notes

- 派生任务不影响 TP-P0-3 验收。
- 不建议在 TP-P0-3 中顺手扩大到所有历史 baseline 清理。
