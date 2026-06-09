# Skill Manifest Schema (L0 Neutral Protocol)

`skill_manifest.json` 是每个 skill 的中性事实源。Hermes Agent 与 OpenClaw 等不同 runtime 通过 adapters 从 manifest 派生各自需要的描述文件（Hermes frontmatter、`openclaw.yaml`、调度图节点等），manifest 本身不绑定任何 runtime。

> Single source of truth: `content_os/skills/<group>/<skillName>/skill_manifest.json`
> Adapters: `content_os/skills/adapters/{hermes_loader.py, openclaw_loader.py}`

## Why a Manifest Layer

```text
当前    SKILL.md frontmatter 同时承担描述、激活、提示词与权限边界
        换 runtime 要么 fork SKILL.md，要么用 metadata.openclaw 双栈维护
风险    描述漂移；新 runtime 接入要逐 skill 改文档
方案    把"事实"集中到 manifest；SKILL.md 留作人类阅读的提示词；adapters 单向派生
```

## Top-Level Schema

```json
{
  "schemaVersion": "0.1.0",
  "skillId": "client-opportunity-policy",
  "skillGroup": "strategy",
  "stage": "L3.strategy_overlay",
  "industryAgnostic": true,
  "tenantAware": true,
  "summary": "把租户原始策略文档转成 ClientOpportunityPolicy overlay。",
  "longDescription": "可选。人类可读，用于派生 SKILL.md description 字段。",
  "owner": "content-os",
  "version": "0.2.0",
  "inputs": [...],
  "outputs": [...],
  "scripts": [...],
  "consumes": [...],
  "produces": [...],
  "preconditions": [...],
  "postconditions": [...],
  "fallbackPolicy": [...],
  "guardrails": [...],
  "tags": ["content-os", "client-policy", "tenant-onboarding"],
  "relatedSkills": ["parameter-pack-management"],
  "platforms": ["macos", "linux"],
  "license": "Proprietary",
  "runtimeHints": {
    "hermes": { ... },
    "openclaw": { ... }
  }
}
```

## Field Definitions

### Identity

```text
schemaVersion           manifest 协议版本，独立于 skill 自身 version
skillId                 全局唯一，命名与目录名一致；snake-case 或 kebab-case 二选一统一
skillGroup              core / reasoning / strategy / execution / memory / sandbox / onboarding / orchestrator / adapters
stage                   逻辑阶段标签，配合 industry-opportunity-brain 路由
                        枚举：L0.protocol / L1.collection / L1.evidence / L2.reasoning / L2.aggregation /
                              L3.strategy_overlay / L4.score_gate / L5.execution_blueprint / L5.execution
industryAgnostic        true 表示主逻辑不读行业字面量；false 表示该 skill 必须配合资产
tenantAware             是否消费 tenant override；false 表示只读行业/品类资产
summary                 ≤80 字。runtime 摘要、调度提示
longDescription         可选长描述
owner / version         治理元数据
```

### Inputs / Outputs（运行时 IO 契约）

```text
inputs[]
  alias               脚本内引用名
  argName             命令行参数 --xxx 或环境变量名
  required            true / false
  type                path / json / string / number
  pathScope           run-scoped / tenant-scoped / repo-scoped / external
  description         一句话说明
  fallback            可选，描述缺省路径或缺失行为

outputs[]
  alias               下游消费用的引用名
  relativePath        相对 artifactRoot 的产物路径，如 "strategy/client_opportunity_policy.json"
  format              json / md / html / yaml / txt
  schemaRef           可选，指向 shared/ 下的 schema 文档
```

`pathScope` 用于 adapters 区分挂载范围；OpenClaw loader 据此生成只读/读写挂载点。

### Scripts（执行入口）

```text
scripts[]
  name                build / validate / render / probe 任意自定义
  entry               相对 skill 根目录的脚本路径
  args                数组，按顺序写明该脚本的命令行模板（占位符引用 inputs[].alias）
  blocking            true 表示必须成功才能进入下一阶段
  timeoutSec          建议超时
```

举例（client-opportunity-policy）：

```json
"scripts": [
  {
    "name": "build",
    "entry": "scripts/build_client_opportunity_policy.py",
    "args": ["--tenant-manifest", "{tenantManifestPath}", "--artifact-root", "{artifactRoot}"],
    "blocking": true,
    "timeoutSec": 30
  },
  {
    "name": "validate",
    "entry": "scripts/validate_client_opportunity_policy.py",
    "args": ["--artifact-root", "{artifactRoot}"],
    "blocking": true,
    "timeoutSec": 10
  }
]
```

### Consumes / Produces（数据流契约）

不同于 inputs/outputs，这里描述跨 skill 的逻辑产物，供编排器构图使用。

