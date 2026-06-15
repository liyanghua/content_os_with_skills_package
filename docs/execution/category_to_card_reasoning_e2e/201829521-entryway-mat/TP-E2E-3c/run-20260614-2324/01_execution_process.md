# Execution Process

1. 新增红灯测试 `tests/test_e2e_business_brief_direct_renderer.py`。
2. 新增 direct renderer：
   - `build_e2e_business_brief.py`
   - `validate_e2e_business_brief.py`
3. 首轮 validator 失败：JSON 的 `sourceRefs` 被禁词规则误判为可见层泄露。
4. 修正 validator：`sourceRef/handoffId/gapId` 只检查 MD/HTML 可见层，JSON 保留机器溯源字段。
5. 注册 `opportunity-reasoning-report` skill 文档和 manifest。
6. 在真实 entryway-mat artifact root 上重建 `business_brief.json/md/html`。

关键命令：

```bash
PYTHONDONTWRITEBYTECODE=1 content-os/.venv/bin/python -m pytest tests/test_e2e_business_brief_direct_renderer.py -q
python3 skills/core/opportunity-reasoning-report/scripts/build_e2e_business_brief.py --artifact-root projects/entryway-mat/opportunity_tasks/e2e_201829521
python3 skills/core/opportunity-reasoning-report/scripts/validate_e2e_business_brief.py --artifact-root projects/entryway-mat/opportunity_tasks/e2e_201829521
```
