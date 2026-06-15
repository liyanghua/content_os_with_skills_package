# Execution Process

1. 先复核 E2E-3 规范和当前产物状态，确认当前链路已经有 shelf raw/evidence，但内容侧 direct demand 仍缺失。
2. 修复 `opportunity-vector-optimizer` 的新品类泛化问题：
   - `category_profile.json` 使用 nested `category.categoryId/categoryName` 时，继续识别为入户地垫。
   - 新增入户地垫 category-aware demand buckets：购买入口、价格顾虑、防滑、吸水、刮泥除尘、门缝高度/尺寸适配、易清洁、视觉证明。
   - `visualProofGap` 从假发证明槽位切换为品类 proof standard：防滑、吸水、刮泥/除尘、门缝高度、易清洁。
   - `actionIntent` 模板在入户地垫下使用防滑/吸水/刮泥/尺寸/清洁语义。
   - 忽略 `qualityEval.overallPass=false` 的 legacy candidate cards，避免旧占位卡污染 lane-first candidates。
3. 修复 score gate 的新链路降级：
   - 当 legacy `resolved_parameter_pack.json` 缺失，但 `opportunity_optimization_result.json` 已存在时，生成 `optimizer_gap` score gate 产物，不再直接中断。
4. 顺序重跑 E2E-3 本地链路：
   - `build_evidence_pack.py`
   - `build_normalized_fact_matrix.py`
   - `build_opportunity_vector_optimizer.py`
   - `build_score_gate_result.py`
   - `build_action_evaluation.py`
   - `build_business_brief.py`
   - `build_run_eval_report.py`
5. `opportunity-execution-blueprint` 和 legacy `opportunity-action-plan` 未能执行，因为缺旧 reasoning signals；本轮不补造，改由 P2 `action_quality_report` 记录无 ready 动作。
6. 补充修复 `business_brief` validator 的 gap-only 合同：
   - 根因：`score_gate_result.scoreProfile.inputMode=optimizer_gap` 表示当前没有可评分正式机会，brief 正确为空，但 validator 仍按完整正式机会合同强制要求机会详情、动作卡和假发 proof tasks。
   - 处理：新增 `optimizer_gap` 检测；gap-only brief 只验 schema、70 分可见阈值、score gate source ref、基础可见章节、无工程字段泄露、无伪造机会/动作/评级。
   - 保护：完整机会 brief 仍走原严格合同，不放松行动卡和机会卡验收。

关键验证：

```text
pytest tests/test_insight_findings.py tests/test_opportunity_vector_optimizer.py -q
pytest tests/test_opportunity_score_gate_contract.py -q
pytest tests/test_business_brief_contract.py -q
python skills/core/opportunity-reasoning-report/scripts/validate_business_brief.py --artifact-root projects/entryway-mat/opportunity_tasks/e2e_201829521
rg -n "刘海|假发|高颅顶|遮白发|发缝|白发|头皮|网底|真人试戴|发性/问题" <entryway outputs>
```
