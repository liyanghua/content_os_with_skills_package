# Execution Process

## 计划

1. 在 E2E 总流程规范中补充 `TP-E2E-2k`。
2. 写 keyword runner 合同测试，先验证失败。
3. 实现 DataAPI keyword runner。
4. 更新 skill 文档和 manifest。
5. 运行单测、shelf runner 回归和 skill loader 校验。
6. 回填本执行包的结果、差距和下一步。

## 过程记录

### RED

先新增 `tests/test_dataapi_keyword_runner_contract.py`，断言：

- `industry_keywords_7d` 返回空时仍继续执行 fallback 关键词源。
- `category_keywords_detail_v2 / ads_industry_keywords_summary_m / blue_keyword_7d_v2 / bluekeyword/trend / blue_keyword_relation` 都写入 `keyword/raw/`。
- `trigger_keyword_plan.json` 被回写 `metrics / sourceTrace / quality`。
- 产物全文不包含 `demandStrength`。

初次运行失败：

```text
FileNotFoundError: run_dataapi_keyword_collection.py
```

### GREEN

新增 `skills/core/shelf-market-intelligence/scripts/run_dataapi_keyword_collection.py`：

- 复用 `run_shelf_collection.py` 的 DataAPI env/auth/baseUrl、GET/POST、JSON 写盘和 secret leak 检查 helper。
- 支持首批 6 个关键词源：
  - `ads_industry_keywords_7d`
  - `ind/category_keywords_detail_v2`
  - `ads_industry_keywords_summary_m`
  - `blue_keyword_7d_v2`
  - `bluekeyword/trend`
  - `blue_keyword_relation`
- 将关键词指标归一为 `searchPopularity / searchPopularityStart / searchPopularityEnd / demandSupplyRatio / clickRate / payBuyers / payRate / tmallClickShare / isBlueKeyword`。
- 将租户配置词和 `mustCollectKeywords` 保留在排序结果中，接口无指标时写 gap。
- 将关联图谱和蓝海词补充到 `suggestedExpansionKeywords`。
- 输出 `keyword/raw_keyword_manifest.json` 和 `strategy/trigger_keyword_ranking_report.md`。

### Skill 挂载

更新：

- `skills/core/shelf-market-intelligence/SKILL.md`
- `skills/core/shelf-market-intelligence/skill_manifest.json`

新增脚本入口：

```text
run-keyword-intelligence -> scripts/run_dataapi_keyword_collection.py
```

### 回归修复

`tests/test_shelf_collection_runner_contract.py` 原先按 `scripts[1]` 假设 `build-candidates` 的位置。新增 runner 后改为按脚本名查找，避免 manifest 扩展时测试过窄。
