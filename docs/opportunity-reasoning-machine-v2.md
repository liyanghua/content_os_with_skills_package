# 洞察助手 2.0：用户可操作的机会推理机器

> 版本：v2.0  
> 定位：把洞察助手从“机会报告生成器”升级为“可审查、可调整、可执行、可复盘的机会推理系统”。  
> 适用范围：Content OS / 经营增长 OS 中的商机洞察、爆款打造、内容实验、货架优化、SKU 验证与执行 brief 生成。

---

## 1. 文档目标

这份文档定义洞察助手要达到的目标形态：**用户可操作的机会推理机器**。

它不是普通市场报告，也不是自由白板，而是一个面向业务用户的机会判断系统：

```text
证据 Evidence
  -> 卡片 Card
  -> 推理链 Opportunity Chain
  -> 图谱 Graph
  -> GAP 诊断
  -> 动作推导
  -> 执行 brief
  -> 验证回流
```

系统先把证据、场景、需求、趋势、视觉承诺、竞品事实、我方事实、机会、缺口和动作抽象成卡片，再把卡片之间的语义关系组织成 Graph。用户不是被动阅读 AI 报告，而是可以审查证据、启用或禁用卡片、切换推理路径，并看到机会可信度、GAP 和动作卡如何变化。

最终目标是把 Content OS 现有的：

```text
evidence -> reasoning -> score -> blueprint -> action
```

升级为：

```text
Evidence Pack
  -> Opportunity Reasoning Graph
  -> Editable Opportunity Chain
  -> GAP Diagnosis
  -> Action Deriver
  -> Execution Skill
  -> Validation Loop
```

这样，洞察助手不只是“发现机会”，而是能够**证明机会、解释缺口、推导动作、推进执行、验证结果**。

---

## 2. 产品定位

### 2.1 一句话定义

> 洞察助手 2.0 是一个机会推理工作台，它把 AI 生成的市场洞察转化为可审查、可调整、可执行的机会链，帮助业务用户判断一个机会为什么成立、哪里存在 GAP、下一步应该做什么、如何验证结果。

### 2.2 它解决的问题

传统 AI 洞察报告的问题是：

```text
AI 给出机会结论
业务方不知道为什么
不知道证据够不够
不知道竞品是否已经承接
不知道我方能不能做
不知道下一步该验证什么
也无法复盘这次判断为什么对或错
```

洞察助手 2.0 要解决的是：

| 问题 | 系统能力 |
| --- | --- |
| 机会判断黑盒 | 把判断拆成卡片和证据链 |
| 趋势、热度、需求混淆 | 强制区分趋势、视觉承诺、真实需求 |
| 报告无法执行 | 输出 GAP 和动作卡 |
| 动作缺少来源 | 每个动作追溯到场景、证据和 GAP |
| 用户无法参与判断 | 用户可启用、禁用、替换、对比路径 |
| 结果无法复盘 | 保存 active path、执行 brief 和验证指标 |

### 2.3 核心体验

用户看到的不是一篇长报告，而是一条可操作的机会链：

```text
这个场景里有谁的什么任务
为什么现在值得看
用户真实需求是否成立
内容和视觉正在承诺什么
竞品和爆品如何承接
我方目前能不能承接
关键 GAP 是什么
下一步应该做什么
用什么指标验证
```

用户可以做的是：

```text
审查证据
调整机会路径
禁用不认可的事实
补充我方事实
对比路径 A / B
查看动作为什么变化
把 ready 动作推进执行
```

---

## 3. 核心定义

### 3.1 场景定义

场景不是简单的“细分人群 × 需求”。这个表达只能形成需求分组，但不足以指导标题、主图、详情、内容、SKU 和投流动作。

更完整的定义是：

```text
场景 = 人群/角色
     × 任务/触发时刻
     × 使用情境
     × 约束条件
     × 期望结果
     × 顾虑/证明标准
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

示例：

```text
弱场景：发量少人群需要假发。
强场景：上班通勤前希望 3 分钟修饰发缝，不能被同事看出假发感，需要主图近景证明自然过渡。
```

强场景的价值是能够直接牵引：

```text
标题关键词
主图证明方式
详情首屏证据
短视频脚本
SKU 规格
评价运营
投流人群包
```

### 3.2 机会定义

机会不是“市场空白”。在供给充足的时代，真正无人满足的空白很少。更多机会来自**承接低效**：

```text
有人提到了需求，但没有证明
有人做了产品，但表达错位
内容种草很强，但货架承接弱
竞品覆盖了泛人群，但没有切中具体场景
用户有顾虑，但详情页没有消除顾虑
我方有 SKU，但没有被正确表达和证明
```

更适合 Content OS 的机会定义是：

```text
机会 = 已验证需求
     × 趋势/增长信号
     × 当前供给承接缺口
     × 我方可执行性
     × 可验证动作
