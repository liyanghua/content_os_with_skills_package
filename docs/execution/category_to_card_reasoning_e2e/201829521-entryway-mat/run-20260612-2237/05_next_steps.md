# Next Steps

## 本轮后建议

- 先由你审核 probe endpoint 目录和输出格式。
- 审核通过后执行 live probe，生成真实 `shelf/probe/shelf_data_completeness_probe.json/md`。
- 根据 live probe 结果拆后续 runner：
  - `TP-E2E-2n`：Competitor Benchmark Runner
  - `TP-E2E-2o`：Own Goods Operation Runner
  - `TP-E2E-2p`：Product Proof / Review Runner
  - `TP-E2E-2q`：Traffic / Link Validation Runner

## Live 验收命令

待实现后使用：

```bash
PYTHONDONTWRITEBYTECODE=1 content-os/.venv/bin/python \
  skills/core/shelf-market-intelligence/scripts/probe_shelf_data_completeness.py \
  --artifact-root projects/entryway-mat/opportunity_tasks/e2e_201829521 \
  --collection-plan projects/entryway-mat/opportunity_tasks/e2e_201829521/shelf/shelf_collection_plan_dataapi_v2.json \
  --timeout-sec 45
```

## Live 结果检查

```bash
PYTHONDONTWRITEBYTECODE=1 content-os/.venv/bin/python - <<'PY'
import json
from pathlib import Path
root = Path("projects/entryway-mat/opportunity_tasks/e2e_201829521")
probe = json.loads((root / "shelf/probe/shelf_data_completeness_probe.json").read_text(encoding="utf-8"))
print("overallStatus:", probe.get("overallStatus"))
print("quality:", json.dumps(probe.get("quality", {}), ensure_ascii=False, indent=2))
for item in probe.get("probeExecutions", []):
    print(item["group"], item["toolName"], item["status"], item["recordCount"], item["downstreamRole"])
PY
```
