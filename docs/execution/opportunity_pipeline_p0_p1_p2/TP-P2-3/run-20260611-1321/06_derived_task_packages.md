# TP-P2-3 Derived Task Packages

## Derived Tasks

| Task | Priority | Source | Blocks |
|---|---|---|---|
| `TP-P2-3c-action-specific-evidence-separation` | P2 high | `actionEvidenceOverlapRate=0.2667`，4/15 动作仍需要补动作专属证明 | TP-P2-5 业务简报质量 |
| `TP-P2-3d-readiness-strictness-calibration` | P2 high | WIG 15/15 动作均为 `action_ready`，readiness 规则可能过宽 | TP-P2-5 业务简报质量 |
| `TP-P2-3b-detail-page-proof-depth` | P2 follow-up | 详情页 9 图/9 模块证明深度尚未进入 readiness 判定 | 详情页行动卡可执行性 |

## Acceptance Suggestions

### TP-P2-3c

- `actionEvidenceOverlapRate` 持续输出。
- `needs_action_specific_proof` 动作不得直接进入业务简报正式行动卡，或至少降级为 `proof_ready`。
- 报告列出每个 overlap action 的 `actionId / actionType / overlapRefs / recommendedFix`。

### TP-P2-3d

- 对每类 actionType 增加 readiness 附加门槛。
- `detail_page_builder` 缺自有/竞品 9 图拆解时不能 `action_ready`。
- `content_script` 缺镜头素材和 CTA 证据时不能 `action_ready`。
- `link_fission` 缺具体链接列表/分组规则时不能 `action_ready`。

## Notes

这些任务不阻塞 TP-P2-4 的结构接入，但会直接影响 TP-P2-5 的业务简报动作卡质量。
