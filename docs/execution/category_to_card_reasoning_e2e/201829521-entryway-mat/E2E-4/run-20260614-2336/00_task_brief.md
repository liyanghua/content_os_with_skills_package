# E2E-4 Task Brief

任务：Runtime Cards / Card Graph / Source Mapping

目标：基于 Content OS 真实 artifacts 生成运行时业务对象卡、卡片关系图、card source mapping 和 card reasoning quality report。

输入：

- `evidence/evidence_pack.json`
- `insight/normalized_fact_matrix.json`
- `insight/insight_findings.json`
- `opportunity/opportunity_standard_gate.json`
- `opportunity/action_candidate_matrix.json`
- `opportunity/action_quality_report.json`
- `opportunity/business_brief.json`
- `strategy/category_profile.json`

输出：

- `reasoning/business_object_cards.json`
- `reasoning/reasoning_card_graph.json`
- `reasoning/card_source_mapping.json`
- `reasoning/card_reasoning_quality_report.json`
- `reasoning/card_reasoning_quality_report.md`

目标指标：

- `cardTraceCoverageRate >= 0.95`
- `rawTraceCoverageRate >= 0.90`
- `wikiRuleCoverageRate >= 0.90`
- `unsupportedClaimCount = 0`
- `proxyMisuseViolationCount = 0`
- `forbiddenEdgeCount = 0`
- `knowhowAsEvidenceViolationCount = 0`
