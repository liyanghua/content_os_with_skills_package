# TP-P2-3 Next Steps

## Recommended Next TP

按 roadmap 顺序进入：

```text
TP-P2-4：blueprint 与 action-plan 改造
```

## Before TP-P2-5

建议先确认是否插入一个小任务：

```text
TP-P2-3c-action-specific-evidence-separation
```

原因：

- 当前 `actionEvidenceOverlapRate=0.2667`。
- 4 张动作卡标记 `needs_action_specific_proof`。
- 如果 business brief 直接展示这些动作，行动依据仍可能显得重复。

## Review Points For User

请重点审核：

- 是否接受当前 readiness 规则：字段齐备即可 `action_ready`，overlap 只做诊断。
- 是否需要把 `needs_action_specific_proof` 的动作从 `action_ready` 降级为 `proof_ready`。
- 是否在 TP-P2-4 前先做 TP-P2-3c，还是按 roadmap 先做 blueprint/action-plan 接入。

## Stop Condition

本轮停在 TP-P2-3，不继续 TP-P2-4，等待审核确认。
