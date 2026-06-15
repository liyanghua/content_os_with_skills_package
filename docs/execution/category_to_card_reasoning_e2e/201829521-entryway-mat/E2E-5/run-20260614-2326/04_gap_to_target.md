# E2E-5 Gap To Target

## Export Gaps

无 blocking gap。E2E-5 的五个验收指标均达标。

## Non-blocking Gaps

1. `lineageAvailable=false` 出现在部分 strategy/Markdown artifacts：
   - `strategy.category_profile`
   - `strategy.trigger_keyword_plan`
   - `brief.business_brief_md`
   - `reasoning.card_reasoning_quality_report_md`

   影响：不影响 export sourceRef 覆盖，但后续 open_llm_wiki 编译如果需要 artifact-level lineage 解释，会更依赖 JSON manifest 与 sourceRef。

2. E2E-4 遗留 `rawTraceCoverageRate = 0.8113`，低于目标 `0.90`。

   影响：不阻塞 open_llm_wiki 导出，但会影响后续按 raw evidence 精确回溯的体感。

3. 当前业务链路没有正式机会：
   - `formalOpportunityCount = 0`
   - `dataNeededOpportunityCount = 10`

   影响：业务简报能展示候选机会和动作卡，但当前还不能把候选包装成正式机会。

4. 动作卡仍存在 action-specific 证据不足：
   - `actionSpecificityRate = 0.3333`
   - title/content script 仍需要更具体的动作专属依据。

   影响：动作卡可用于小样验证，但不宜直接放大为成熟执行方案。

## Blocking Decision

E2E-5 状态：`passed`。

上述 gap 不阻塞进入 E2E-6，但需要在后续任务中继续治理。
