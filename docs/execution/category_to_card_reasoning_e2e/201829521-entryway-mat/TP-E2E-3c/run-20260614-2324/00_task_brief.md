# TP-E2E-3c Task Brief

任务：Opportunity + Action Brief Rebuild

目标：基于新 gate 和 P2 action quality 重建 `business_brief.json/md/html`，让业务简报不再空白；同时不把 `data_needed` 场景伪装成正式机会。

输入：

- `opportunity/opportunity_insight_report.json`
- `opportunity/opportunity_standard_gate.json`
- `opportunity/action_candidate_matrix.json`
- `opportunity/action_quality_report.json`
- `strategy/category_profile.json`

输出：

- `opportunity/business_brief.json`
- `opportunity/business_brief.md`
- `opportunity/business_brief.html`

目标：

- 展示待补证机会候选。
- 展示 ready/proof-ready 动作卡系列。
- 链接裂变展示 `裂变依据 + 做法`，不展示 `变量值`。
- 不展示 `正式机会 1`。
- 不泄露旧假发类目词。
