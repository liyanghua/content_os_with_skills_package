# 04 Gap To Target

## Summary

TP-P0-3 本轮目标无阻塞差距。`reverseEvidenceCoverageRate` 已单源化，WIG 真实链路的一致性检查通过。

剩余差距属于非本轮范围。

## Gaps

| Gap | Expected | Actual | Cause | Blocking |
|---|---|---|---|---|
| WIG `overallPass=false` | 本轮只要求 reverse consistency | overall 仍 false | L0 coverage 与 L2 duplicate/own coverage 旧问题 | no |
| children_desk_mat `overallPass=false` | regression sample 可运行 | overall 仍 false | partial artifact root 缺大部分 Class-A artifacts | no |
| legacy docs still mention `reverseEvidenceAttachedRate` | canonical name should be `reverseEvidenceCoverageRate` | `skills/shared/eval/eval_layers.md` 仍有旧名 | 历史 eval layer doc 未纳入本轮必要改动 | no |

## Root Cause

- WIG business quality 红灯不是反向证据口径问题，而是机会重复、own coverage false opportunity 等后续 P1/P2 要解决的问题。
- children_desk_mat 本来就是 partial regression sample；它缺 opportunity vector matrix，因此 coverage rate 为 0，但 consistency pass 为 true。
- legacy alias 保留是为了让旧报告和 baseline 不立即断裂。

## Impact

不影响 TP-P0-3 验收。可以在用户审核后进入 TP-P0-4 做 P0 整体回归，或先处理用户指定的补充审查。

## Mitigation

- TP-P0-4 统一处理 P0 overall 回归和 baseline promote。
- 后续文档清理时，将 `skills/shared/eval/eval_layers.md` 的旧名更新为 canonical `reverseEvidenceCoverageRate`。
- P1/P2 阶段再处理 WIG 的 duplicate rate、own coverage false opportunity 等业务质量问题。
