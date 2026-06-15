# Next Steps

## 本轮后建议

- 由你审核本轮 runner 代码和执行包。
- 审核通过后执行 live 验收命令，生成真实 keyword raw 和排序报告。
- live run 后重点检查：
  - `keyword/raw_keyword_manifest.json.toolExecutions[].status`
  - `quality.mustCollectKeywordMetricCoverageRate`
  - `quality.keywordProxyBoundaryPass`
  - `dataGaps[]` 是否清楚解释空数据/失败。
- 如果真实关键词指标可用，再进入后续 `TP-E2E-3a` emergent lane discovery 或回到 E2E-3 正向链路。

## Live 验收命令

待实现后使用：

```bash
PYTHONDONTWRITEBYTECODE=1 content-os/.venv/bin/python \
  skills/core/shelf-market-intelligence/scripts/run_dataapi_keyword_collection.py \
  --artifact-root projects/entryway-mat/opportunity_tasks/e2e_201829521 \
  --keyword-plan projects/entryway-mat/opportunity_tasks/e2e_201829521/strategy/trigger_keyword_plan.json \
  --collection-plan projects/entryway-mat/opportunity_tasks/e2e_201829521/shelf/shelf_collection_plan_dataapi_v2.json \
  --timeout-sec 45
```

## Live 结果检查

```bash
PYTHONDONTWRITEBYTECODE=1 content-os/.venv/bin/python - <<'PY'
import json
from pathlib import Path
root = Path("projects/entryway-mat/opportunity_tasks/e2e_201829521")
manifest = json.loads((root / "keyword/raw_keyword_manifest.json").read_text(encoding="utf-8"))
print("overallStatus:", manifest.get("overallStatus"))
print("quality:", json.dumps(manifest.get("quality", {}), ensure_ascii=False, indent=2))
for item in manifest.get("toolExecutions", []):
    print(item.get("toolName"), item.get("status"), item.get("recordCount"), item.get("rawResponsePath"))
PY
```
