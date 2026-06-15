# Next Steps

## 重跑 runner 捕获响应摘要

```bash
PYTHONDONTWRITEBYTECODE=1 content-os/.venv/bin/python \
  skills/core/shelf-market-intelligence/scripts/run_shelf_collection.py \
  --artifact-root projects/entryway-mat/opportunity_tasks/e2e_201829521 \
  --collection-plan projects/entryway-mat/opportunity_tasks/e2e_201829521/shelf/shelf_collection_plan_dataapi_v2.json \
  --timeout-sec 45
```

然后查看：

```bash
python3 - <<'PY'
import json
from pathlib import Path
p = Path("projects/entryway-mat/opportunity_tasks/e2e_201829521/shelf/raw_shelf_manifest.json")
data = json.loads(p.read_text())
for item in data["toolExecutions"]:
    if item["toolName"] == "dataapi.growth.weekly_speed_goods":
        print(json.dumps(item, ensure_ascii=False, indent=2))
PY
```

## 判断分支

- 如果 warning 包含 `Non-JSON response ... status=502/503`：按 DataAPI 网关/服务失败记录，后续重试或联系接口侧。
- 如果 warning 包含 HTML 登录/鉴权页面：检查该 endpoint 是否需要不同权限或不同 gateway path。
- 如果 warning 为空响应：做日期分区 probe。
- 如果返回 `code=200,totalNum=0,result=[]`：改记为成功空结果，不再按 runner failure 处理。

