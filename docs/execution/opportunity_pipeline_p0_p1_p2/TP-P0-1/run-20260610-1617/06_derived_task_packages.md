# 06 Derived Task Packages

## Summary

本轮发现 1 个非 TP-P0-1 范围内的问题，建议拆出派生任务。

## Derived Tasks

| Task ID | Title | Source gap | Priority | Blocking | Acceptance |
|---|---|---|---|---|---|
| `TP-P0-1a` | business brief blockedTodos 视觉缺口数量断言收口 | broad regression expected `缺视觉证据 ×2` but rebuilt g1 outputs `×3` | P0 diagnostic | no for TP-P0-1; optional before broad regression green | 明确 fixture 期望：若真实缺口为 3，则更新测试；若应为 2，则修 action-plan gap dedup |

## Notes

- 派生任务来源：`tests/test_business_brief_contract.py::test_business_brief_builds_json_md_html_and_business_sections`。
- 不应在 TP-P0-1 中直接修改业务简报逻辑或测试断言，因为当前 TP 目标是 lineage 写入。
