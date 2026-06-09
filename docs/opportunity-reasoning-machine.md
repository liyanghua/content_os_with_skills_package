# 用户可操作的机会推理机器

## 1. 文档目标

这份文档定义一个面向业务用户的“机会推理机器”。它不是普通市场报告，也不是自由白板，而是一个可以被用户操作的机会判断系统：系统先把证据、洞察、机会、缺口和动作抽象成卡片，再把卡片之间的语义关系组织成 Graph。用户通过拖拽、连接、启用或禁用不同卡片，形成不同的 active path，系统据此重新推导 GAP、机会可信度和行动卡。

最终目标是把 Content OS 现有的 evidence -> reasoning -> score -> blueprint -> action 链路显性化，让业务方能看懂、能操作、能复盘，也能把判断直接推进到执行。

## 2. 核心定义

### 2.1 场景定义

场景不是简单的“细分人群 X 需求”。这个表达能形成需求分组，但还不足以指导标题、主图、详情、内容和 SKU 动作。

更完整的定义是：

```text
场景 = 人群/角色
     x 任务/触发时刻
     x 使用情境
     x 约束条件
     x 期望结果
     x 顾虑/证明标准
```

场景卡需要回答六个问题：

| 维度 | 需要回答的问题 |
| --- | --- |
| 人群/角色 | 谁在发生这个需求？是身份、关系、职业、生命周期，还是消费心智？ |
| 任务/触发 | 什么事情让他开始寻找解决方案？ |
| 使用情境 | 他在哪里、什么时候、以什么方式使用？ |
| 约束条件 | 价格、时间、审美、风险、渠道、服务等限制是什么？ |
| 期望结果 | 他希望获得什么结果，包括功能结果和情绪结果？ |
| 顾虑/证明 | 他为什么不立刻买？需要看到什么证据才相信？ |

场景的价值是把抽象需求落到真实任务里。比如“发量少人群需要假发”还不够好；“上班通勤前希望 3 分钟修饰发缝、不能被同事看出假发感、需要主图证明自然过渡”才是可执行场景。

### 2.2 机会定义

机会不是“市场空白”。在供给充足的时代，真正完全无人满足的空白地带很少。更多机会来自承接低效：有人提到了需求，但没有证明；有人做了产品，但表达错位；内容种草很强，但货架承接弱；竞品覆盖了泛人群，但没有切中具体场景。

更适合 Content OS 的机会定义是：

```text
机会 = 已验证需求
     x 趋势/增长信号
     x 当前供给承接缺口
     x 我方可执行性
     x 可验证动作
```

一个机会至少需要满足四个条件：

1. 有真实需求证据，而不是只有内容热度或视觉吸引。
2. 有供给承接缺口，包括需求、证明、表达、货架、能力或数据缺口。
3. 能被我方某种动作承接，例如优化现有品、修主图、补详情、做内容验证、拆链接或开新品验证。
4. 能用短周期指标验证，而不是直接跳到正式投产或大规模投放。

### 2.3 三个边界

| 边界 | 正确处理 |
| --- | --- |
| 趋势不是需求 | 趋势说明“为什么现在”，但不能单独证明用户要买。 |
| 视觉承诺不是需求 | 主图、封面、视频第一帧只能提出承诺或假设，需要评论、评价、问答、客服、交易等证据验证。 |
| 内容热度不是需求 | 点赞、收藏、转发只能说明传播潜力，不能直接升级为强需求。 |

## 3. 卡片系统

卡片是业务方可以阅读和操作的最小推理单元。每张卡都必须有来源、核心判断、证据引用和状态。没有来源的卡只能是草稿，不能进入动作推导。