```

一个机会至少需要满足五个条件：

1. 有真实需求证据，而不是只有内容热度或视觉吸引。
2. 有趋势或变化信号，用来解释“为什么现在值得看”。
3. 有供给承接缺口，包括需求、证明、表达、货架、能力或数据缺口。
4. 能被我方某种动作承接，例如优化现有品、重做主图、补详情、做内容验证、拆链接、补 SKU 或开新品小样验证。
5. 能用短周期指标验证，而不是直接跳到正式投产或大规模投放。

### 3.3 三个关键边界

| 边界 | 正确处理 | 错误处理 |
| --- | --- | --- |
| 趋势不是需求 | 趋势说明“为什么现在”，但不能单独证明用户要买 | 看到趋势词上升就判断需求强 |
| 视觉承诺不是需求 | 主图、封面、视频第一帧只能提出承诺或假设，需要评论、评价、问答、客服、交易等证据验证 | 看到视觉卖点强就判断需求成立 |
| 内容热度不是需求 | 点赞、收藏、转发只能说明传播潜力，不能直接升级为强需求 | 看到小红书爆文就判断商品机会成立 |

系统必须内置这些 guardrails：

```text
趋势卡不能单独生成动作卡。
视觉承诺卡不能单独证明需求。
内容热度不能直接升级为强需求。
没有事实卡支撑的机会卡必须降级为 hypothesis。
没有 GAP 卡的动作卡不能进入执行。
```

---

## 4. 卡片系统

### 4.1 卡片定位

卡片是业务用户可以阅读和操作的最小推理单元。

每张卡都必须有：

```text
明确类型
业务可读标题
一句话判断
来源引用 sourceRefs
证据引用 evidenceRefs
confidence
status
缺失证据 missingEvidence
可追溯路径 tracePath
```

没有来源的卡只能是草稿，不能进入动作推导。

### 4.2 卡片类型

| 卡片类型 | 核心问题 | 核心要素 | 主要来源 |
| --- | --- | --- | --- |
| 场景卡 Scene Card | 谁在什么任务里出现需求？ | 人群、触发、任务、情境、约束、期望、顾虑 | demand-analysis、insight-report |
| 需求卡 Demand Card | 这个需求是否真实？ | pain/job、desired outcome、strength、supporting evidence、missing evidence | demand-analysis、evidence-pack |
| 趋势卡 Trend Card | 这个方向是否正在变大或变化？ | trend type、direction、lifecycle、strength、why now、saturation risk | trend-insight |
| 视觉承诺卡 Visual Promise Card | 内容或货架在承诺什么？ | visual promise、proof pattern、visual assets、why not demand、proof gap | visual-demand-probe |
| 机会卡 Opportunity Card | 哪个机会主题值得验证？ | thesis、business meaning、evidence chain、score band、recommended path | insight-report、opportunity-score-gate |
| 用户事实卡 User Fact Card | 用户真实说了什么、做了什么？ | 评论、评价、问答、客服、搜索、复购、交易证据 | evidence-pack、demand-analysis |
| 竞品/爆品事实卡 Competitor Fact Card | 市场和竞品如何承接？ | 标题、主图、详情、SKU、价格、评价、内容、成交表现 | shelf-market-intelligence、shelf-fit-analysis |
| 我方事实卡 Own Fact Card | 我方当前能否承接？ | 自有 SKU、主图、详情、内容资产、评价、能力、约束 | metric-matrix、shelf-fit-analysis、client policy |
| GAP 卡 Gap Card | 哪个关键差距阻止机会落地？ | gap type、severity、source ref、impact、required fix | insight-report、execution-blueprint、opportunity-action-plan |
| 动作卡 Action Card | 下一步做什么？ | action type、source path、execution brief、validation metric、kill criterion | opportunity-action-plan、execution/* |

### 4.3 卡片状态

| status | 含义 | 使用规则 |
| --- | --- | --- |
| supported | 证据充分支持 | 可进入机会链和动作推导 |
| partial | 有部分证据，但还不完整 | 可进入 degraded 推导 |
| hypothesis | 假设状态 | 不可直接生成 ready 动作 |
| blocked | 被关键缺口阻断 | 只能生成补证据、补素材、补 SKU 或暂停动作 |
| deprecated | 已被新证据替代或证伪 | 不参与 active path |

### 4.4 通用 Node Schema

```json
{
  "id": "trend_001",
  "type": "trend",
  "title": "轻薄自然感表达上升",
  "summary": "内容与货架都出现轻薄自然表达增长，但仍需用户事实验证其购买需求强度。",
  "sourceRefs": ["reasoning/trend_signals.json#trendSignals/ts_001"],
  "evidenceRefs": ["ev_123", "ev_124"],
  "confidence": "medium",
  "status": "supported",
  "missingEvidence": ["缺少交易转化证据"],
  "tracePath": []
}
```

### 4.5 Opportunity Card Schema

```json
{
  "id": "opportunity_001",
  "type": "opportunity",
  "title": "通勤前 3 分钟自然修饰发缝机会",
  "thesis": "轻薄自然假发片在通勤快速修饰场景中存在证明缺口和表达缺口。",
  "businessMeaning": "可通过主图近景证明、标题强调轻薄自然、详情首屏补佩戴证据进行短周期验证。",
  "sceneRefs": ["scene_001"],
  "demandRefs": ["demand_001"],
  "trendRefs": ["trend_001"],
  "factRefs": ["user_fact_001", "competitor_fact_001", "own_fact_001"],
  "gapRefs": ["gap_001", "gap_002"],
  "scoreBand": "B",
  "confidence": "medium",
  "status": "degraded",
  "missingEvidence": ["缺少我方现有 SKU 的近景佩戴素材"],
  "recommendedPath": "content_and_shelf_proof_validation_first"
}
```

### 4.6 Action Card Schema

```json
{
  "id": "action_001",
  "type": "action",
  "title": "重做主图近景证明",
  "actionType": "main_image_proof_update",
  "state": "ready",
  "sourcePath": ["scene_001", "demand_001", "gap_001"],
  "requiredEvidence": ["user_fact_001", "own_fact_001"],
  "executionBriefRef": "execution/main_image_brief_001.json",
  "validationMetric": "CTR uplift",
  "secondaryMetric": "CVR uplift",
  "validationWindow": "7d",
  "killCriterion": "CTR uplift < 5% 且 CVR 无改善",
  "blockedReason": null
}
```

---

## 5. 静态机会链报告

第一阶段先实现静态报告，不急着做拖拽画布。

静态报告用于验证业务表达是否成立，也为后续 Graph Model 提供稳定的卡片结构。

### 5.1 推荐呈现顺序

```text
场景卡
  -> 需求卡 / 趋势卡 / 视觉承诺卡
  -> 机会卡
  -> 用户事实卡 / 竞品事实卡 / 我方事实卡
  -> GAP 卡
  -> 动作卡
