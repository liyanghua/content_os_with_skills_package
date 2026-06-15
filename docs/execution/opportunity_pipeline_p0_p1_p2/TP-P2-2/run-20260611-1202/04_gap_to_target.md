# TP-P2-2 Gap To Target

## Passed Target

`actionEvidenceBundleCompleteRate` 达到 `1.0`，高于 roadmap 要求的 `>= 0.90`。

## Remaining Gaps

| Gap | Reason | Blocking Next TP |
|---|---|---|
| 尚未生成最终 `readiness` | TP-P2-2 只生成候选矩阵，最终 readiness 属于 TP-P2-3 | 不阻塞 TP-P2-3 |
| 尚未生成 `action_quality_report.json/md` | 动作质量指标属于 TP-P2-3 | 不阻塞 TP-P2-3 |
| `actionEvidenceBundleCompleteRate=1.0` 只说明两段证据非空，不代表证据质量足够 | 证据强弱、对象具体度、验证指标覆盖率要在 TP-P2-3 评估 | 不阻塞 TP-P2-3 |
| 4/15 张动作候选卡存在 `opportunityEvidenceRefs` 与 `actionSpecificEvidenceRefs` 交集 | 当前 `title_optimizer` / `content_script` 等动作仍可能复用机会级 direct demand 证据，字段分开但语义分工不够清晰 | 不阻塞 TP-P2-3，但必须进入 action-specific evidence 质量诊断 |
| 部分 `targetObjects` / `benchmarkObjects` 仍以 goodsId 或 evidence ref 为主，业务可读名称不足 | 当前事实层还未系统补商品标题、详情页 9 图和素材命名 | 不阻塞 TP-P2-3，但会影响 TP-P2-5 简报表达 |
| `detail_page_builder` 是否具备完整 9 图拆解尚未判定 | 需要 action quality 层判断证据 role 是否满足 action_ready 门槛 | 不阻塞 TP-P2-3 |

## Risks

- 如果 TP-P2-3 只沿用非空率，会把“有证据引用”误判为“可执行”。TP-P2-3 必须继续拆 `targetObjectSpecificityRate`、`validationMetricCoverageRate`、`missingDataExplicitRate`、`reusedRationaleRate`。
- 如果 TP-P2-3 不检查 `opportunityEvidenceRefs` 与 `actionSpecificEvidenceRefs` 的重叠，会把“机会依据复用”误判为“动作专属依据”。需要新增 `actionEvidenceOverlapRate` 或等价诊断。
- 如果后续 business brief 直接消费 `action_candidate_matrix`，会提前展示 `data_needed` 类型动作。TP-P2-5 必须只展示 TP-P2-3 判定的 `action_ready / proof_ready`。

## Conclusion

TP-P2-2 目标达成，且不扩大范围。下一轮应进入 TP-P2-3，生成动作质量报告和最终 readiness。
