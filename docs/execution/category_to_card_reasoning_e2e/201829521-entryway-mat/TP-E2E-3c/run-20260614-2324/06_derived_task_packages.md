# Derived Task Packages

继承：

- `TP-E2E-3d：Own/Competitor Proof Gap Binder`
- `TP-E2E-3i：Action-specific Evidence Tightening`

新增：

## TP-E2E-3c-merge：Merge Direct Brief Renderer Into Generic Builder

优先级：P2

来源：当前新品类 E2E 使用 `build_e2e_business_brief.py` 直接渲染；长期应回并到通用 `build_business_brief.py`。

验收：

- 通用 builder 在存在 `opportunity_standard_gate` 时自动选择 gate-aware brief mode。
- 旧 wig 合同测试不回退。
- 新 entryway direct brief 测试继续通过。
