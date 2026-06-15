# TP-P1-6 Gap To Target

## TP-P1-6 Scope

Within this task, the target was met:

- Every validated opportunity has `verifiableActionCandidates[]`.
- `validatedOpportunityWithCandidateRate=1.0`.
- Action intents are bucket-specific.
- P2-only fields are not emitted.

## Remaining Gaps After P1

### 1. Business brief is stale

`eval/run_eval_report.json` reports `inputFreshnessPass=false`.

Stale artifact:

- `opportunity/business_brief.json`

Reason:

- The optimizer output was rebuilt after business brief was generated.
- P1 deliberately did not reconnect business brief, because business brief should wait for P2 action quality outputs.

Impact:

- Current `business_brief.html/json/md` should not be used to judge P1 opportunity/action intent quality.

### 2. Own coverage false opportunity still exists

`ownCoverageFalseOpportunityCount=1`.

Affected item:

- `opportunity_001`

Reason:

- It remains a validated legacy recall anchor even though reverse evidence says 自有已覆盖：高颅顶、遮白发、裸感、无边。

Impact:

- Later score-gate / optimizer alignment should decide whether this becomes:
  - validated承接优化机会
  - duplicate variant
  - reverse evidence only

### 3. Lane labels are still too broad

Most validated opportunities share many lane labels:

- 人群：发量焦虑/防脱、遮白发、年轻风格尝鲜
- 场景：抖音评论区购买入口、通勤快速出门、职场、旅行拍照

Reason:

- Current lane aggregation still pulls broad persona/lane context into every bucket.

Impact:

- Opportunity count and action intents are now structured, but lane-level business解释还不够干净。

### 4. P1 action intents are not executable action cards

Current output is intentionally only `verifiableActionCandidates[]`.

Still missing:

- specific target objects
- benchmark objects
- action-specific evidence bundle
- readiness
- validation metric object
- exit criteria object

These belong to P2.

### 5. Action readiness seeds are mostly not ready

Current readiness seeds:

- `needs_proof`
- `needs_data`

Reason:

- Visual proof, 9图详情页拆解、评价/退款/客服咨询、链接对象等数据尚未绑定。

Impact:

- P2 can consume these action intents, but must downgrade many action candidates into `proof_ready` or `data_needed` until补证完成。