```text
consumes[]
  contract            shared/ 下的 schema 名，如 "EvidencePack" / "ClientOpportunityPolicy"
  optional            true 表示可缺省
  source              可选，建议来自哪个 skill

produces[]
  contract            产出的 schema 名
  multiplicity        single / list
  describes           简述
```

编排器据此自动验证 DAG：上游 produces 必须覆盖下游 consumes 的非 optional 项。

### Preconditions / Postconditions

人类可读的运行前后断言。adapters 不强制执行，但 validator 会引用。

```text
preconditions[]      "工作区已存在 tenant_manifest.json", "rule_dictionary 可解析" ...
postconditions[]     "strategy/client_opportunity_policy.json 写入成功", "qualityEval.overallPass=true" ...
```

### Fallback Policy / Guardrails

```text
fallbackPolicy[]     描述缺资产时的退让行为，例如 "缺 tenant_manifest 时跳过 client overlay"
guardrails[]         描述 skill 不能做的事，呼应 SKILL.md 的 guardrail 段落
```

### runtimeHints（adapters 输入）

不放业务事实，只放 runtime 偏好。adapters 据此派生 frontmatter：

```text
runtimeHints.hermes.tags                   派生 metadata.hermes.tags
runtimeHints.hermes.relatedSkills          覆盖 relatedSkills 默认派生
runtimeHints.hermes.activationHints[]      派生 activation_matrix 行
runtimeHints.openclaw.toolName             派生 openclaw.yaml tool name
runtimeHints.openclaw.permissions          fs / net 权限白名单
runtimeHints.openclaw.workingDirScope      run / tenant / repo
```

## Adapter Behavior

```text
hermes_loader.py
  读 skill_manifest.json
  + SKILL.md 现有 markdown 主体作为 description 长文
  → 输出/校验 SKILL.md frontmatter（name / description / version / metadata.hermes.tags ...）
  → 生成 activation_matrix 增量条目

openclaw_loader.py
  读 skill_manifest.json
  → 输出 openclaw.yaml（tool name / args / mounts / permissions / timeout）
  → 不修改 SKILL.md
```

两个 adapter 都禁止反向写回 manifest，避免双向漂移。

## Stage 枚举与路由

```text
L0.protocol               onboarding / adapters / shared schema
L1.collection             data-collection, shelf-market-intelligence
L1.evidence               evidence-pack, content-category-aggregation
L2.reasoning              demand-analysis, trend-insight, visual-demand-probe, shelf-fit-analysis
L2.aggregation            insight-report, opportunity-card, metric-matrix
L3.strategy_overlay       parameter-pack-management, client-opportunity-policy,
                          enterprise-strategy-calibration, enterprise-data-fusion, strategy-auto-research
L4.score_gate             opportunity-score-gate
L5.execution_blueprint    opportunity-execution-blueprint
L5.handoff                opportunity-action-plan
L5.execution              execution/* 七剑客
L6.memory                 industry-memory, experiment-feedback, training-dataset-builder
L6.sandbox                opportunity-sandbox-generation, project-review-sandbox, sandbox-event-stream
L7.orchestrator           industry-opportunity-brain
```

`industry-opportunity-brain` 按 stage 排序激活；同 stage 内由 consumes/produces 自动拓扑。

## 占位符约定

manifest 中允许的占位符（adapters 在生成命令时替换）：

```text
{artifactRoot}              本次分析产物根
{tenantId} / {tenantRoot}   当前租户标识与目录
{categoryId} / {categoryRoot}
{repoRoot}                  内容操作系统仓库根
{ruleDictPath}              skills/onboarding/templates/policy_rule_dictionary.template.json
```

未识别的占位符必须报错，禁止静默回填空串。

## 校验工具

- `validate_skill_manifests.py`（与 adapters 同目录，后续添加）
  - schemaVersion 必填且语义化
  - skillId 与目录名一致
  - inputs/outputs 引用的 alias 在 scripts.args 中可解析
  - consumes/produces 的 contract 必须出现在 `shared/schemas.md` 列表
  - stage 必须在枚举表内
  - tenantAware=false 时禁止出现 `pathScope=tenant-scoped` 的 inputs

## 与 SKILL.md 的关系

```text
SKILL.md             人读：场景、流程图、提示词、guardrail 解释
skill_manifest.json  机读：调度、IO、契约、runtime hints
adapters             单向派生 SKILL.md frontmatter 与 openclaw.yaml
事实只在 manifest    SKILL.md frontmatter 任何与 manifest 重复的字段都从 manifest 派生
```

迁移期间允许 SKILL.md 与 manifest 同时存在；adapter 在缺 manifest 时回退到现有 frontmatter，便于渐进 backfill。