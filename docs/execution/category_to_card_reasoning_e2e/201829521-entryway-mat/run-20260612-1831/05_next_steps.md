# 05 Next Steps

## 建议下一步

1. 人工在本机 shell 重跑 DataAPI runner：

```bash
PYTHONDONTWRITEBYTECODE=1 content-os/.venv/bin/python \
  skills/core/shelf-market-intelligence/scripts/run_shelf_collection.py \
  --artifact-root projects/entryway-mat/opportunity_tasks/e2e_201829521 \
  --collection-plan projects/entryway-mat/opportunity_tasks/e2e_201829521/shelf/shelf_collection_plan_dataapi_v2.json \
  --timeout-sec 45
```

2. 重跑后检查：

```bash
python3 - <<'PY'
import json
from pathlib import Path
m = json.loads(Path("projects/entryway-mat/opportunity_tasks/e2e_201829521/shelf/raw_shelf_manifest.json").read_text(encoding="utf-8"))
print(m["overallStatus"])
print(m["quality"])
for e in m["toolExecutions"]:
    print(e["toolName"], e["status"], e["recordCount"], e["rawResponsePath"])
PY
```

3. 若真实 DataAPI 返回空：
   - 保留 `recordCount=0`。
   - 确认 API 返回体和业务日期。
   - 不用样例数据替代。

4. 若真实 DataAPI 成功：
   - 生成 `shelf/raw/*.json`。
   - 更新 `raw_data_manifest.json` 和 `data_gap_report.md`。
   - 再进入 E2E-2 内容采集或 E2E-3。

## 审核建议

本轮建议审核：

- DataAPI branch 是否足够通用。
- secret redaction 是否满足要求。
- `unsupported_tool_gap` 是否符合后续扩展 DataAPI 全目录的策略。
- 是否接受 `partial_pass` 并允许在本机重跑后更新 artifacts。