```

### 5.2 Mermaid 表达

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

### 5.3 静态报告的核心问题

静态报告不是展示所有材料，而是让用户看懂一条机会链：

```text
这个场景里有谁的什么需求？
为什么现在值得看？
内容和视觉承诺了什么？
机会命题是什么？
事实如何支持或反证？
差距在哪里？
下一步应该做什么？
用什么指标验证？
```

### 5.4 静态报告验收标准

| 验收项 | 标准 |
| --- | --- |
| 业务可读 | 非技术业务用户能看懂机会链 |
| 可追溯 | 每张卡都有 sourceRefs 和 evidenceRefs |
| 边界清楚 | 趋势、视觉、内容热度不会被误写成真实需求 |
| 可执行 | 每张动作卡都能追溯到 GAP |
| 可验证 | 每张动作卡都有验证指标、周期和 kill criterion |

---

## 6. 卡片关系 Graph

动态推理链的底层是 Graph。卡片是 Node，语义关系是 Edge。

### 6.1 Graph Model 职责

Graph Model 是系统事实层。它从现有 artifacts 中抽取卡片和关系，输出统一的 `reasoning_canvas_graph.json`。

Graph Model 的职责：

```text
归一化不同 skill 产物
生成标准 card node
生成标准 semantic edge
保留 evidenceRefs 和 sourceRefs
保留 score 和 status
不根据用户交互改变事实本身
```

### 6.2 Graph JSON 结构

```json
{
  "schemaVersion": "0.2.0",
  "taskId": "g1_insight_validation",
  "domain": "wig",
  "nodes": [],
  "edges": [],
  "sourceArtifacts": {},
  "qualityEval": {},
  "generatedAt": "2026-06-11T00:00:00Z"
}
```

### 6.3 Edge Schema

```json
{
  "id": "edge_001",
  "from": "trend_001",
  "to": "opportunity_001",
  "relationType": "supports",
  "weight": 0.6,
  "evidenceRefs": ["ev_123"],
  "ruleId": "trend_supports_opportunity",
  "status": "system_generated"
}
```

### 6.4 关系类型

| relationType | 含义 | 示例 |
| --- | --- | --- |
| supports | 支持某个判断 | 趋势卡支持机会卡 |
| validates | 验证某个假设 | 用户事实验证视觉承诺 |
| contradicts | 反证或削弱 | 评价差评反证产品承接 |
| reveals_gap | 暴露缺口 | 竞品事实和我方事实形成证明 GAP |
| can_carry | 可承接 | 我方 SKU 能承接某场景 |
| blocks | 阻断 | 缺少需求证据阻断新品动作 |
| degrades | 降级 | 趋势证据弱，降低内容动作可信度 |
| converts_to_action | 转化为动作 | 证明 GAP 转成主图/详情补证动作 |
| needs_validation | 需要验证 | 视觉承诺需要用户事实验证 |
| hypothesis_only | 只能作为假设 | 内容热度只能提出机会假设 |

### 6.5 Edge 合法性矩阵

| From | To | 允许关系 | 说明 |
| --- | --- | --- | --- |
| Scene Card | Demand Card | supports | 场景触发需求 |
| Scene Card | Opportunity Card | supports | 场景支撑机会命题 |
| Demand Card | Opportunity Card | supports / contradicts | 真实需求是机会成立核心 |
| Trend Card | Opportunity Card | supports / degrades | 趋势只解释时机，不能单独成立机会 |
| Visual Promise Card | Demand Card | needs_validation / hypothesis_only | 视觉承诺不能直接证明需求 |
| Visual Promise Card | Gap Card | reveals_gap | 视觉承诺与证明不足可形成 proof gap |
| User Fact Card | Demand Card | validates / contradicts | 用户事实验证或反证需求 |
| User Fact Card | Visual Promise Card | validates / contradicts | 用户反馈验证视觉承诺 |
| Competitor Fact Card | Gap Card | reveals_gap / contradicts | 竞品强弱决定供给缺口 |
| Own Fact Card | Gap Card | reveals_gap / can_carry | 我方能力决定是否可承接 |
| Gap Card | Action Card | converts_to_action / blocks | GAP 是动作的直接来源 |
| Trend Card | Action Card | 禁止 | 趋势不能直接生成动作 |
| Visual Promise Card | Action Card | 禁止直接连接 | 必须经过需求验证或 GAP 诊断 |
| Content Heat Fact | Demand Card | hypothesis_only | 内容热度只能作为假设信号 |

### 6.6 Graph Guardrails

系统必须内置以下校验：

```text
1. 趋势卡不能单独生成动作卡。
2. 视觉承诺卡不能单独证明需求。
3. 内容热度不能直接升级为强需求。
4. 没有事实卡支撑的机会卡必须降级为 hypothesis。
5. 没有 GAP 卡的动作卡不能进入执行。
6. 被 blocks 的路径只能生成补证据、补素材、补 SKU 或暂停动作。
7. 每张动作卡必须能追溯到至少一个场景、一个证据链和一个 GAP。
8. 用户手动创建的 edge 必须通过 Edge 合法性矩阵。
9. deprecated 节点不得进入 active path。
10. action node 必须有 validationMetric、validationWindow 和 killCriterion。
```

---

## 7. 机会可信度模型

原有文档已经定义了 `confidence` 和 `weight`，但还需要明确机会可信度如何计算。

### 7.1 机会可信度公式

建议采用结构化评分，而不是完全依赖 LLM 自由打分。

```text
Opportunity Confidence Score
= Demand Evidence Score
+ Trend Timing Score
+ Supply Gap Score
+ Own Carry Score
+ Validation Feasibility Score
- Saturation Risk
- Evidence Missing Penalty
```

### 7.2 评分维度

| 维度 | 含义 | 典型证据 |
| --- | --- | --- |
| Demand Evidence Score | 真实需求是否成立 | 评论、评价、问答、客服、搜索、复购、交易 |
| Trend Timing Score | 是否有“为什么现在”的信号 | 平台内容增长、关键词增长、货架变化、季节周期 |
| Supply Gap Score | 当前市场承接是否低效 | 竞品标题/主图/详情/评价/SKU 缺口 |
| Own Carry Score | 我方是否能承接 | 自有 SKU、素材、评价、价格带、供应链能力 |
| Validation Feasibility Score | 是否能短周期验证 | 可改主图、可发内容、可补详情、可做小样 |
| Saturation Risk | 竞品是否已经强承接 | 强竞品、强评价、强投放、强内容矩阵 |
| Evidence Missing Penalty | 关键证据是否缺失 | 缺需求证据、缺交易证据、缺我方事实 |

### 7.3 Score Band

不要只输出一个分数，要输出业务可理解的 score band。

| Score Band | 含义 | 推荐动作 |
| --- | --- | --- |
| A | 高可信机会 | 可进入执行验证 |
| B | 中高可信机会 | 可进入轻量实验或局部货架优化 |
| C | 证据不足机会 | 先补证据或做小流量内容验证 |
| D | 暂停机会 | 不建议投入执行资源 |

### 7.4 机会状态规则

```text
如果 Demand Evidence 强 + Supply Gap 明确 + Own Carry 中高 + Validation Feasible
=> opportunity.status = supported，scoreBand = A/B

