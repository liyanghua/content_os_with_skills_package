# G70-2 Task Brief

## 任务

`G70-2: Own-vs-Competitor Proof Binder`

目标是在入口地垫链路中，把自有商品池和竞品/top 商品的 proof standard 差异绑定成可追踪证据，推动 `supplyCarryGap` 从 `partial` 进入可信 `pass`。

## 输入

- `projects/entryway-mat/opportunity_tasks/e2e_201829521/shelf/raw_shelf_manifest.json`
- `projects/entryway-mat/opportunity_tasks/e2e_201829521/shelf/probe/shelf_data_completeness_probe.json`
- `projects/entryway-mat/opportunity_tasks/e2e_201829521/shelf/probe/raw/dataapi_shelf_dim_ind_goods_m.json`
- 已有 XHS 内容、评论、画像、normalized matrix、action quality 产物

## 输出

- `shelf/own_competitor_proof_matrix.json`
- 更新 `shelf/shelf_evidence_candidates.json`
- 更新 `evidence/evidence_pack.json`
- 更新 `insight/normalized_fact_matrix.json`
- 更新 `insight/insight_findings.json`
- 更新 `opportunity/opportunity_standard_gate.json`
- 更新 `opportunity/business_brief.json/md/html`
- 更新 `evaluation/goal_70_action_audit.json/md`
- 更新 `eval/run_eval_report.json`

## 验收阈值

- proof matrix 能识别自有商品和竞品/top 商品。
- proof gap 进入 EvidencePack，`signalRole=reverseEvidence` 且 `proofPower=reverse`。
- normalized matrix `reverseEvidenceCount > 0`。
- standard gate 中 `supplyCarryGap=pass`。
- 至少一个正式机会 `canonicalScore > 70`。
- 不降低 70 分阈值，不伪造用户需求，不把货架 proof gap 当作 direct demand。

## 本轮不做

- 不解决动作卡差异化依据不足。
- 不接 `/get_sku_info_pro` SKU 详情增强。
- 不重写 business brief 可读性和动作卡文案。
- 不修 L2 eval 对新版 E2E brief 的旧结构兼容问题。
