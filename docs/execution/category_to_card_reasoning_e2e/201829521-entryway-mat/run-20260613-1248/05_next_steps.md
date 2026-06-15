# Next Steps

## 建议人工验收命令

```bash
cd /Users/yichen/Desktop/OntologyBrain/content_os

PYTHONDONTWRITEBYTECODE=1 content-os/.venv/bin/python \
  skills/core/shelf-market-intelligence/scripts/probe_shelf_data_completeness.py \
  --artifact-root projects/entryway-mat/opportunity_tasks/e2e_201829521 \
  --collection-plan projects/entryway-mat/opportunity_tasks/e2e_201829521/shelf/shelf_collection_plan_dataapi_v2.json \
  --timeout-sec 45
```

验收重点：

```bash
content-os/.venv/bin/python - <<'PY'
import json
from pathlib import Path
p = Path("projects/entryway-mat/opportunity_tasks/e2e_201829521/shelf/probe/shelf_data_completeness_probe.json")
d = json.loads(p.read_text())
print(d["sampleInputs"])
for row in d["probeExecutions"]:
    if row["toolName"] in {"dataapi.shelf.dim_ind_goods_m", "dataapi.shelf.agent_goods_id_fact_item_summary_d"}:
        print(row["toolName"], row["status"], row["recordCount"], row.get("fieldCoverage", [])[:10], row.get("warnings"))
print(d["quality"])
PY
```

## 后续任务建议

- 若 agent 商品核心指标 live 可用，推进商品级 raw runner，把可用 endpoint 从 probe 升级为正式 collection plan。
- 若 live 返回 `empty_data`，记录为数据缺口，不阻塞竞品/市场事实链路。
- 若 live 返回 `parameter_error`，拆 `TP-E2E-2m-c-a` 校准 `start_time/end_time` 或 `goods_id` 参数。

