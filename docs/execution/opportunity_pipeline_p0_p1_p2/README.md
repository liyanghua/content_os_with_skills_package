# P0 / P1 / P2 任务包执行文档机制

本目录用于记录 `docs/specs/implementation_roadmap_p0_p1_p2.md` 中每个 `TP-{phase}-{seq}` 的执行过程、结果、评估、差距和后续任务。

它是执行历史，不是规范本身；规范仍以 `docs/specs/` 下的 roadmap 和 companion specs 为准。

## 目录约定

每个任务包可以多轮执行。每轮 run 使用独立目录，避免覆盖历史。

```text
docs/execution/opportunity_pipeline_p0_p1_p2/
  TP-P0-1/
    run-YYYYMMDD-HHMM/
      00_task_brief.md
      01_execution_process.md
      02_result_artifacts.md
      03_evaluation_report.md
      04_gap_to_target.md
      05_next_steps.md
      06_derived_task_packages.md
      artifacts_manifest.json
```

模板位于：

```text
docs/execution/opportunity_pipeline_p0_p1_p2/templates/
```

## Run 状态

```text
planned       已创建执行包，尚未开始
in_progress   正在执行
passed        目标指标达到阈值，测试通过，可进入依赖任务
partial_pass  主流程可用但仍有明确缺口，需说明是否阻塞后续
blocked       缺数据、缺接口、架构冲突或测试无法通过
superseded    本 run 被后续 run 替代，保留历史
```

## 执行流程

1. 为当前 TP 创建 `TP-*/run-YYYYMMDD-HHMM/`。
2. 从 `templates/` 复制 7 个 Markdown 模板和 `artifacts_manifest.template.json`。
3. 将 `artifacts_manifest.template.json` 重命名为 `artifacts_manifest.json`。
4. 从 roadmap 复制当前 TP 的 scope / inputs / outputs / metric / verify 到 `00_task_brief.md`。
5. 执行前记录 baseline 或上一轮评估结果。
6. 只实施当前 TP 范围内的改动。
7. 生成目标 artifacts，并在 `02_result_artifacts.md` 中记录路径、hash、生成时间和摘要。
8. 跑最小测试与必要回归，并在 `03_evaluation_report.md` 中记录指标 actual / target。
9. 若未达标，在 `04_gap_to_target.md` 写明原因、风险、是否阻塞。
10. 若出现超出当前 TP 的问题，在 `06_derived_task_packages.md` 拆出新任务包，不扩大当前 TP。

## 推进规则

- P0 阶段严格按顺序推进：`TP-P0-1 -> TP-P0-2 -> TP-P0-3 -> TP-P0-4`。
- P1 阶段先完成 `TP-P1-1`，再做 fact matrix、persona 收口和 findings。
- P2 阶段等 `action_quality_report` 稳定后再接 business brief。
- 只有 `passed` 或被明确接受的 `partial_pass` 才能进入依赖它的后续任务。
- 单个 TP 不建议直接 promote golden baseline；phase 完成后再统一更新。

## 大文件记录原则

大型 JSON、HTML、截图或报告不复制进执行包，只记录：

- 产物路径
- sha256 或 git hash
- generatedAt
- 关键指标摘要
- 对应命令

