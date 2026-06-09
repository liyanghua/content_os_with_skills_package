# cross-tenant-smoke

固化的"跨 tenant 全链回归"。设计上把"跨 tenant"做成两次独立 artifact-root 跑下游全链，
共享同一份 upstream 信号，断言：

```text
A. 静态：skills/**/*.py 主体不含企业 id / 品类硬编码（CTL = code-time literal）
B. 动态：blueprint → action-plan → execution 七剑客 build+validate 全 overallPass
C. 引用：action-plan handoffs 与 execution briefs 的 scenarioRef 都在 blueprint 可反查
D. 跨租户不变量：两次 run（tenant_a / tenant_b）只换 tenant 标签 + override，但
   skills/* 一字不改：
     - blueprint scenario 数 / handoff 数 / execution skill 数完全一致
     - 两 run 的 7 个 brief.json 顶层 schema 等价（key 集合相同）
     - 任意 tenant 标识符不出现在 skills/**/*.py 主体（与 A 段呼应）
```

## 目录

```text
cross-tenant-smoke/
├── README.md
├── fixtures/
│   └── tenants/
│       ├── tenant_a/tenant_manifest.json    minimal manifest，仅含 id + categoryRefs
│       └── tenant_b/tenant_manifest.json    与 a 不同 id；其它结构完全相同
└── (artifacts at /tmp/cross_tenant_smoke/{tenant_a,tenant_b}/)
```

`fixtures/tenants/*` 故意保持极小：smoke 验证的是"运行链路对 tenant 的隔离性"，
不是企业策略本身的丰富度（那由 `content_os/tenants/<id>/` 承载）。

## 上游产物来源

smoke 不携带巨量上游产物（demand_signals / visual_hypotheses / shelf_fit_report /
candidate_opportunity_cards / score_gate_result / resolved_parameter_pack）。这些必须
先由真实链路产生一次。脚本通过环境变量 `SMOKE_UPSTREAM_DIR` 拿到它们：

```bash
export SMOKE_UPSTREAM_DIR=/tmp/blueprint_smoke   # 默认值
```

要求 `$SMOKE_UPSTREAM_DIR` 包含：

```text
insight/candidate_opportunity_cards.json
opportunity/score_gate_result.json
reasoning/{demand_signals,visual_hypotheses,shelf_fit_report}.json
strategy/resolved_parameter_pack.json
```

如未就位，脚本会立即报错并打印需要的路径清单。

## 跑法

```bash
# 默认上游 = /tmp/blueprint_smoke，输出根 = /tmp/cross_tenant_smoke
bash content_os/scripts/run_smoke.sh

# 自定义：
SMOKE_UPSTREAM_DIR=/path/to/upstream \
SMOKE_OUT_ROOT=/tmp/my_smoke \
bash content_os/scripts/run_smoke.sh
```

退出码 0 表示 A/B/C/D 四段全 PASS；非 0 时脚本会打印第一个失败段的诊断信息。