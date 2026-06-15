# Gap To Target

差距：

1. 仍没有正式机会卡，只有待补证机会候选。
2. 标题和内容脚本动作卡仍显示 `needs_action_specific_proof`，行动依据还偏机会级。
3. 简报是 E2E direct renderer，尚未回并到旧 `build_business_brief.py` 的通用逻辑。

影响：

- 可以用于当前新品类 E2E 验收和 open_llm_wiki 导出。
- 不应作为“正式机会已成立”的业务结论。

后续：

- `TP-E2E-3d` 补自有/竞品证明绑定。
- `TP-E2E-3i` 收紧标题/内容脚本动作专属依据。
- 后续把 direct renderer 的能力回并到通用 business brief builder。
