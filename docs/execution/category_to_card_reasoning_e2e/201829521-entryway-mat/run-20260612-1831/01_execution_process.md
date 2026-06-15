# 01 Execution Process

## 实施过程

1. 阅读 `TP-E2E-2e` 规范，确认 runner 需要从 “首批接口硬编码” 升级为 DataAPI tool registry 驱动。
2. 阅读现有 `run_shelf_collection.py`，确认当前 runner 只支持 legacy `sky_tree.*` → `/ind-api` / `/self-api` endpoint。
3. 先写 failing tests：
   - DataAPI plan 使用 env-key descriptor。
   - 请求使用 `relativeEndpointWhenBaseUrlIncludesData`，不走 `/ind-api`。
   - 请求包含 `tenantId/userId` query 和 CA headers。
   - Manifest 不包含 secret 明文。
   - 未支持 enabled tool 进入 `unsupported_tool_gap`。
4. 运行测试，确认新 DataAPI tests 失败，失败原因是 runner 仍报告 `sky_tree_market_insight` 且忽略 unknown DataAPI tool。
5. 实现 adapter：
   - 增加 `.env` 解析和 env descriptor resolution。
   - 增加 DataAPI source config 解析。
   - 增加签名兼容的 `invoke_post_json()`，保持 legacy fake post tests 可用。
   - 增加 DataAPI endpoint resolver。
   - 增加 DataAPI simple tool execution。
   - 增加 DataAPI price-band dependent tool execution。
   - 增加 trigger keyword fallback，用 `strategy/trigger_keyword_plan.json` 补 price-band goods 关键词。
   - 增加 redacted source 和 quality metrics。
6. 更新 `shelf-market-intelligence/SKILL.md`，记录 runner 已同时支持 legacy Sky Tree 和 DataAPI v2。
7. 对 entryway-mat 运行 DataAPI plan：
   - sandbox 内调用被 `Operation not permitted` 阻止。
   - escalation 请求被 approval 服务拒绝，未能进行真实联网采集。
8. 更新 entryway-mat manifests 和 gap report：
   - adapter implemented。
   - auth env keys present。
   - endpoint family valid。
   - raw rows 仍未采集，E2E-3 仍 blocked。

## 关键命令

```bash
PYTHONDONTWRITEBYTECODE=1 content-os/.venv/bin/python -m pytest \
  tests/test_shelf_collection_runner_contract.py -q
```

```bash
PYTHONDONTWRITEBYTECODE=1 content-os/.venv/bin/python \
  skills/core/shelf-market-intelligence/scripts/run_shelf_collection.py \
  --artifact-root projects/entryway-mat/opportunity_tasks/e2e_201829521 \
  --collection-plan projects/entryway-mat/opportunity_tasks/e2e_201829521/shelf/shelf_collection_plan_dataapi_v2.json \
  --timeout-sec 45
```

## 关键问题

真实 DataAPI 请求在当前 Codex sandbox 内失败：

```text
<urlopen error [Errno 1] Operation not permitted>
```

按权限规则尝试 escalation，但 approval 服务返回 settlement/pricing 侧错误，命令没有获得外网执行机会。因此本轮不能宣称真实 API 数据采集通过，只能宣称 adapter 和 contract tests 通过。