| 卡片类型 | 核心问题 | 核心要素 | 主要来源 |
| --- | --- | --- | --- |
| 场景卡 | 谁在什么任务里出现需求？ | 人群、触发、任务、情境、约束、期望、顾虑 | demand-analysis、insight-report |
| 需求卡 | 这个需求是否真实？ | pain/job、desired outcome、strength、supporting evidence、missing evidence | demand-analysis |
| 趋势卡 | 这个方向是否正在变大或变化？ | trend type、direction、lifecycle、strength、why now、saturation risk | trend-insight |
| 视觉承诺卡 | 内容或货架在承诺什么？ | visual promise、proof pattern、visual assets、why not demand、proof gap | visual-demand-probe |
| 机会卡 | 哪个机会主题值得验证？ | opportunity thesis、business meaning、evidence chain、score band、recommended path | insight-report、opportunity-score-gate |
| 用户事实卡 | 用户真实说了什么、做了什么？ | 评论、评价、问答、客服、搜索、复购、交易证据 | evidence-pack、demand-analysis |
| 竞品/爆品事实卡 | 市场和竞品如何承接？ | 标题、主图、详情、SKU、价格、评价、内容、成交表现 | shelf-market-intelligence、shelf-fit-analysis |
| 我方事实卡 | 我方当前能否承接？ | 自有 SKU、主图、详情、内容资产、评价、能力、约束 | metric-matrix、shelf-fit-analysis、client policy |
| GAP 卡 | 哪个关键差距阻止机会落地？ | gap type、severity、source ref、impact、required fix | insight-report、execution-blueprint、opportunity-action-plan |
| 动作卡 | 下一步做什么？ | action type、source path、execution brief、validation metric、blocked reason、kill criterion | opportunity-action-plan、execution/* |

## 4. 静态卡片报告

第一阶段先实现静态报告，不急着做拖拽画布。静态报告用于验证业务表达是否成立，也为后续 Graph Model 提供稳定卡片结构。

推荐呈现顺序：

```text
场景卡
  -> 需求卡 / 趋势卡 / 视觉承诺卡
  -> 机会卡
  -> 用户事实卡 / 竞品事实卡 / 我方事实卡
  -> GAP 卡
  -> 动作卡
```

对应 Mermaid：

```mermaid
flowchart LR
  A[场景卡] --> B[需求卡]
  A --> C[趋势卡]
  A --> D[视觉承诺卡]
  B --> E[机会卡]
  C --> E
  D --> E
  E --> F[用户事实卡]
  E --> G[竞品/爆品事实卡]
  E --> H[我方事实卡]
  F --> I[GAP 卡]
  G --> I
  H --> I
  I --> J[动作卡]
```

静态报告的核心不是展示所有材料，而是让用户看懂一条机会链：

```text
这个场景里有谁的什么需求
为什么现在值得看
内容和视觉承诺了什么
机会命题是什么
事实如何支持或反证
差距在哪里
下一步应该做什么
```

## 5. 卡片关系 Graph

动态推理链的底层是 Graph。卡片是 Node，语义关系是 Edge。

### 5.1 Node

```json
{
  "id": "trend_001",
  "type": "trend",
  "title": "轻薄自然感上升",
  "summary": "内容与货架都出现轻薄自然表达增长",
  "sourceRefs": ["reasoning/trend_signals.json#trendSignals/ts_001"],
  "confidence": "medium",
  "status": "supported"
}
```

Node 必须具备：

- `id`：全局唯一。
- `type`：卡片类型。
- `title`：业务可读标题。
- `summary`：一句话判断。
- `sourceRefs`：来源 artifact 或 evidence id。
- `confidence`：低、中、高。
- `status`：supported、partial、hypothesis、blocked、deprecated。

### 5.2 Edge

```json
{
  "id": "edge_001",
  "from": "trend_001",
  "to": "opportunity_001",
  "relationType": "supports",
  "weight": 0.6,
  "evidenceRefs": ["ev_123"],
  "ruleId": "trend_supports_opportunity"
}
```

Edge 必须具备：

- `from` 和 `to`：连接两个卡片。
- `relationType`：关系语义。
- `weight`：对目标卡的影响强度。
- `evidenceRefs`：支撑这条关系的证据。
- `ruleId`：这条边由哪个规则或来源生成。

### 5.3 关系类型

| relationType | 含义 | 示例 |
| --- | --- | --- |
| `supports` | 支持某个判断 | 趋势卡支持机会卡 |
| `validates` | 验证某个假设 | 用户事实验证视觉承诺 |
| `contradicts` | 反证或削弱 | 评价差评反证产品承接 |
| `reveals_gap` | 暴露缺口 | 竞品事实和我方事实形成证明 GAP |
| `can_carry` | 可承接 | 我方 SKU 能承接某场景 |
| `blocks` | 阻断 | 缺少需求证据阻断新品动作 |
| `degrades` | 降级 | 趋势证据弱，降低内容动作可信度 |
| `converts_to_action` | 转化为动作 | 证明 GAP 转成主图/详情补证动作 |

### 5.4 Graph Guardrails

Graph 不是自由连线，需要约束：

- 趋势卡不能单独生成动作卡。
- 视觉承诺卡不能单独证明需求。
- 内容热度不能直接升级为强需求。
- 没有事实卡支撑的机会卡必须降级为 hypothesis。
- 没有 GAP 卡的动作卡不能进入执行。
- 被 `blocks` 的路径只能生成补证据、补素材、补 SKU 或暂停动作。
- 每张动作卡必须能追溯到至少一个场景、一个证据链和一个 GAP。

## 6. 用户如何通过交互形成新的动作卡

动态画布的价值是让用户亲自操作推理链，而不是被动阅读 AI 报告。

### 6.1 用户操作

用户可以做五类操作：

1. 拖拽卡片：改变阅读位置和路径组织。
2. 连接卡片：声明或选择某种语义关系。
3. 启用/禁用卡片：决定某条推理链是否采纳某个证据。
4. 切换关系类型：例如把某个事实从 `supports` 改成 `contradicts`。
5. 固定 active path：保存当前机会推理路径，生成动作卡候选。

### 6.2 active subgraph

用户当前选择的一组卡片和边构成 active subgraph：

```text
active subgraph = selected nodes
                + enabled edges
                + pinned evidence
                + active opportunity
```

系统不会因为用户随便拖动位置就重写判断；只有当用户改变 active subgraph 的语义关系时，Action Deriver 才重新推导动作卡。

### 6.3 动作卡动态变化示例

路径 A：

```text
场景：上班通勤前快速修饰发缝
需求：自然、轻薄、不能被看出假发感
趋势：轻薄自然表达上升
竞品事实：竞品标题说自然，但主图缺少近景证明
我方事实：我方已有轻薄 SKU
GAP：证明 GAP + 表达 GAP
动作：重做主图近景证明、标题强调轻薄自然、详情首屏补佩戴证据
```

路径 B：

```text
场景：上班通勤前快速修饰发缝
需求：自然、轻薄、不能被看出假发感
趋势：轻薄自然表达上升
竞品事实：竞品已经有强主图、强评价、强 SKU 承接
我方事实：我方没有对应 SKU
GAP：产品承接 GAP
动作：新品小样验证、SKU 补位、先做内容验证而非直接改详情
```

同一个场景，由于竞品事实和我方事实不同，最终动作卡不同。这就是“机会推理机器”的核心体验。

## 7. 三层技术架构

系统分为三层：Graph Model、Canvas Overlay、Action Deriver。

```mermaid
flowchart TB
  subgraph ExistingSkills[现有 skills 产物]
    A1[demand-analysis]
    A2[trend-insight]
    A3[visual-demand-probe]
    A4[shelf-fit-analysis]
    A5[insight-report]
    A6[opportunity-score-gate]
    A7[execution-blueprint / action-plan]
  end

  subgraph GraphModel[Graph Model]
    B1[reasoning_canvas_graph.json]
    B2[Card Nodes]
    B3[Semantic Edges]
    B4[SourceRefs / EvidenceRefs]
  end

  subgraph CanvasOverlay[Canvas Overlay]
    C1[positions]
    C2[selectedCardIds]
    C3[manualEdges]
    C4[disabledEdges]
    C5[activePath]
  end

  subgraph ActionDeriver[Action Deriver]
    D1[active subgraph]
    D2[coverage summary]
    D3[gap diagnosis]
    D4[action rules]
    D5[action_derivation_result.json]
  end

  ExistingSkills --> GraphModel
  GraphModel --> CanvasOverlay
  CanvasOverlay --> ActionDeriver
  ActionDeriver --> E1[静态卡片报告]
  ActionDeriver --> E2[动态画布动作预览]
  ActionDeriver --> E3[execution/* briefs]
```

### 7.1 Graph Model

Graph Model 是系统事实层。它从现有 artifacts 中抽取卡片和关系，输出统一的 `reasoning_canvas_graph.json`。

建议结构：

```json
{
  "schemaVersion": "0.1.0",
  "taskId": "g1_insight_validation",
  "nodes": [],
  "edges": [],
  "sourceArtifacts": {},
  "qualityEval": {}
}
```

Graph Model 的职责：

- 归一化不同 skill 产物。
- 生成标准 card node。
- 生成标准 semantic edge。
- 保留 evidenceRefs 和 sourceRefs。
- 不根据用户交互改变事实本身。

### 7.2 Canvas Overlay

Canvas Overlay 是用户操作层。它不改写基础事实，只记录用户如何组织和选择卡片，建议落盘为 `canvas_session.json`。

建议结构：

```json
{
  "sessionId": "canvas_session_001",
  "graphRef": "reasoning_canvas_graph.json",
  "positions": {},
  "selectedCardIds": [],
  "manualEdges": [],
  "disabledEdges": [],
  "activePathId": "path_001",
  "savedPaths": []
}
```

Canvas Overlay 的职责：

- 保存拖拽位置。
- 保存用户手动创建的边。
- 保存被禁用的边。
- 保存当前 active path。
- 支持多个推理路径对比。

### 7.3 Action Deriver

Action Deriver 是动作推导层。它读取 Graph Model 和 Canvas Overlay，计算 active subgraph，再生成动作卡预览。

建议结构：

```json
{
  "schemaVersion": "0.1.0",
  "activePathId": "path_001",
  "coverage": {
    "scene": "covered",
    "demand": "strong",
    "trend": "medium",
    "visual": "partial",
    "shelf": "gap",
    "ownFit": "medium"
  },
  "derivedGaps": [],
  "actionCards": [],
  "blockedReasons": [],
  "qualityEval": {}
}
```

Action Deriver 的职责：

- 汇总 active subgraph 的证据覆盖。
- 识别 GAP 类型和严重度。
- 计算动作类型和动作状态。
- 输出 ready、blocked、degraded 三种动作卡。
- 不在每次拖拽时调用 LLM 重新推理。

## 8. 现有 skills 的抽象映射

现有 Content OS skills 已经具备动态推理机器的大部分底座。升级重点不是重写链路，而是把产物抽象成 card graph。

| 现有 skill | 抽象成的卡片/关系 | 升级重点 |
| --- | --- | --- |
| `data-collection` | 原始证据候选 | 标准化 evidence source |
| `shelf-market-intelligence` | 竞品/爆品事实卡、价格带事实卡 | 保留商品、价格、关键词、增长证据 |
| `evidence-pack` | 用户事实卡、商品事实卡、风险事实卡 | 统一 evidence id，支撑所有卡片追溯 |
| `demand-analysis` | 场景卡、需求卡 | 强化场景字段：触发、约束、顾虑、证明标准 |
| `trend-insight` | 趋势卡 | 强化 why now、生命周期、饱和风险 |
| `visual-demand-probe` | 视觉承诺卡 | 明确视觉承诺与真实需求的边界 |
| `shelf-fit-analysis` | 竞品事实卡、我方事实卡、GAP 卡 | 拆分承接缺口、证明缺口、表达缺口 |
| `insight-report` | 机会卡、跨阶段关系 | 输出 card-ready insight threads |
| `opportunity-score-gate` | 优先级、gate、推荐状态 | 为机会卡提供 score band 和阻断状态 |
| `opportunity-execution-blueprint` | 动作前置结构、material gaps | 为 Action Deriver 提供 pointer 和 gap |
| `opportunity-action-plan` | 动作卡、gapImpactGraph | 扩展成动态动作推导规则 |
| `execution/*` | 动作落地 brief | 接收 ready action card，生成执行资产 |

## 9. 升级路径

### Phase 1：静态卡片报告

先实现静态报告，固定顺序为：

```text
场景卡
  -> 需求卡 / 趋势卡 / 视觉承诺卡
  -> 机会卡
  -> 用户事实卡 / 竞品事实卡 / 我方事实卡
  -> GAP 卡
  -> 动作卡
```

交付物：

- `reasoning_canvas_report.md`
- `reasoning_canvas_report.html`
- `reasoning_canvas_report.pdf`

验收重点：

- 业务方能看懂机会链路。
- 每张卡都有来源。
- 动作卡能追溯到 GAP。
- 趋势、视觉、内容热度不会被误写成真实需求。

### Phase 2：Graph Artifact

新增 `reasoning_canvas_graph.json` 生成器。

输入：

- `evidence/evidence_pack.json`
- `reasoning/demand_signals.json`
- `reasoning/trend_signals.json`
- `reasoning/visual_hypotheses.json`
- `reasoning/shelf_fit_report.json`
- `insight/candidate_opportunity_cards.json`
- `opportunity/score_gate_result.json`
- `blueprints/execution_blueprint.json`
- `opportunity/opportunity_action_plan.json`

输出：

- `reasoning_canvas_graph.json`
- graph validator report

验收重点：

- node id 唯一。
- edge 指向存在。
- 每个 action node 至少有一个 GAP 来源。
- 不允许 trend、visual、content 直接生成 action。

### Phase 3：可交互动态画布

在现有 Next app 中新增机会推理画布页面。

页面区域：

- 左侧：卡片库。
- 中间：可拖拽画布。
- 右侧：当前推理路径、证据链、GAP、动作卡预览。
- 底部：动作卡候选列表。

交互能力：

- 拖拽卡片。
- 创建/禁用关系。
- 保存 active path。
- 对比多个路径。
- 实时更新动作卡状态。

验收重点：

- 用户改变 active path 后，动作卡能变化。
- 禁用关键证据后，机会或动作会降级。
- 被 `blocks` 的路径不会生成 ready action。

### Phase 4：动态执行联动

Action Deriver 输出 ready、blocked、degraded 动作卡。

规则：

- ready 动作进入 `execution/*` skills。
- blocked 动作显示需补证据、需补素材、需补 SKU。
- degraded 动作允许继续生成，但必须带风险提示和验证指标。

验收重点：

- 每个 execution brief 能追溯到 action card。
- 每个 action card 能追溯到 active path。
- 每个 active path 能追溯到 source artifacts。

## 10. 静态报告与动态画布的关系

静态报告和动态画布不是两个系统，而是同一套推理链的两个呈现阶段：

| 阶段 | 作用 | 用户能力 |
| --- | --- | --- |
| 静态卡片报告 | 让业务方先看懂系统如何判断机会 | 阅读、审阅、确认表达 |
| Graph Artifact | 把报告转成机器可读推理图 | 审计、验证、调试 |
| 动态画布 | 让用户操作卡片关系形成新路径 | 拖拽、连接、对比、生成动作 |
| 动态执行联动 | 把动作卡推进到执行 brief | 创建任务、生成素材、验证结果 |

先静态后动态，是为了避免直接做一个好看的画布，却没有稳定的业务语义。卡片语言先成立，动态推理才有意义。

## 11. 质量标准

### 11.1 卡片质量

- 每张卡有明确类型。
- 每张卡有业务可读标题。
- 每张卡有 sourceRefs。
- 每张卡有 confidence/status。
- 事实卡不写推断。
- 趋势卡不写成需求。
- 视觉承诺卡不写成需求。
- 动作卡必须有来源路径。

### 11.2 Graph 质量

- 所有 edge 的 from/to 都能解析到 node。
- 所有 action node 都能追溯到 GAP。
- 所有 opportunity node 都至少连接 demand 或 gap 相关节点。
- `blocks` 和 `degrades` 关系必须能影响动作状态。
- 用户手动 edge 必须通过合法性校验。

### 11.3 用户体验质量

- 用户能一眼看懂每张卡的角色。
- 用户能看到一条完整推理路径。
- 用户能理解为什么动作卡变化。
- 用户能看到哪些证据被启用、哪些被禁用。
- 用户能保存和对比多条路径。

## 12. 总结

用户可操作的机会推理机器，本质上是把市场洞察从“报告”升级为“可操作的证据推理图”。它把 Content OS 已有 skills 产出的证据、趋势、需求、视觉、货架、评分、GAP 和动作转成统一卡片，再用 Graph 关系显性化。

第一阶段要先做好静态卡片报告，让业务方看懂：

```text
场景 -> 需求/趋势/视觉承诺 -> 机会 -> 事实 -> GAP -> 动作
```

第二阶段再把它升级为动态卡片推理：

```text
Graph Model + Canvas Overlay + Action Deriver
```

这样，用户就不是在看一份 AI 写好的报告，而是在操作一台机会推理机器：选择不同证据、连接不同关系、看到不同 GAP，并得到不同的行动卡。
