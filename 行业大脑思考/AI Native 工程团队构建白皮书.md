# AI Native 工程团队构建白皮书

# 如何搭建 AI-native 工程团队

重要参考：[https://mp.weixin.qq.com/s/cK0aMR1wtjV\_BJk1OTqIxA](https://mp.weixin.qq.com/s/cK0aMR1wtjV_BJk1OTqIxA)

## 从“使用 AI 工具”到“重构工程生产系统”

---

## 0. 摘要

AI-native 工程团队不是简单让每个成员使用 Cursor、Claude Code、Codex、Copilot 或各类 Agent 工具，而是用 AI 重新设计整个工程生产系统。

传统工程组织的核心瓶颈是人力不足、开发周期长、沟通成本高。但当 AI 大幅提升代码生成、文档生成、测试生成和方案设计速度之后，新的瓶颈会迁移到：

```text
任务定义不清
上下文缺失
代码 Review 拥堵
测试不足
部署风险上升
实验不可复用
知识无法沉淀
业务效果无法评估

```

因此，AI-native 工程团队的核心不是“更快写代码”，而是建立一套新的组织能力：

> **任务可追踪、上下文可复用、代码可审查、结果可评测、经验可沉淀、系统可持续进化。**

本白皮书提出一套适合创业团队、AI SaaS 团队、Agent 产品团队、经营增长 OS 团队的 AI-native 工程团队建设方法，覆盖：

1.  AI-native 工程团队的定义
    
2.  传统工程团队的瓶颈迁移
    
3.  AI 如何重构工程生产系统
    
4.  新的组织角色与团队结构
    
5.  TaskRun / Skill Registry / Eval Harness / SimGym 四大内部平台
    
6.  从个人到团队的落地路径
    
7.  90 天实施路线图
    
8.  评估指标与治理机制
    
9.  常见误区与避坑建议
    

---

# 1. 背景：为什么需要 AI-native 工程团队？

## 1.1 工程团队正在进入新阶段

过去的软件工程团队主要围绕人类协作设计：

```text
产品提出需求
  ↓
工程师理解需求
  ↓
工程师写代码
  ↓
人工 Review
  ↓
测试
  ↓
上线
  ↓
用户反馈

```

这个流程的核心假设是：

> **代码生产速度主要受人类工程师能力限制。**

但在 AI coding 工具普及之后，这个假设正在失效。

现在，一个工程师可以在 AI 辅助下快速完成：

*   PRD 草稿
    
*   技术方案
    
*   数据模型
    
*   API 设计
    
*   前端页面
    
*   后端接口
    
*   单元测试
    
*   重构方案
    
*   文档
    
*   代码 Review
    
*   Bug 修复建议
    

结果是：  
**代码生成速度变快了，但组织的整体交付质量不一定提升。**

---

## 1.2 新瓶颈不在“写代码”，而在“质量闭环”

当 AI 让代码生成变得更快之后，工程团队会面临新的瓶颈：

| 传统瓶颈 | AI 加速后的新瓶颈 |
| --- | --- |
| 开发慢 | PR 数量暴涨 |
| 人手不够 | Review 跟不上 |
| 文档不足 | 文档很多但质量不稳定 |
| 测试覆盖不够 | AI 改动大，回归风险更高 |
| 上线慢 | 回滚、修复、排查成本上升 |
| 经验靠人传递 | AI 产物散落，无法沉淀 |
| 项目靠项目经理推进 | Agent 任务缺少状态与责任追踪 |

所以 AI-native 工程团队的重点不是“让每个人多用 AI”，而是：

> **围绕 AI 重新设计工程生产、质量控制、反馈学习和资产沉淀机制。**

---

# 2. AI-native 工程团队的定义

## 2.1 基本定义

AI-native 工程团队是指：

> **以 AI 为核心生产力，以任务系统为组织载体，以上下文编译为输入方式，以评测体系为质量闸门，以资产沉淀为复利机制的新型工程组织。**

它不是一个纯技术概念，而是组织、流程、工具、质量和知识资产的综合系统。

---

## 2.2 AI-native 与 AI-assisted 的区别

| 维度 | AI-assisted 团队 | AI-native 团队 |
| --- | --- | --- |
| 核心形态 | 人用 AI 工具提效 | 人设计 AI 工作系统 |
| 工作入口 | 聊天窗口 / IDE | TaskRun / Workbench |
| 上下文 | 临时复制粘贴 | Context Pack / Memory |
| Prompt | 临时手写 | Prompt / Skill Registry |
| 代码生成 | AI 辅助写代码 | AI 参与完整工程链路 |
| Review | 人工为主 | AI Critic + Human Gate |
| 测试 | 工程师补测试 | Test Agent + Regression Harness |
| 复盘 | 靠会议总结 | Postmortem + Eval Report |
| 经验 | 个人经验 | Skill / Pattern / Case |
| 评估 | 是否完成需求 | 是否通过质量与业务指标 |

一句话：

> **AI-assisted 是“人使用 AI”；AI-native 是“组织围绕 AI 重新设计”。**

---

# 3. 组织瓶颈：AI 提速后，问题会迁移到哪里？

## 3.1 代码生成不再是最大瓶颈

AI coding 工具可以显著提升代码生产效率，但如果团队没有同步升级 Review、测试、部署和评测机制，就会出现：

```text
代码更多
PR 更多
变更更快
bug 也更多
系统复杂度更高
团队反而更难管理

```

这就是典型的“局部效率提升，全局效率下降”。

---

## 3.2 六类核心瓶颈

## 1）任务定义瓶颈

AI 很擅长执行，但前提是任务定义清楚。

如果需求是：

```text
帮我优化一下标注台

```

AI 可能会发散。

如果任务被定义为：

```text
将 Step2 内部 artifact 转换为业务专家可读 review_payload，
让 semantic unit 成为专家标注主对象，
raw_output 仅作为 debug 信息保留。

```

AI 才能稳定执行。

所以 AI-native 团队的第一瓶颈是：

> **能否把模糊需求编译成结构化任务。**

---

## 2）上下文瓶颈

AI coding 最大的问题通常不是模型能力不足，而是上下文不足。

典型问题：

*   不知道业务背景
    
*   不知道为什么这么设计
    
*   不知道相关代码在哪里
    
*   不知道哪些不能改
    
*   不知道历史决策
    
*   不知道测试标准
    
*   不知道当前用户是谁
    

所以需要 Context Pack：

```text
业务背景
当前实现
问题诊断
相关代码
约束条件
验收标准
风险边界

```

AI-native 团队必须建设：

> **Context Compiler 能力。**

---

## 3）Review 瓶颈

AI 生成代码越快，Review 压力越大。

传统 Review 依赖 senior engineer 人肉审查，但当 PR 数量增长后：

*   Review 队列变长
    
*   问题更容易漏掉
    
*   合并速度看似提升
    
*   生产 bug 数量可能上升
    

因此需要引入：

```text
Generator Agent
  ↓
Reviewer Agent
  ↓
Test Agent
  ↓
Human Gate

```

也就是：

> **AI 写代码，AI 先审查，人类做关键判断。**

---

## 4）测试瓶颈

AI 生成的代码往往看起来完整，但容易存在：

*   边界情况遗漏
    
*   类型兼容问题
    
*   旧功能回归
    
*   隐性行为变化
    
*   测试只覆盖 happy path
    

所以 AI-native 团队必须从“补测试”升级为：

> **评测驱动开发。**

不仅要有单元测试，还要有：

*   回归测试
    
*   Golden cases
    
*   业务样例
    
*   Prompt 评测
    
*   Agent 评测
    
*   版本 leaderboard
    

---

## 5）实验复用瓶颈

AI 会让团队做大量实验：

*   多个 Prompt 版本
    
*   多个 Agent 流程
    
*   多个 UI 方案
    
*   多个数据处理策略
    
*   多个 schema 设计
    
*   多个模型组合
    

如果没有实验记录，就会出现：

```text
做过但找不到
试过但不知道效果
成功但无法复用
失败但没有沉淀

```

所以需要 TaskRun 和 Eval Harness。

---

## 6）知识资产瓶颈

AI 输出大量方案、代码、文档、Prompt、测试、总结，但如果没有资产化机制，它们会散落在：

*   聊天记录
    
*   本地文件
    
*   Git commit
    
*   飞书文档
    
*   issue
    
*   临时 prompt
    
*   会议纪要
    

AI-native 团队需要把成功经验转化为：

```text
Skill
Pattern
Case
Prompt Template
Eval Template
Decision Log

```

否则 AI 只会制造更多一次性产物。

---

# 4. AI 如何重构工程生产系统？

## 4.1 传统工程生产链路

传统链路是：

```text
需求 → 设计 → 编码 → Review → 测试 → 部署 → 反馈

```

AI-native 链路应该升级为：

```text
Task Seed
  ↓
TaskPack
  ↓
Context Pack
  ↓
Coding Prompt
  ↓
AI Coding
  ↓
AI Review
  ↓
Test Harness
  ↓
Human Gate
  ↓
Deployment
  ↓
Eval Report
  ↓
Skill / Pattern / Case

```

核心变化是：

> **工程生产从“人驱动流程”升级为“任务驱动 + AI 执行 + 评测闭环”。**

---

## 4.2 AI-native 工程生产系统全景

```text
业务目标 / 用户需求
        ↓
Task Compiler
将模糊需求转为结构化任务包
        ↓
Context Compiler
编译业务上下文、代码上下文、历史决策
        ↓
Agent Execution
Coding Agent / Data Agent / UI Agent / Test Agent
        ↓
Critic Loop
Reviewer Agent / Architecture Critic / Business Critic
        ↓
Eval Harness
自动测试、人工评分、回归闸门、Leaderboard
        ↓
Artifact Store
代码、文档、报告、测试、Prompt、结果归档
        ↓
Skill Registry
把成功模式沉淀为可复用能力
        ↓
Business Feedback
用户行为、业务指标、人工反馈、线上问题
        ↓
持续优化

```
---

## 4.3 工程链路中的 AI 角色

| 阶段 | AI 角色 | 人类角色 |
| --- | --- | --- |
| 需求 | PRD Agent | 定义目标、判断价值 |
| 任务拆解 | Task Compiler Agent | 确认边界 |
| 上下文 | Context Compiler | 提供关键材料 |
| 架构 | Architecture Agent | 审核方案合理性 |
| 编码 | Coding Agent | 确认实现方向 |
| Review | Reviewer Agent | 做关键合并决策 |
| 测试 | Test Agent | 定义验收标准 |
| 部署 | Release Agent | 控制上线风险 |
| 复盘 | Postmortem Agent | 判断改进优先级 |
| 沉淀 | Skill Mining Agent | 筛选可复用资产 |

---

# 5. AI-native 工程团队的组织结构

## 5.1 不再只按职能分工

传统团队通常是：

```text
产品经理
设计师
前端工程师
后端工程师
算法工程师
测试工程师
运维工程师

```

AI-native 团队仍然需要这些能力，但组织方式要变化。

新的组织重心应该围绕：

```text
场景闭环
任务系统
Agent 工作流
评测质量
资产沉淀

```
---

## 5.2 推荐团队结构

## 1）业务场景小队

负责定义真实业务问题。

职责：

*   识别高价值场景
    
*   定义用户任务
    
*   输出业务验收标准
    
*   收集客户反馈
    
*   判断是否产生业务价值
    

典型产物：

*   PRD
    
*   User Story
    
*   Success Criteria
    
*   Business Eval Cases
    
*   Customer Feedback
    

---

## 2）AI Product Architect

这是 AI-native 团队的关键角色。

职责：

*   把业务目标拆解为 Agent 可执行任务
    
*   设计对象模型
    
*   设计任务状态机
    
*   设计人机协作流程
    
*   定义评测指标
    
*   控制产品边界
    

典型产物：

*   TaskPack
    
*   Product Spec
    
*   Object Model
    
*   Workflow Spec
    
*   Eval Plan
    
*   Coding Prompt
    

这个角色介于产品经理、架构师和 Agent 设计师之间。

---

## 3）Agent Workflow Engineer

负责设计和实现 Agent 工作流。

职责：

*   Agent 编排
    
*   Tool 调用
    
*   Memory 设计
    
*   Context 注入
    
*   Skill 调用
    
*   状态管理
    
*   失败重试
    
*   Human-in-the-loop
    

典型产物：

*   AgentSpec
    
*   Workflow Graph
    
*   ToolSpec
    
*   SkillBinding
    
*   Execution Trace
    

---

## 4）Full-stack / Platform Engineer

负责基础工程系统。

职责：

*   前后端实现
    
*   API
    
*   数据库
    
*   权限
    
*   文件系统
    
*   多租户
    
*   任务系统
    
*   部署与监控
    

典型产物：

*   Web App
    
*   API Service
    
*   DB Schema
    
*   Migration
    
*   CI/CD
    
*   Observability
    

---

## 5）Evaluation / Harness Engineer

这是 AI-native 团队中非常重要但常被忽视的角色。

职责：

*   构建测试集
    
*   定义评分器
    
*   设计回归闸门
    
*   维护 leaderboard
    
*   管理 golden cases
    
*   评估 Prompt / Agent / Workflow 版本
    
*   输出质量报告
    

典型产物：

*   EvalSet
    
*   Scorer
    
*   Leaderboard
    
*   Regression Gate
    
*   Eval Report
    
*   Human Review Queue
    

没有这个角色，团队会变成“AI Demo 生产队”。

---

## 6）Context / Knowledge Engineer

负责把知识、文档、SOP、案例转成 AI 可用资产。

职责：

*   文档解析
    
*   SOP 结构化
    
*   本体建模
    
*   GraphRAG
    
*   Evidence schema
    
*   Knowledge Card
    
*   Skill 抽取
    
*   企业知识治理
    

典型产物：

*   Document IR
    
*   Knowledge Graph
    
*   Ontology
    
*   SOP Schema
    
*   Evidence Pack
    
*   Context Pack
    

---

## 7）AI Coding Operator

负责高效驱动 AI coding 工具。

职责：

*   将 TaskPack 转为 coding prompt
    
*   使用 Cursor / Codex / Claude Code / OpenCode 执行
    
*   控制 patch 范围
    
*   驱动测试
    
*   生成变更摘要
    
*   修复回归问题
    

这个角色不是传统意义上的“只写代码”，而是：

> **AI coding 流程操作员 + 工程判断者。**

---

## 8）Business Domain Reviewer

负责业务质量判断。

职责：

*   判断 AI 输出是否有业务价值
    
*   审核诊断结果
    
*   审核策略建议
    
*   审核内容策划
    
*   审核字段匹配
    
*   提供人工标注和修正
    

典型产物：

*   Human Feedback
    
*   Business Score
    
*   Revised Case
    
*   Expert Judgment
    
*   Domain Rule
    

---

# 6. AI-native 团队的最小配置

## 6.1 早期 3 人配置

适合个人产品、早期原型、小型创业团队。

| 角色 | 人数 | 重点 |
| --- | --- | --- |
| 产品/业务负责人 | 1 | 定义目标、验收价值 |
| 全栈 + AI Coding | 1 | 快速实现 |
| Agent / Harness 负责人 | 1 | 工作流、测试、评测 |

最小闭环：

```text
业务目标
  ↓
TaskPack
  ↓
AI Coding
  ↓
Review
  ↓
Eval
  ↓
沉淀

```
---

## 6.2 标准 6-8 人配置

适合你当前这类 AI SaaS / 经营增长 OS / Agent 平台团队。

| 角色 | 人数 |
| --- | --- |
| 业务负责人 / Product Owner | 1 |
| AI Product Architect | 1 |
| Full-stack Engineer | 1-2 |
| Agent Workflow Engineer | 1 |
| Evaluation / Harness Engineer | 1 |
| Context / Knowledge Engineer | 1 |
| Business Domain Reviewer | 0.5-1 |

这个配置可以支撑：

*   一个核心业务场景
    
*   一个 Agent 主链路
    
*   一个评测闭环
    
*   一个可复用 Skill 体系
    
*   一个稳定工程迭代节奏
    

---

## 6.3 成熟团队配置

当进入规模化阶段后，可以形成：

```text
平台能力组
Agent 工作流组
业务场景组
评测与质量组
知识资产组
客户交付组

```

重点不是人数增加，而是平台能力沉淀。

---

# 7. 四大内部平台能力

AI-native 工程团队必须逐步建设四个内部平台。

---

## 7.1 TaskRun / Artifact Store

## 定义

TaskRun 是每一次 AI 工程任务的结构化记录。

它记录：

```text
谁发起了什么任务
输入了什么上下文
调用了什么模型
生成了什么产物
做了哪些修改
跑了哪些测试
得到了什么评分
沉淀了什么资产

```

## 为什么需要？

没有 TaskRun，团队会出现：

*   AI 做过的任务找不到
    
*   失败原因不可追踪
    
*   成功经验无法复用
    
*   成本无法统计
    
*   质量无法比较
    
*   团队无法学习
    

## 核心 Schema

```yaml
task_run:
  id:
  title:
  task_type:
  status:
  owner:
  goal:
  success_criteria:
  input_refs:
  context_pack:
  prompts:
  model_calls:
  code_changes:
  artifacts:
  tests:
  eval_result:
  human_feedback:
  decisions:
  cost:
  latency:
  created_at:
  completed_at:

```

## 第一阶段最小实现

不需要系统，先用文件夹即可：

```text
tasks/
  2026-05-05_semantic-unit-review-payload/
    task.yaml
    context.md
    prd.md
    tech_spec.md
    eval.md
    coding_prompt.md
    review_result.md
    eval_result.yaml
    final_summary.md

```
---

## 7.2 Skill Registry

## 定义

Skill Registry 是团队沉淀可复用能力的地方。

Skill 可以是：

*   一个 Prompt
    
*   一个工作流
    
*   一个 SOP
    
*   一个工具调用流程
    
*   一个数据分析套路
    
*   一个 Review 模式
    
*   一个业务策略生成流程
    

## 为什么需要？

如果没有 Skill Registry，团队每次都会重新发明轮子。

典型问题：

```text
这个 Prompt 上次谁写过？
商品诊断的流程在哪里？
小红书机会卡的生成规则在哪里？
Data Agent SQL Review 怎么做？
标注台 Review Payload 模式能复用吗？

```

Skill Registry 的目标是：

> **把一次成功变成多次复用。**

## SkillSpec 示例

```yaml
skill_id: artifact_to_review_payload_v0_1
name: 内部 Artifact 转专家 Review Payload
type: product_engineering_pattern

purpose: >
  将工程 pipeline 产物转换为业务专家可读、可标注、可评测的 review payload。

inputs:
  - internal_artifact
  - task_type
  - source_evidence
  - machine_output
  - context_object

workflow:
  - identify_primary_review_object
  - extract_source_evidence
  - normalize_machine_view
  - generate_review_questions_by_task_type
  - preserve_raw_output_as_debug
  - validate_payload_schema

outputs:
  - review_payload
  - debug_payload
  - review_questions
  - expert_actions

quality_criteria:
  - expert_readability
  - schema_consistency
  - evidence_grounding
  - backward_compatibility
  - task_type_specificity

applicable_scenarios:
  - document_annotation
  - semantic_unit_review
  - sop_extraction_review
  - strategy_output_review
  - data_agent_sql_review

```
---

## 7.3 Eval Harness

## 定义

Eval Harness 是用于评估 AI 系统质量的基础设施。

它回答：

```text
这个版本是否比上个版本更好？
这个 Prompt 是否退化？
这个 Agent 是否稳定？
这个结果是否符合业务标准？
这个改动是否能进入生产？

```

## 为什么需要？

AI-native 系统最大的问题是：

> **输出看起来合理，但不一定稳定、正确、可复用。**

所以必须建立评测体系。

## 核心组成

```text
EvalSet
  ↓
Runner
  ↓
Scorer
  ↓
Leaderboard
  ↓
Regression Gate
  ↓
Human Review

```

## 评测维度

| 维度 | 示例 |
| --- | --- |
| 功能正确性 | 是否满足需求 |
| 业务正确性 | 是否符合业务逻辑 |
| 证据充分性 | 是否有原文支撑 |
| 稳定性 | 多次运行是否一致 |
| 成本 | token / latency 是否合理 |
| 回归风险 | 是否破坏旧能力 |
| 可复用性 | 是否能沉淀为 Skill |

---

## 7.4 Business / Commerce SimGym

## 定义

SimGym 是业务策略仿真与预评估环境。

它用于在真实上线前，先评估：

*   新主图是否可能提升点击
    
*   新内容选题是否有爆款潜力
    
*   新价格策略是否合理
    
*   发券是否有增量
    
*   新品是否值得立项
    
*   商品诊断动作是否可能有效
    

## 对经营增长 OS 的意义

对于电商经营增长类系统，最终价值不是“生成方案”，而是：

> **方案是否真的能改善业务指标。**

所以需要将 AI 输出放进业务仿真和评估环境。

## 三阶段实现

| 阶段 | 能力 |
| --- | --- |
| V1 规则评估 | 基于 SOP / 规则 / 专家经验评分 |
| V2 历史数据评估 | 基于历史案例、竞品数据、转化数据做反事实分析 |
| V3 Agent 仿真 | 用买家 Agent、商家 Agent、平台规则 Agent 模拟策略效果 |

早期可以先做 V1，不要一开始追求复杂仿真。

---

# 8. 从个人到团队的演进路径

AI-native 团队不是一开始搭出来的，而是从个人工作方式演进出来的。

---

## 8.1 阶段 1：个人使用 AI 工具

特征：

*   用 AI 写文档
    
*   用 AI 写代码
    
*   用 AI 查问题
    
*   用 AI 生成方案
    
*   结果散落在聊天记录里
    

问题：

*   不可追踪
    
*   不可复用
    
*   不可评测
    
*   不可团队协作
    

目标：

> 先提升个人效率。

---

## 8.2 阶段 2：个人 TaskRun 化

特征：

每个重要任务都有：

```text
task.yaml
context.md
prd.md
tech_spec.md
eval.md
coding_prompt.md
review_result.md
final_summary.md

```

目标：

> 把个人 AI 使用变成可追踪任务流程。

核心动作：

*   任务先定义
    
*   上下文先编译
    
*   coding prompt 后生成
    
*   每次结果有 review
    
*   每次任务有 eval
    
*   每次成功有沉淀
    

---

## 8.3 阶段 3：双人协作

典型组合：

```text
产品/业务负责人 + 工程师

```

协作方式：

*   产品写 task seed
    
*   AI 生成 TaskPack
    
*   工程补 code context
    
*   AI coding 执行
    
*   双方用 eval.md 验收
    
*   成功经验沉淀为 Pattern
    

目标：

> 让任务包成为产品和工程之间的新协作界面。

---

## 8.4 阶段 4：闭环小队

典型配置：

```text
Product Owner
AI Product Architect
Full-stack Engineer
Agent Engineer
Harness Engineer
Domain Reviewer

```

特征：

*   有固定 TaskRun 流程
    
*   有团队 Prompt Registry
    
*   有评测集
    
*   有 Review Agent
    
*   有 Skill Registry 雏形
    
*   每周复盘沉淀
    

目标：

> 形成稳定 AI-native 交付能力。

---

## 8.5 阶段 5：组织级 AI-native 工程系统

特征：

*   TaskRun 平台化
    
*   Skill Registry 平台化
    
*   Eval Harness 标准化
    
*   Agent Runtime 稳定
    
*   业务反馈进入闭环
    
*   成功模式可跨项目复用
    

目标：

> 形成组织复利。

---

# 9. 标准工作流：从需求到沉淀

## 9.1 标准 AI-native 工程流程

```text
1. Task Seed
   模糊需求输入

2. TaskPack
   结构化任务包

3. Pre-coding Review
   审查任务是否 ready

4. Code Scan
   扫描真实代码上下文

5. Coding Prompt
   生成精确执行提示词

6. AI Coding
   小步 Patch 执行

7. AI Review
   对代码、架构、业务目标审查

8. Test / Eval
   自动测试 + 人工验收

9. Merge / Release
   合并与灰度

10. Final Summary
   复盘总结

11. Pattern / Skill
   沉淀可复用资产

```
---

## 9.2 推荐文件结构

```text
tasks/
  2026-05-05_semantic-unit-review-payload/
    task.yaml
    context.md
    prd.md
    tech_spec.md
    eval.md
    code_scan.md
    coding_prompt.md
    patch_1_summary.md
    patch_1_review.md
    patch_2_summary.md
    patch_2_review.md
    eval_result.yaml
    final_summary.md

```
---

## 9.3 小任务可以简化

不是所有任务都要写完整文档。

建议分三档：

| 任务等级 | 场景 | 文档 |
| --- | --- | --- |
| S | 小 bug / 小 UI 改动 | task.yaml + coding\_brief.md |
| M | 功能改造 / schema / UI + 后端 | task.yaml + context.md + prd.md + tech\_spec.md + eval.md |
| L | 平台级 / 架构级改造 | 完整 TaskRun 包 |

---

# 10. 质量体系：五层质量闸门

AI-native 工程团队必须设置质量闸门。

---

## Gate 1：任务定义 Gate

检查：

*   任务目标是否清楚
    
*   成功标准是否明确
    
*   范围是否可控
    
*   非目标是否写清楚
    
*   是否能进入 coding
    

产物：

```text
task.yaml

```
---

## Gate 2：上下文 Gate

检查：

*   代码上下文是否补齐
    
*   业务背景是否清楚
    
*   相关文件是否定位
    
*   历史决策是否说明
    
*   约束是否明确
    

产物：

```text
context.md
code_scan.md

```
---

## Gate 3：实现 Gate

检查：

*   是否按范围实现
    
*   是否小步 Patch
    
*   是否保持兼容
    
*   是否有测试
    
*   是否无明显过度设计
    

产物：

```text
code diff
patch summary

```
---

## Gate 4：评测 Gate

检查：

*   是否通过测试
    
*   是否满足 eval.md
    
*   是否通过人工验收
    
*   是否存在回归风险
    
*   是否达到合并标准
    

产物：

```text
eval_result.yaml
review_result.md

```
---

## Gate 5：沉淀 Gate

检查：

*   是否总结了经验
    
*   是否形成 Pattern
    
*   是否可抽成 Skill
    
*   是否能复用到其他任务
    
*   是否更新知识库
    

产物：

```text
final_summary.md
pattern.md
skill.yaml

```
---

# 11. 90 天落地路线图

## Phase 1：个人 AI-native 工作流标准化

周期：第 1-2 周

目标：

> 让个人不再直接和 AI 聊天，而是通过 TaskRun 工作。

关键动作：

1.  建立任务目录
    
2.  建立 S/M/L 三类模板
    
3.  建立 TaskPack 生成 Prompt
    
4.  跑通 3 个真实任务
    
5.  每个任务都有 eval\_result 和 final\_summary
    

产物：

```text
templates/
prompts/
tasks/
patterns/
skills/

```

成功标准：

*   至少 3 个任务按 TaskRun 完成
    
*   至少 1 个 Pattern 沉淀
    
*   至少 1 个 SkillSpec 沉淀
    

---

## Phase 2：双人协作与 Pre-coding Review

周期：第 3-4 周

目标：

> 让产品/业务和工程通过 TaskPack 协作。

关键动作：

1.  产品写 task\_seed
    
2.  AI 生成 TaskPack
    
3.  工程做 Code Scan
    
4.  双方做 Pre-coding Review
    
5.  AI coding 分 Patch 执行
    
6.  每个 Patch 做 Review
    

成功标准：

*   任务进入 coding 前必须 ready
    
*   代码变更必须对应 task.yaml
    
*   每个任务必须有 review\_result
    

---

## Phase 3：团队级 Eval Harness 雏形

周期：第 5-8 周

目标：

> 建立最小可用评测体系。

关键动作：

1.  为核心场景建立 eval templates
    
2.  建立人工评分表
    
3.  建立 golden cases
    
4.  每次改动跑基础回归
    
5.  建立简单 leaderboard
    

适合先做的 Eval：

*   文档 semantic unit 标注质量
    
*   商品诊断输出质量
    
*   小红书机会卡质量
    
*   Data Agent 查询解释质量
    
*   AI coding 任务完成质量
    

成功标准：

*   至少 3 类任务有 eval 模板
    
*   至少 20 个 golden cases
    
*   每次核心改动有评分记录
    

---

## Phase 4：Skill Registry 雏形

周期：第 9-12 周

目标：

> 把高频成功流程沉淀成 Skill。

关键动作：

1.  定义 SkillSpec v0.1
    
2.  沉淀 10 个高频 Skill
    
3.  Skill 与 TaskRun 关联
    
4.  Skill 记录适用场景和质量标准
    
5.  每周 Review Skill 是否可复用
    

首批 Skill 建议：

*   TaskPack 生成 Skill
    
*   Coding Prompt 生成 Skill
    
*   Code Review Skill
    
*   Artifact to Review Payload Skill
    
*   PRD 生成 Skill
    
*   Tech Spec 生成 Skill
    
*   Eval Plan 生成 Skill
    
*   Postmortem 生成 Skill
    
*   小红书机会卡生成 Skill
    
*   商品诊断输出 Review Skill
    

成功标准：

*   至少 10 个 Skill
    
*   每个 Skill 至少被复用 2 次
    
*   Skill 有版本和质量说明
    

---

# 12. AI-native 工程团队指标体系

## 12.1 不应该只看这些指标

避免只看：

```text
token 消耗
生成代码行数
Prompt 数量
AI 调用次数
任务数量
文档页数

```

这些指标容易误导。

---

## 12.2 应该重点看这些指标

## 工程效率指标

| 指标 | 含义 |
| --- | --- |
| Task cycle time | 从 task seed 到完成的周期 |
| PR lead time | 从代码生成到合并时间 |
| Review latency | Review 等待时间 |
| Rework rate | 返工比例 |
| AI patch acceptance rate | AI 生成 patch 被接受比例 |

---

## 质量指标

| 指标 | 含义 |
| --- | --- |
| Test pass rate | 测试通过率 |
| Regression rate | 回归问题比例 |
| Bug escape rate | 进入生产的 bug 比例 |
| Rollback rate | 回滚比例 |
| Review issue density | Review 发现问题密度 |

---

## AI 系统指标

| 指标 | 含义 |
| --- | --- |
| Task completion score | 任务完成度 |
| Context sufficiency score | 上下文充分度 |
| Prompt reuse rate | Prompt 复用率 |
| Skill reuse rate | Skill 复用率 |
| Eval pass rate | 评测通过率 |
| Model cost per accepted task | 每个有效任务的模型成本 |

---

## 业务指标

| 指标 | 含义 |
| --- | --- |
| Feature adoption | 功能使用率 |
| Expert approval rate | 业务专家通过率 |
| Customer value score | 客户价值评分 |
| Manual time saved | 节省人工时间 |
| Business outcome lift | 业务指标提升 |

---

## 组织复利指标

| 指标 | 含义 |
| --- | --- |
| Pattern count | 沉淀模式数量 |
| Skill count | 技能数量 |
| Reused cases | 复用案例数量 |
| Onboarding time | 新人上手时间 |
| Decision reuse rate | 决策复用率 |

---

# 13. 适合你们当前阶段的落地建议

结合你当前正在建设的系统，包括：

*   经营增长 OS
    
*   Growth Lab
    
*   商品诊断 Agent
    
*   Data Agent
    
*   文档解析与业务专家工作台
    
*   Skill Registry
    
*   Eval Harness
    
*   本体决策大脑
    

最优切入路径不是先搭完整平台，而是：

## 第一优先级：个人 TaskRun 标准化

你自己先稳定使用：

```text
Task → Context → PRD → Tech Spec → Eval → Coding → Review → Summary

```

目标：

> 你个人先成为 AI-native 工作流设计者。

---

## 第二优先级：TaskPack 生成器

不要手写所有文档。

用：

```text
task_seed.md
  ↓
TaskPack Generator Prompt
  ↓
task.yaml / context.md / prd.md / tech_spec.md / eval.md

```

这能把文档成本从 1-2 小时降到 10-20 分钟。

---

## 第三优先级：Review Payload 这类小功能跑完整闭环

你现在的 `semantic unit review_payload` 改造非常适合作为第一例。

它可以沉淀出一个可复用 Pattern：

> **内部 Artifact → 专家可读 Review Payload**

未来可复用到：

*   SOP 抽取审核
    
*   商品诊断审核
    
*   内容策划审核
    
*   Data Agent SQL 审核
    
*   视觉元素拆解审核
    

---

## 第四优先级：建立 10 个个人 Skill

不要一开始建完整 Skill 平台。

先用 YAML 文件沉淀：

```text
skills/
  taskpack_generator.yaml
  coding_prompt_generator.yaml
  code_review.yaml
  artifact_to_review_payload.yaml
  eval_plan_generator.yaml

```

当你个人使用稳定后，再产品化。

---

# 14. 常见误区

## 误区 1：以为 AI-native = 全员使用 AI 工具

错误。

真正的 AI-native 是：

> **组织流程、质量体系和资产系统一起升级。**

---

## 误区 2：一开始就搭复杂 Agent 平台

不建议。

正确路径是：

```text
模板化
  ↓
半自动化
  ↓
Skill 化
  ↓
Agent 化
  ↓
平台化

```
---

## 误区 3：只重视生成，不重视 Review

AI 写得越快，Review 越重要。

强模型应该优先用在：

*   架构审查
    
*   代码审查
    
*   业务语义审查
    
*   回归风险判断
    
*   关键客户交付
    

---

## 误区 4：没有 Eval 就上线 Agent

没有评测的 Agent 不能进入核心链路。

尤其是：

*   商品诊断 Agent
    
*   Data Agent
    
*   内容策划 Agent
    
*   业务专家标注 Agent
    
*   自动发布 Agent
    

都必须有 Eval Set。

---

## 误区 5：所有东西都想自动化

早期应该坚持：

> **人定义目标，AI 生成方案，人设置质量闸门，系统沉淀结果。**

不是所有环节都要自动化。

---

# 15. AI-native 工程团队的最终形态

成熟的 AI-native 工程团队应该像一个持续进化系统。

```text
客户需求 / 业务问题
        ↓
Task Compiler
        ↓
Context Compiler
        ↓
Agent Execution
        ↓
Critic Loop
        ↓
Eval Harness
        ↓
Human Gate
        ↓
Production
        ↓
Business Feedback
        ↓
Skill / Pattern / Case
        ↓
下一轮任务复用

```

最终形成组织飞轮：

```text
任务越多
  ↓
上下文越丰富
  ↓
Prompt 越稳定
  ↓
Skill 越多
  ↓
评测越准
  ↓
AI 执行越可靠
  ↓
团队交付越快
  ↓
业务反馈越多
  ↓
组织能力越强

```
---

# 16. 结论

AI-native 工程团队不是一个工具采购问题，也不是一个 Agent 框架选型问题，而是一次工程组织范式升级。

它要求团队从过去的：

```text
人写代码
人审代码
人测功能
人总结经验

```

升级为：

```text
人定义目标
AI 执行任务
AI 辅助审查
Harness 评测质量
人做关键判断
系统沉淀经验
组织持续进化

```

对你们当前阶段来说，最务实的路径是：

## 第一步

个人先建立 TaskRun 工作方式。

```text
task.yaml
context.md
prd.md
tech_spec.md
eval.md
coding_prompt.md
review_result.md
final_summary.md

```

## 第二步

用 TaskPack Generator 降低文档成本。

```text
task_seed.md → 标准 TaskPack

```

## 第三步

围绕真实小功能跑完整闭环。

例如：

```text
semantic unit review_payload 改造

```

## 第四步

沉淀 Pattern / Skill / Eval Template。

```text
一次功能修改 → 一个可复用工程模式

```

## 第五步

再逐步平台化为：

```text
TaskRun
Skill Registry
Eval Harness
SimGym

```

最终目标不是让团队“更快写代码”，而是形成一种新的组织能力：

> **任务可追踪，系统可评测，经验可复用，业务可验证，团队可持续进化。**

这就是 AI-native 工程团队的本质。