# Next Steps

## 用户本机执行命令

请在本机终端执行：

```bash
cd /Users/yichen/Desktop/OntologyBrain/content_os

PYTHONDONTWRITEBYTECODE=1 content-os/.venv/bin/python \
  skills/core/shelf-market-intelligence/scripts/probe_shelf_data_completeness.py \
  --artifact-root projects/entryway-mat/opportunity_tasks/e2e_201829521 \
  --collection-plan projects/entryway-mat/opportunity_tasks/e2e_201829521/shelf/shelf_collection_plan_dataapi_v2.json \
  --timeout-sec 45
```

## 执行后检查命令

```bash
cd /Users/yichen/Desktop/OntologyBrain/content_os

content-os/.venv/bin/python - <<'PY'
import json
from pathlib import Path
p = Path("projects/entryway-mat/opportunity_tasks/e2e_201829521/shelf/probe/shelf_data_completeness_probe.json")
d = json.loads(p.read_text())
print("overallStatus=", d.get("overallStatus"))
print("sampleInputs=", json.dumps(d.get("sampleInputs", {}), ensure_ascii=False, indent=2))
print("quality=", json.dumps(d.get("quality", {}), ensure_ascii=False, indent=2))
for row in d.get("probeExecutions", []):
    if row.get("toolName") in {"dataapi.shelf.dim_ind_goods_m", "dataapi.shelf.agent_goods_id_fact_item_summary_d"}:
        print(json.dumps({
            "toolName": row.get("toolName"),
            "status": row.get("status"),
            "recordCount": row.get("recordCount"),
            "requestQueryParams": row.get("requestQueryParams"),
            "fieldCoverage": row.get("fieldCoverage", [])[:20],
            "warnings": row.get("warnings"),
            "rawResponsePath": row.get("rawResponsePath"),
        }, ensure_ascii=False, indent=2))
PY
```

## 判断标准

- 可以继续 E2E-3：
  - `dim_ind_goods_m.status=available`
  - `agent_goods_id_fact_item_summary_d.status=available` 或明确真实 `empty_data`
  - `rawSecretLeakageCount=0`

- 需要拆校准任务：
  - `agent_goods_id_fact_item_summary_d.status=parameter_error`
  - 拆 `TP-E2E-2m-c-a` 校准 `goods_id/start_time/end_time`。

- 需要重审自有商品边界：
  - `ownGoodsMarketGoodsMixingCount > 0`
  - 明确 `dim_ind_goods_m` 是否是自有商品池；如果不是，后续要拆 own seed 与 benchmark seed。

