# TP-P2-3 Gap To Target

## Passed Targets

| Target | Actual |
|---|---:|
| `actionReadyOpportunityRate >= 0.70` | 1.0 |
| `actionSpecificityRate >= 0.70` | 0.7333 |
| `standaloneActionLeakageCount = 0` | 0 |
| `reusedRationaleRate <= 0.30` | 0.0 |

## Remaining Gaps

| Gap | Evidence | Impact | Blocking |
|---|---|---|---|
| 4/15 动作卡仍有 opportunity/action-specific evidence overlap | `actionEvidenceOverlapRate=0.2667` | 行动依据仍可能不够专属，业务简报里会读起来像复用机会卡 | 不阻塞 TP-P2-4，但影响 TP-P2-5 |
| WIG 15/15 动作均为 `action_ready` | `readinessDistribution.action_ready=15` | readiness 规则可能过于偏结构完整，没有充分体现详情页 9 图、素材、CTA、链接变量等深度门槛 | 不阻塞 TP-P2-4，但需要在 TP-P2-3c/TP-P2-5 前收紧 |
| `missingDataExplicitRate=0.0` 是分母为空，不代表无缺数 | proof/data/blocked 动作为 0 | 目前缺数更多体现在 diagnostics，而不是 readiness 降级 | 不阻塞 TP-P2-4 |
| 详情页 9 图深度证明还未独立判定 | TP-P2-3b 已登记 | 详情页动作可能过早变成 `action_ready` | 不阻塞 TP-P2-4，影响后续 brief 可执行性 |

## Risk

如果 TP-P2-5 直接展示所有 `action_ready`，业务简报可能仍出现“动作看起来齐全，但具体证明不足”的问题。建议在进入 TP-P2-5 前至少处理 `TP-P2-3c-action-specific-evidence-separation`，或在 TP-P2-5 中对 `needs_action_specific_proof` 动作做降级展示。

## Conclusion

TP-P2-3 的 roadmap 指标达成，产物可供 TP-P2-4/TP-P2-6 消费。质量口径仍需下一轮继续收紧动作专属依据和深度证明。