如果 Trend 强 + Visual Promise 强，但 Demand Evidence 弱
=> opportunity.status = hypothesis，scoreBand = C

如果 Demand Evidence 强，但竞品已经强承接，且我方无 SKU
=> opportunity.status = degraded，scoreBand = B/C，推荐新品小样或内容验证

如果 Demand Evidence 弱，且只有内容热度
=> opportunity.status = blocked，scoreBand = D，动作只能是补证据
```

---

## 8. GAP 诊断模型

GAP 是机会从“判断”进入“执行”的关键中间层。

没有 GAP，就不能直接生成动作。

### 8.1 GAP 类型

| GAP 类型 | 含义 | 典型动作 |
| --- | --- | --- |
| Demand Evidence GAP | 需求证据不足 | 补评论、问答、搜索、客服、交易证据 |
| Proof GAP | 用户需要证明，但货架没证明 | 主图近景证明、详情首屏证据、评价证据补强 |
| Expression GAP | 需求存在，但表达错位 | 改标题、主图文案、卖点层级、详情结构 |
| Shelf Carry GAP | 货架承接不足 | 拆链接、补 SKU、改价格带、优化组合 |
| Product Capability GAP | 产品能力不足 | 新品小样、打样、供应链验证 |
| Content Seeding GAP | 内容种草弱 | 小红书/短视频内容验证、达人脚本、素材实验 |
| Data GAP | 数据不足以判断 | 补采集、补样本、补对照组、补平台证据 |

### 8.2 GAP Card Schema

```json
{
  "id": "gap_001",
  "type": "gap",
  "gapType": "Proof GAP",
  "title": "自然过渡缺少近景证明",
  "summary": "用户顾虑是假发感明显，但我方主图和详情缺少发缝近景、佩戴前后对比和真实评价证明。",
  "severity": "high",
  "sourceRefs": ["shelf_fit_report.json#proof_gap_001"],
  "evidenceRefs": ["ev_user_001", "ev_own_003"],
  "impact": "降低点击后的信任和转化",
  "requiredFix": ["主图近景证明", "详情首屏佩戴证据", "评价截图补强"],
  "status": "supported"
}
```

### 8.3 GAP -> Action Mapping

| GAP | Ready 条件 | 动作类型 |
| --- | --- | --- |
| Demand Evidence GAP | 有趋势或视觉假设，但缺少用户事实 | 补证据采集、评论/问答/客服/搜索分析 |
| Proof GAP | 有需求证据 + 我方有 SKU 承接 | 主图证明、详情证据、评价运营 |
| Expression GAP | 需求强 + 竞品表达弱或我方表达错位 | 标题重写、主图文案重构、卖点排序 |
| Shelf Carry GAP | 需求强 + 我方 SKU/链接承接弱 | 拆链接、补 SKU、价格带调整 |
| Product Capability GAP | 需求强 + 我方无产品能力 | 新品小样验证、供应链打样、内容先验验证 |
| Content Seeding GAP | 需求假设存在但货架验证成本高 | 短视频脚本、小红书内容实验、达人投放测试 |
| Data GAP | 关键证据不足 | 补采集、补样本、补平台数据、补竞品池 |

---

## 9. 动作状态机

动作卡不是普通建议，而是可以进入执行系统的业务对象。

### 9.1 Action State

```text
candidate
  -> ready
  -> degraded
  -> blocked
  -> killed
  -> executed
  -> validated
  -> failed
