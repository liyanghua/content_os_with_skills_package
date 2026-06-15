# Execution Process

## 计划

1. 补充 `TP-E2E-2m` 规范。
2. 写 probe runner failing test。
3. 实现 DataAPI shelf completeness probe runner。
4. 更新 skill 文档与 manifest。
5. 运行单测和 loader 校验。
6. 回填执行包结果、差距和下一步。

## 过程记录

### RED

新增 `tests/test_shelf_data_completeness_probe_contract.py`，断言：

- probe runner 能生成 `shelf/probe/shelf_data_completeness_probe.json` 和 `.md`。
- 候选 endpoint 数量不少于 20。
- 每个 probe row 有 `downstreamRole / proofPower / recommendedStage`。
- 接口能区分 `available / empty_data / failed`。
- 依赖商品 ID 的接口使用真实 raw 中的 `goods_id`，不伪造商品 ID。
- manifest/report 不泄漏 `tenantId / userId / appCodeKey / appCode` 明文。
- probe 不出现 `demandStrength`。

初次运行失败：

```text
FileNotFoundError: probe_shelf_data_completeness.py
```

### GREEN

新增 `skills/core/shelf-market-intelligence/scripts/probe_shelf_data_completeness.py`：

- 复用 `run_shelf_collection.py` 的 DataAPI runtime/env/auth helper。
- 内置首批 33 个候选 endpoint，覆盖：
  - 类目趋势/指标口径
  - 竞争格局/竞品
  - 自有商品/经营指标
  - 视觉/详情页
  - 评论/问大家
  - 投流/链接验证
- 从已有 `shelf/raw/*.json` 抽取 `goods_id` 作为 probe 输入；没有商品 ID 时标记 `skipped_missing_dependency`。
- 对每个接口记录 `status / recordCount / fieldCoverage / warnings / downstreamRole / proofPower / recommendedStage / knownDocIssues`。
- 输出 JSON 和 Markdown 报告，不生成业务结论。

### Skill 挂载

更新：

- `skills/core/shelf-market-intelligence/SKILL.md`
- `skills/core/shelf-market-intelligence/skill_manifest.json`

新增脚本入口：

```text
probe-shelf-completeness -> scripts/probe_shelf_data_completeness.py
```
