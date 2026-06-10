# Golden Baseline Fixtures

`golden_baselines/<fixtureId>/` 是「人类已确认正确」的产物快照。每次跑链路 → `build_run_eval_report.py` → `diff_against_baseline.py` 与本目录对照。

## 当前已生成 baseline

| fixtureId | artifactRoot | overallPass | 说明 |
|---|---|---|---|
| `wig` | `projects/wig_bangs_validation/opportunity_tasks/g1_insight_validation/` | false | 完整链路产物，红灯来自 L2 业务质量（`duplicateOpportunityRate=0.6667`、`ownCoverageFalseOpportunityCount=1`），baseline 锁住「当前真实状态」，下次改动若把这两项压下来 → L3 显示 improvement |
| `children_desk_mat` | `projects/kids-desk-mat/opportunity_tasks/opp-20260528-001/` | false | 仅有 `task_brief` + `collection/*`，下游产物均缺，红灯来自 L0 `artifactCoverageRate≈0.1`。锁住此状态，主要给链路前端改动当锚点；机会质量类指标先记 0，等链路跑完再 promote |
| `sky_tree` | _未生成_ | — | 现有 `tenants/sky_tree/` 只有租户配置 overrides，没有 `projects/sky_tree*/opportunity_tasks/*/`。等真正跑过一次完整链路后，用 `--fixture-id sky_tree` 生成 baseline |

## 推荐固定 fixture

```text
sky_tree
  实际客户 + 实际品类，用于检测「客户 onboarding 链路」是否退化      待落地
wig
  examples/cross-category-validation 的 wig 锚点，通用品类                已就绪
children_desk_mat
  examples/cross-category-validation 的 children_desk_mat 锚点          已就绪
```

每个 fixture 目录结构：

```text
golden_baselines/<fixtureId>/
  metadata.json                  fixture 来源、commit、最后 promote 时间、人工审核记录
  L0_metrics.json                L0 指标快照
  L1_metrics.json                L1 指标快照
  L2_metrics.json                L2 指标快照
  artifacts_digest.json          关键产物的 sha256 指纹（剔除 timestamp / createdAt / taskId）
```

## promote 流程（人工把关）

只在以下情况 promote baseline：

```text
1. 改动是预期的策略升级，且业务侧确认 L2 指标变化方向是好的
2. 改动是 fixture 数据本身更新（新一批爬虫数据、新一批 shelf 接口数据）
3. 改动是 schema 升级，且已同步更新 contracts/*.py
```

绝不 promote 的场景：

```text
1. duplicateRate 上升 + 没有可解释原因
2. validatedOpportunityCount 下降 + 没有可解释原因
3. neutralityBlacklistHits 出现新命中
4. CI 失败时直接 promote「让红灯变绿」
```

`promote_baseline.py` 会强制要求 `--reason` 参数和 `--reviewer`，并写入 `metadata.json` 形成 audit trail。

## 与 cross-tenant-smoke 的区别

```text
cross-tenant-smoke (invariants.md I1-I7)
  断言「换 tenant 不变」                   适合 L0 跨租户不变量
golden_baselines (本目录)
  断言「同一 fixture 跨次稳定」              适合 L2 / L3 业务质量
两者互补，不互相替代
```