```

### 9.2 状态定义

| 状态 | 含义 | 是否可执行 |
| --- | --- | --- |
| candidate | 系统生成的候选动作 | 不直接执行 |
| ready | 证据、GAP、我方承接和验证指标都满足 | 可进入 execution/* |
| degraded | 证据部分不足，但可做低成本实验 | 可执行，但必须带风险提示 |
| blocked | 被关键缺口阻断 | 不可执行，只能补证据/补素材/补 SKU |
| killed | 被规则或业务用户否决 | 不执行 |
| executed | 已生成执行 brief 或已执行 | 进入验证阶段 |
| validated | 指标验证通过 | 回流策略库 |
| failed | 指标验证失败 | 回流失败案例库 |

### 9.3 动作状态规则

```text
如果 action 有 GAP 来源 + demand evidence strong + ownFit medium/high + validationMetric 明确
=> ready

如果 demand evidence partial + trend medium/high + visual promise strong
=> degraded，允许内容验证，不允许商品大改

如果只有 trend，没有 demand/user fact
=> blocked，动作只能是补证据

如果竞品承接强 + 我方无 SKU
=> 不允许生成“改主图”ready 动作，只能生成 SKU/新品/内容验证动作

如果没有 killCriterion
=> action 不能进入 ready
```

---

## 10. 三层技术架构

系统分为三层：Graph Model、Canvas Overlay、Action Deriver。

```mermaid
flowchart TB
  subgraph ExistingSkills[现有 skills 产物]
    A1[data-collection]
    A2[evidence-pack]
    A3[demand-analysis]
    A4[trend-insight]
    A5[visual-demand-probe]
    A6[shelf-fit-analysis]
    A7[insight-report]
    A8[opportunity-score-gate]
    A9[execution-blueprint / action-plan]
  end

  subgraph GraphModel[Graph Model 事实层]
    B1[reasoning_canvas_graph.json]
    B2[Card Nodes]
    B3[Semantic Edges]
    B4[SourceRefs / EvidenceRefs]
    B5[Graph Validator]
  end

  subgraph CanvasOverlay[Canvas Overlay 用户操作层]
    C1[positions]
    C2[selectedCardIds]
    C3[manualEdges]
    C4[disabledEdges]
    C5[activePath]
    C6[savedPaths]
  end

  subgraph ActionDeriver[Action Deriver 动作推导层]
    D1[active subgraph]
    D2[coverage summary]
    D3[gap diagnosis]
    D4[opportunity confidence]
    D5[action state rules]
    D6[action_derivation_result.json]
  end

  ExistingSkills --> GraphModel
  GraphModel --> CanvasOverlay
  CanvasOverlay --> ActionDeriver
  ActionDeriver --> E1[静态卡片报告]
  ActionDeriver --> E2[动态路径预览]
  ActionDeriver --> E3[execution/* briefs]
  ActionDeriver --> E4[validation feedback]
```

### 10.1 Graph Model

Graph Model 是事实层。

建议输出：

```text
reasoning_canvas_graph.json
graph_validator_report.json
```

它负责：

```text
抽取 card nodes
抽取 semantic edges
生成 sourceRefs / evidenceRefs
执行 edge 合法性校验
执行 graph guardrails
生成质量报告
```

它不负责：

```text
记录用户拖拽位置
记录用户启用/禁用行为
根据用户偏好改写事实
直接生成执行 brief
```

### 10.2 Canvas Overlay

Canvas Overlay 是用户操作层。它不改写基础事实，只记录用户如何组织和选择卡片。

建议落盘为：

```text
canvas_session.json
```

结构：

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

职责：

```text
保存拖拽位置
保存用户手动创建的边
保存被禁用的边
保存当前 active path
支持多个推理路径对比
记录用户对证据的确认、质疑、替换
```

### 10.3 Action Deriver

Action Deriver 是动作推导层。它读取 Graph Model 和 Canvas Overlay，计算 active subgraph，再生成动作卡预览。

建议输出：

```text
action_derivation_result.json
```

结构：

```json
{
  "schemaVersion": "0.2.0",
  "activePathId": "path_001",
  "coverage": {
    "scene": "covered",
    "demand": "strong",
    "trend": "medium",
    "visual": "partial",
    "shelf": "gap",
    "ownFit": "medium"
  },
  "opportunityConfidence": {
    "score": 76,
    "scoreBand": "B",
    "status": "degraded",
    "reasons": []
  },
  "derivedGaps": [],
  "actionCards": [],
  "blockedReasons": [],
  "qualityEval": {}
}
```

职责：

```text
汇总 active subgraph 的证据覆盖
计算机会可信度
识别 GAP 类型和严重度
计算动作类型和动作状态
输出 ready、blocked、degraded 三类动作卡
不在每次拖拽时调用 LLM 重新自由推理
```

---

## 11. 用户交互设计

### 11.1 产品原则

动态画布不是自由白板，而是**可编辑的机会推理链**。

不要让业务用户从空白画布开始连线。更好的方式是：

```text
系统先生成 2-3 条候选机会路径
用户在候选路径上做审阅式编辑
系统根据用户编辑重新计算机会可信度、GAP 和动作状态
```

### 11.2 用户可操作能力

用户可以做五类操作：

1. 审查卡片：查看来源、证据、缺失证据和状态。
2. 启用/禁用卡片：决定某条推理链是否采纳某个证据。
3. 切换关系类型：例如把某个事实从 `supports` 改成 `contradicts`，但必须通过合法性校验。
4. 替换我方事实：例如补充“我方已有轻薄 SKU”或“我方没有对应 SKU”。
5. 保存 active path：保存当前机会推理路径，生成动作卡候选。

### 11.3 推荐页面结构

```text
左侧：卡片库
  - 场景
  - 需求
  - 趋势
  - 视觉承诺
  - 用户事实
  - 竞品事实
  - 我方事实
  - GAP
  - 动作

中间：机会链 / Graph 画布
  - 默认展示系统生成路径
  - 支持展开/折叠
  - 支持查看 edge 关系

右侧：推理解释面板
  - 当前 active path
  - 证据覆盖度
  - 机会可信度
  - GAP 诊断
  - 动作卡状态
  - blocked/degraded 原因

底部：动作卡候选列表
  - ready
  - degraded
  - blocked
  - validation metric
  - kill criterion
```

### 11.4 Active Subgraph

用户当前选择的一组卡片和边构成 active subgraph：

```text
active subgraph = selected nodes
                + enabled edges
                + pinned evidence
                + active opportunity
                + user overrides
```

系统不会因为用户随便拖动位置就重写判断。只有当用户改变 active subgraph 的语义关系时，Action Deriver 才重新推导动作卡。

### 11.5 路径对比示例

路径 A：我方有 SKU，竞品证明弱。

```text
场景：上班通勤前快速修饰发缝
需求：自然、轻薄、不能被看出假发感
趋势：轻薄自然表达上升
竞品事实：竞品标题说自然，但主图缺少近景证明
我方事实：我方已有轻薄 SKU
GAP：证明 GAP + 表达 GAP
动作：重做主图近景证明、标题强调轻薄自然、详情首屏补佩戴证据
```

路径 B：我方无 SKU，竞品承接强。

```text
场景：上班通勤前快速修饰发缝
需求：自然、轻薄、不能被看出假发感
趋势：轻薄自然表达上升
竞品事实：竞品已有强主图、强评价、强 SKU 承接
我方事实：我方没有对应 SKU
GAP：产品承接 GAP
动作：新品小样验证、SKU 补位、先做内容验证而非直接改详情
```

同一个场景，由于竞品事实和我方事实不同，最终动作卡不同。这就是机会推理机器的核心体验。

---

## 12. 现有 Skills 的抽象映射

现有 Content OS skills 已经具备动态推理机器的大部分底座。升级重点不是重写链路，而是把产物抽象成 card graph。

| 现有 skill | 抽象成的卡片/关系 | 升级重点 |
| --- | --- | --- |
| data-collection | 原始证据候选 | 标准化 evidence source |
| shelf-market-intelligence | 竞品/爆品事实卡、价格带事实卡 | 保留商品、价格、关键词、增长证据 |
| evidence-pack | 用户事实卡、商品事实卡、风险事实卡 | 统一 evidence id，支撑所有卡片追溯 |
| demand-analysis | 场景卡、需求卡 | 强化场景字段：触发、约束、顾虑、证明标准 |
| trend-insight | 趋势卡 | 强化 why now、生命周期、饱和风险 |
| visual-demand-probe | 视觉承诺卡 | 明确视觉承诺与真实需求的边界 |
| shelf-fit-analysis | 竞品事实卡、我方事实卡、GAP 卡 | 拆分承接缺口、证明缺口、表达缺口 |
| insight-report | 机会卡、跨阶段关系 | 输出 card-ready insight threads |
| opportunity-score-gate | 优先级、gate、推荐状态 | 为机会卡提供 score band 和阻断状态 |
| opportunity-execution-blueprint | 动作前置结构、material gaps | 为 Action Deriver 提供 pointer 和 gap |
| opportunity-action-plan | 动作卡、gapImpactGraph | 扩展成动态动作推导规则 |
| execution/* | 动作落地 brief | 接收 ready action card，生成执行资产 |

---

## 13. MVP 落地路径

### 13.1 Phase 1：静态机会链报告

目标：先证明业务表达成立。

交付物：

```text
reasoning_canvas_report.md
reasoning_canvas_report.html
reasoning_canvas_report.pdf
```

核心能力：

```text
从现有 artifacts 生成标准卡片
按固定顺序组织机会链
每张卡带 sourceRefs / evidenceRefs
每个动作卡追溯到 GAP
```

验收重点：

```text
业务方能看懂机会链
业务方能判断证据是否可信
业务方能理解 GAP 和动作的关系
趋势、视觉、内容热度不会被误写成真实需求
```

### 13.2 Phase 2：Graph Artifact + Validator

目标：把报告转成机器可读的推理图。

输入：

```text
evidence/evidence_pack.json
reasoning/demand_signals.json
reasoning/trend_signals.json
reasoning/visual_hypotheses.json
reasoning/shelf_fit_report.json
insight/candidate_opportunity_cards.json
opportunity/score_gate_result.json
blueprints/execution_blueprint.json
opportunity/opportunity_action_plan.json
```

输出：

```text
reasoning_canvas_graph.json
graph_validator_report.json
```

Validator 必须检查：

```text
node id 唯一
edge from/to 存在
edge relation 合法
每个 action node 至少有一个 GAP 来源
不允许 trend、visual、content heat 直接生成 action
blocked/degraded 是否影响动作状态
deprecated node 是否被排除
```

### 13.3 Phase 3：Action Deriver

目标：先不做复杂画布，先做动作推导面板。

输出：

```text
action_derivation_result.json
```

能力：

```text
读取 graph 和 active path
计算 evidence coverage
计算 opportunity confidence
诊断 GAP
生成 ready / degraded / blocked 动作卡
输出 blocked reason 和补证据建议
```

验收重点：

```text
禁用关键证据后，机会会降级
缺少 GAP 时，不生成 ready action
只有趋势或视觉承诺时，只生成补证据动作
我方承接能力变化后，动作类型会变化
```

### 13.4 Phase 4：审阅式交互路径

目标：在 Next app 中新增机会推理工作台。

页面能力：

```text
系统生成候选路径
用户启用/禁用卡片
用户切换部分关系类型
用户替换我方事实
用户保存 active path
用户对比路径 A/B
实时查看动作变化
```

注意：

```text
不是先做自由画布。
先做可编辑机会链。
自由画布是增强形态，不是 MVP 核心。
```

### 13.5 Phase 5：动态执行联动

目标：把 ready 动作推进到 execution skills。

规则：

```text
ready 动作进入 execution/* skills
degraded 动作允许继续生成，但必须带风险提示和验证指标
blocked 动作只能生成补证据、补素材、补 SKU 或暂停动作
```

验收重点：

```text
每个 execution brief 能追溯到 action card
每个 action card 能追溯到 active path
每个 active path 能追溯到 source artifacts
执行结果能回流到策略库和失败案例库
```

---

## 14. 质量标准

### 14.1 卡片质量

```text
每张卡有明确类型
每张卡有业务可读标题
每张卡有 sourceRefs
每张卡有 evidenceRefs
每张卡有 confidence/status
事实卡不写推断
趋势卡不写成需求
视觉承诺卡不写成需求
动作卡必须有来源路径
动作卡必须有验证指标和 kill criterion
```

### 14.2 Graph 质量

```text
所有 edge 的 from/to 都能解析到 node
所有 edge 的 relationType 都合法
所有 action node 都能追溯到 GAP
所有 opportunity node 都至少连接 demand 或 gap 相关节点
blocks 和 degrades 关系必须能影响动作状态
用户手动 edge 必须通过合法性校验
Graph 可被 replay 和 audit
```

### 14.3 Action Deriver 质量

```text
同一 active path 多次运行结果稳定
禁用关键证据后结果会合理降级
补充我方事实后动作能合理变化
没有 GAP 不生成 ready action
只有趋势/视觉/热度时不生成执行动作
每个动作都有 validation metric、window、kill criterion
```

### 14.4 用户体验质量

```text
用户能一眼看懂每张卡的角色
用户能看到一条完整推理路径
用户能理解为什么动作卡变化
用户能看到哪些证据被启用、哪些被禁用
用户能保存和对比多条路径
用户不需要从空白画布开始搭建 Graph
```

---

## 15. 业务验收样例

建议用 3 个典型类目验证系统是否成立。

### 15.1 假发：通勤修饰发缝

验证重点：

```text
场景是否足够具体
自然/轻薄/不假是否有用户事实支撑
竞品是否已经证明充分
我方是否有 SKU 承接
动作是改主图、补详情，还是新品验证
```

### 15.2 桌垫：防水防油真实买家秀场景

验证重点：

```text
内容热度是否被错误当成需求
真实评价是否证明防水防油需求
买家秀是否只是视觉承诺
我方素材是否能承接真实居家感
GAP 是证明、表达、素材，还是 SKU
```

### 15.3 窗帘：租房快速安装与遮光场景

验证重点：

```text
租房人群触发是否明确
安装难度是否是核心顾虑
遮光效果是否有评价证据
竞品是否用视频证明安装便利
我方动作是详情补证、视频脚本，还是 SKU 组合调整
```

每个样例都需要输出：

```text
静态卡片报告
reasoning_canvas_graph.json
graph_validator_report.json
action_derivation_result.json
路径 A/B 对比
执行 brief 样例
```

---

## 16. 工程实现建议

### 16.1 推荐目录结构

```text
opportunity-reasoning-machine/
  README.md
  schemas/
    card.schema.json
    edge.schema.json
    graph.schema.json
    canvas_session.schema.json
    action_derivation_result.schema.json
  src/
    extractors/
      evidence_to_cards.ts
      skills_to_graph.ts
    graph/
      build_graph.ts
      validate_graph.ts
      edge_legality_matrix.ts
    deriver/
      coverage.ts
      opportunity_confidence.ts
      gap_diagnosis.ts
      action_state_machine.ts
      derive_actions.ts
    reports/
      render_static_report.ts
      render_html_report.ts
    ui/
      opportunity_chain_page.tsx
  examples/
    wig_commute_hairline/
    table_mat_buyer_show/
    curtain_renter_install/
  tests/
    graph_validator.test.ts
    action_deriver.test.ts
    guardrails.test.ts
```

### 16.2 核心模块

| 模块 | 职责 |
| --- | --- |
| Card Extractor | 从现有 skill artifacts 抽取标准卡片 |
| Graph Builder | 生成 nodes 和 edges |
| Graph Validator | 校验 graph 合法性 |
| Edge Legality Matrix | 约束用户和系统生成的关系 |
| Opportunity Confidence | 计算机会可信度和 score band |
| GAP Diagnosis | 识别 GAP 类型和严重度 |
| Action State Machine | 计算 action state |
| Static Report Renderer | 生成 MD/HTML/PDF 报告 |
| Canvas Overlay | 记录用户操作，不改写事实层 |
| Action Deriver | 基于 active subgraph 生成动作卡 |

### 16.3 测试用例优先级

P0 测试：

```text
trend 不能直接生成 action
visual promise 不能直接证明 demand
没有 GAP 不能生成 ready action
只有内容热度时 opportunity 必须是 hypothesis 或 blocked
blocked path 只能生成补证据动作
禁用 demand evidence 后 action 降级
我方无 SKU 时不能生成主图优化 ready action
```

P1 测试：

```text
edge from/to 不存在时报错
manual edge 不合法时报错
deprecated node 不进入 active path
同一 active path 推导结果稳定
路径 A/B 产生不同 action cards
```

---

## 17. 最终结论

洞察助手 2.0 的核心不是“生成更漂亮的洞察报告”，而是把市场洞察升级为一套可操作的证据推理系统。

它的产品本质是：

```text
从报告生成
升级为机会链审查
再升级为 GAP 诊断
最终升级为动作推导和执行验证
```

最佳落地顺序是：

```text
Phase 1：静态机会链报告
Phase 2：Graph Artifact + Validator
Phase 3：Action Deriver
Phase 4：审阅式交互路径，不是自由画布
Phase 5：动态执行联动
```

一句话总结：

> 洞察助手不应该只做“发现机会”，而应该做“证明机会、解释缺口、推导动作、验证结果”的机会推理系统。

只有这样，它才能从普通 AI 报告工具，升级为品牌经营 OS 里的核心决策工作台。
