# Activation Matrix

| 用户意图 | 激活链路 |
| --- | --- |
| 接入新企业（导入策略文档与品牌规则） | `client-opportunity-policy --tenant-manifest tenants/<id>/tenant_manifest.json → parameter-pack-management` |
| 接入新品类（demand / trend / visual / shelf taxonomy） | author `categories/<id>/category_profile.json` → `parameter-pack-management` |
| 帮我找机会 / 看这个类目有没有机会 | `data-collection + shelf-market-intelligence optional → collection-visualization optional → evidence-pack → demand-analysis + trend-insight + visual-demand-probe + shelf-fit-analysis → insight-report → opportunity-card → opportunity-score-gate → opportunity-execution-blueprint → opportunity-action-plan → execution/*` |
| 调用天空树接口看货架/竞品/价格带/自有商品承接 | `shelf-market-intelligence → evidence-pack` |
| 展示采集结果 / 查看 MediaCrawler 输出 / 把 JSONL 转成采集卡片 | `collection-visualization` |
| 我已经有数据，帮我整理证据 | `evidence-pack` |
| 判断真实需求是否成立 | `demand-analysis → insight-report` |
| 这堆证据能看出什么趋势 | `trend-insight → insight-report` |
| 这些图片/视频里有什么需求信号 | `visual-demand-probe → demand-analysis → insight-report` |
| 判断内容机会能不能被商品承接 | `shelf-fit-analysis → opportunity-score-gate` |
| 把洞察变成可执行动作 | `opportunity-execution-blueprint → opportunity-action-plan → execution/*` |
| 这张机会卡能不能做 | `opportunity-score-gate → project-review-sandbox optional` |
| 货架侧标题优化 / 内容侧标题优化 | `title-optimizer` (executionStage = both) |
| 主图与首屏拍摄规格 | `main-image-spec` (executionStage = shelf) |
| 详情页 4 个 detail_block 模块 | `detail-page-builder` (executionStage = shelf) |
| 视频脚本 / 分镜 | `video-storyboard` (executionStage = content) |
| 种草文案 / 笔记脚本 | `content-script` (executionStage = content) |
| 一品百链 / 链接裂变 | `link-fission-planner` (executionStage = shelf, opportunity 级) |
| 新品方向 / 新品验证 | `new-product-validation` (executionStage = both, opportunity 级) |
| 按我们公司情况重新判断 | `enterprise-data-fusion → enterprise-strategy-calibration → opportunity-score-gate` |
| 学习这个类目的最佳判断参数 | `strategy-auto-research → parameter-pack-management` |
| 开个沙盘生成/修正机会 | `opportunity-sandbox-generation → sandbox-event-stream` |
| 开个沙盘评审这个机会 | `project-review-sandbox → sandbox-event-stream` |
| 把评审或实验结果沉淀下来 | `industry-memory → training-dataset-builder` |
| 把实验结果回流策略 | `experiment-feedback → industry-memory → parameter-pack-management / enterprise-strategy-calibration` |

## 当前可用完整链路

```text
industry-opportunity-brain
→ data-collection
→ collection-visualization optional
→ shelf-market-intelligence optional
→ content-category-aggregation
→ evidence-pack
→ demand-analysis
→ trend-insight
→ visual-demand-probe
→ shelf-fit-analysis
→ insight-report
→ opportunity-card
→ opportunity-score-gate
→ opportunity-execution-blueprint
→ opportunity-action-plan
→ execution/{title-optimizer, main-image-spec, detail-page-builder,
              video-storyboard, content-script,
              link-fission-planner, new-product-validation}
→ opportunity-sandbox-generation / project-review-sandbox
→ industry-memory / experiment-feedback / training-dataset-builder
```

## Onboarding 链路（新企业 / 新品类）

```text
tenants/<id>/tenant_manifest.json
→ client-opportunity-policy
→ client_opportunity_policy.json
→ parameter-pack-management (industry → category → tenant overlay)
→ resolved_parameter_pack.json
```

```text
categories/<id>/category_profile.json
→ parameter-pack-management
→ resolved_parameter_pack.json (含 demand/trend/visual/shelf taxonomy)
```

## 企业策略链路

```text
enterprise-data-fusion
→ enterprise-strategy-calibration
→ opportunity-score-gate
```

## 策略学习链路

```text
strategy-auto-research
→ parameter-pack-management
→ opportunity-score-gate
```

## 表达与执行分层

```text
opportunity-execution-blueprint   推理产物：pointer + render-map enum，零品类硬编码
opportunity-action-plan           handoff 产物：executionHandoffs[] 派发表
execution/<skillId>_brief.json    执行产物：每个 skill 自己的 normalized slice

shelfSide  : main-image-spec / detail-page-builder / link-fission-planner
contentSide: video-storyboard / content-script
both       : title-optimizer / new-product-validation
```

## 路由约束

- 没有 `execution_blueprint.json` 不能跑 `opportunity-action-plan`。
- 没有 `opportunity_action_plan.json` 中对应 `executionHandoffs[]` 条目，不能跑对应 `execution/*` skill。
- `status="blocked"` 的 handoff 必须先回看 blueprint 的 `materialGaps`，不要直接 force-run。
- `executionStage` 决定货架/内容分流；不要把 shelf 类 skill 用在 content 任务上。