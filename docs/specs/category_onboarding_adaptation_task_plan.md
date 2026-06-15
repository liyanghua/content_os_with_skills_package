# 新品类改造任务包计划

> Status: proposed execution roadmap  
> Audience: skill maintainer, data-collection owner, shelf owner, eval owner, brief renderer owner  
> Companion spec: `docs/specs/implementation_roadmap_p0_p1_p2.md`

## 0. 文档定位

本文档沉淀“入户地垫等新品类如何从 DataAPI 配置生成到 P0/P1/P2 全链路验收”的任务包机制。

它是 `implementation_roadmap_p0_p1_p2.md` 的新品类适配补充，不替代原 P0/P1/P2 roadmap。原 roadmap 解决机会链路分层与产物质量；本文解决同一条链路如何迁移到其它品类，并确保配置、证据、机会卡、动作卡和业务简报都不泄露旧品类语义。

首个验收品类：

```text
categoryName: 入户地垫
categoryId: 201829521
industryName: 家居饰品
industryId: home_decor
```

核心约束：

- DataAPI 社媒人群只能作为 `persona/context`，用于支持人群、场景和表达偏好，不直接证明需求成立。
- 旧品类词泄露是新品类验收硬指标，典型禁用词包括 `刘海`、`假发`、`高颅顶`、`遮白发` 等。
- 每个 `TP-CAT-*` 执行完必须生成执行过程文档包，并停下等待人工审核。
- 真实 DataAPI 调用可能遇到鉴权、日期范围、空数据问题；这些必须进入 gap report，不能用文档样例伪造成真实可用数据。
- 当前品类需要单独设定 `tenantId`、`userId` 和 `baseUrl`；它们属于企业/租户级运行配置，从现有 `.env` 注入，不写死进通用品类定义。

## 1. 类目适配整体规范和流程

新增一个品类时，先完成类目适配输入收集和边界确认，再进入 `TP-CAT-*` 任务包。类目适配的目标不是把旧品类词替换成新品类词，而是让新品类的事实、赛道、货架和动作证明标准都从可追溯输入中生成。

### 1.1 新增品类必须提供的最小输入

最小输入按“可启动”口径定义。缺失项不一定阻塞全流程，但必须进入 gap report，并影响后续机会卡和动作卡 readiness。

```text
Category Identity
- categoryName
- categoryId
- industryId optional
- parentCategory optional

Enterprise Context
- tenantId from `ZICHEN_TENANT_ID`
- userId from `ZICHEN_USER_ID`
- baseUrl from `ZICHEN_BASE_URL`
- ownBrandNames
- ownShopIds
- ownGoodsCandidates

Business Goal
- 本轮目标：新品、改品、货架优化、内容种草、链接裂变、综合机会
- 是否只看自有承接，还是同时看竞品/行业机会

Data Scope
- 时间窗口
- 渠道范围：DataAPI / XHS / DY / shelf / comments / Q&A
- 是否采集 XHS / DY
- XHS 内容采集是否同步采集作者画像：`get_user_info` 与 `get_user_posted_notes`
- 是否启用 DataAPI 社媒人群
- 租户定向观察的触发关键词 optional

Own And Competitor Boundary
- 哪些商品算自有商品
- 哪些店铺、品牌、商品需要排除
- 哪些竞品必须纳入参照

Manual Business Knowledge
- 禁用词
- 已知季节性
- 高风险场景
- 不能碰的功效、材质、安全或合规承诺
```

### 1.2 当前验收品类的租户与行业约定

入户地垫的行业归属按家居饰品处理：

```text
industryName = 家居饰品
industryId = home_decor
```

`tenantId`、`userId` 和 `baseUrl` 是 DataAPI / shelf execution 的企业/租户级运行配置，不属于可复用的品类语义。当前 `.env` 已配置：

```bash
ZICHEN_TENANT_ID=<tenant_id>
ZICHEN_USER_ID=<user_id>
ZICHEN_BASE_URL=<base_url>
```

后续 bootstrap 或 shelf runner 可以把 `.env` 中的值解析到单次运行的 `shelf/shelf_collection_plan.json`：

```json
{
  "tenantProfile": {
    "tenantId": "${ZICHEN_TENANT_ID}",
    "userId": "${ZICHEN_USER_ID}"
  },
  "sourceConfig": {
    "baseUrl": "${ZICHEN_BASE_URL}",
    "configSource": ".env"
  },
  "categoryProfile": {
    "categoryId": "201829521",
    "categoryName": "入户地垫",
    "industryId": "home_decor",
    "industryName": "家居饰品"
  }
}
```

约束：

- `.env` 只提供企业/租户级运行配置，不替代 `CategoryProfile`。
- `category_profile.json` 可以记录 `industryId / industryName`，但不应写死 tenant/user。
- `shelf_collection_plan.json` 可以在单次运行中 materialize `tenantProfile` 和 `sourceConfig.baseUrl`，并写明来源是 env/runtime config。
- 执行文档包和 manifest 可以记录 `tenantIdPresent / userIdPresent / baseUrlPresent`，默认不在业务简报中展示原始 ID 或接口地址。

### 1.3 触发关键词配置与数据驱动召回

触发关键词用于驱动内容素材获取、关键词维度指标拉取和后续机会发现。它和 lane taxonomy 类似：可以由租户预先配置，也可以从真实关键词接口中按排序维度召回。两种来源最终都必须输出排序结果和 source trace。

触发关键词有三类来源：

```text
tenant_configured_keywords
- 租户明确要求定向观察的关键词。
- 例如品牌重点词、已知竞品词、老板关心词、内容素材采集词。
- 即使接口排序较低，也必须拉取对应 DataAPI 指标，并在排序结果中保留。

dataapi_ranked_keywords
- 从 DataAPI 关键词接口按排序维度召回。
- 可按搜索人气、搜索趋势、供需比、支付买家数、点击率、支付转化率、蓝海标记、天猫点击占比等维度排序。
- 用于给出租户未显式配置的补充关键词建议。

manual_review_keywords
- 人工审核后补充或剔除的关键词。
- 用于修正接口噪声、同义词、品牌词、无关词和高风险词。
```

推荐输出产物：

```text
strategy/trigger_keyword_plan.json
strategy/trigger_keyword_ranking_report.md
```

`trigger_keyword_plan.json` 至少记录：

- `configuredKeywords[]`：租户定向观察关键词及原因。
- `dataApiKeywordSources[]`：调用的关键词接口、时间窗、排序维度。
- `rankingDimensions[]`：搜索人气、趋势、供需比、支付买家数、点击率、支付转化率等。
- `rankedKeywords[]`：最终排序列表，包含 keyword、source、rank、metrics、selectionReason、contentCollectionPriority。
- `mustCollectKeywords[]`：租户配置关键词，无论排序如何都要取指标和相关素材。
- `suggestedExpansionKeywords[]`：接口推荐的补充关键词。
- `excludedKeywords[]`：人工剔除词及原因。

排序建议：

| 目标 | 推荐排序维度 | 用途 |
| --- | --- | --- |
| 内容素材获取 | 搜索人气、搜索趋势、内容相关度、互动代理 | 决定 XHS/DY 搜索词与素材采集优先级 |
| 货架机会发现 | 供需比、支付买家数、支付转化率、天猫点击占比 | 判断关键词是否有货架承接或竞争空间 |
| 蓝海补充 | 蓝海标记、供需比、搜索趋势 | 补充租户未指定的潜力词 |
| 动作验证 | 点击率、支付转化率、加购/成交代理 | 设计标题、链接裂变、详情页验证维度 |

约束：

- 租户配置关键词必须获取对应 DataAPI 指标；接口无数据时写入 gap，不得删除该关键词。
- DataAPI 推荐关键词必须返回排序结果，作为补充建议而不是直接替代租户配置。
- 关键词、搜索、互动和货架指标仍是 proxy signal；不能单独证明需求成立。
- 触发关键词可驱动内容素材采集，但采集后的评论、评价、问大家或用户原话才可能形成 direct demand evidence。
- 排序结果必须保留 `source=tenant_configured | dataapi_ranked | manual_review`，避免把人工关注词误当成自然高热词。

### 1.4 DataAPI 可自动补齐的内容

DataAPI 可以辅助生成新品类初始化配置，但自动补齐结果必须写 source trace。接口不可用、返回为空、鉴权失败或日期范围不支持时，必须写入 gap report，不得使用接口文档样例数据替代真实采集。

| 配置/事实 | DataAPI 支持方向 | 进入产物 |
| --- | --- | --- |
| 类目可用性 | 类目列表、客户可用类目、类目层级 | `dataapi_category_capability_matrix.json`、`category_profile.json` |
| 关键词 | 类目搜索词、蓝海词、关键词趋势、词根需求 | `trigger_keyword_plan.json`、`category_profile.keywordSeeds`、`insight_findings.keywordDemandSignals` |
| 社媒人群 | 人群分组、年龄/性别/地域、场景、需求、痛点、TF-IDF | persona/context evidence、lane taxonomy 草案 |
| 热销/增速商品 | 月/周热销、月/周增速、商品卖点、价格、销量、排名 | `shelf_collection_plan.json`、shelf evidence |
| 价格带 | 价格带结构、价格带商品、价格带竞争 | shelf evidence、competitor benchmark |
| 竞品 | 行业商品、竞争格局、自有/竞品对比 | competitor evidence、action benchmark |
| 自有商品 | 用户类目商品、店铺、商品图、商品 ID | own coverage evidence、target objects |
| 主图/评价/问大家 | 主图信息、好评、评论、问大家 | visual proof、reverse evidence、action proof |

DataAPI 社媒人群只支持 `persona/context`，用于解释人群、场景和表达偏好；不能直接证明需求成立，不能进入 `demandStrength`。

### 1.5 XHS 内容与作者画像采集闭环

新品类如果启用 XHS 内容采集，默认应把“内容样本、评论需求、作者用户信息、作者历史笔记”作为同一组采集计划来验收。除非业务目标明确只做内容素材或 direct demand 小样本，否则不能只采 `search_notes/get_note_comments` 后就声明人群画像或场景结构就绪。

XHS 采集闭环：

```text
search_notes
  采类目相关笔记，输出 noteId、标题、正文、互动、作者 userid。

get_note_comments
  采评论和用户原话，输出可追溯 commentId，用于 direct demand / verifiedDemand。

get_user_info
  基于 search_notes 作者 userid 补用户详情，输出昵称、地区、账号属性、粉丝、获赞、简介、年龄/性别标签等接口真实返回字段。

get_user_posted_notes
  基于同一批作者 userid 补历史笔记，最多 3 页/人，默认用于人群、场景和表达偏好聚合。
```

关键连接键：

```text
search_notes.note.user.userid
-> get_user_info.userid
-> get_user_posted_notes.userid / user_id / note.user.userid
```

默认采样口径：

- 最多 `100` 位 XHS 作者。
- 每人最多 `3` 页、最多 `60` 条历史笔记 raw。
- 聚合画像时按 `180` 天窗口 + Top `20` 条历史笔记选择。
- 过滤品牌号、买手号、官方卖家号和明显商家账号。

输出与验收：

| 输出 | 用途 |
| --- | --- |
| `collection/xhs_content_notes_*.jsonl` | 内容表达与互动 context |
| `collection/xhs_note_comments_*.jsonl` | 评论 direct demand / verifiedDemand |
| `collection/xhs_user_info_*.jsonl` | 作者画像基础字段 |
| `collection/xhs_user_posted_notes_*.jsonl` | 作者历史笔记、场景、兴趣、表达偏好 |
| `collection/raw_data_manifest.json` | 统一记录 content/comment/user/profile posted notes 状态和失败原因 |
| `insight/social_persona_segments.json` | 聚合后的人群、场景、表达偏好事实 |

`social_persona_segments.json` 进入 EvidencePack 后，只能映射为：

```text
audienceLaneSupport
scenarioPreference
contentExpressionPreference
```

缺 `get_user_info/get_user_posted_notes` 时，本轮可以继续生成评论需求和机会候选，但必须记录 gap：

```text
xhs_persona_raw_not_collected
```

该 gap 的影响是：

- `normalized_fact_matrix.audienceFacts = 0` 合理但必须解释。
- `normalized_fact_matrix.scenarioFacts = 0` 合理但必须解释。
- 机会卡不得声称已有人群画像分布或历史笔记支撑。
- 业务简报只能展示内容/评论用户证据，不能展示不存在的完整用户画像。

### 1.6 必须人工确认的内容

以下内容必须人工确认后才能作为稳定配置进入后续任务包：

- `contentQueries` 是否能代表真实内容搜索口径，不能只等同于货架类目名。
- 触发关键词排序是否符合业务目标；租户定向观察词是否进入 `mustCollectKeywords`。
- lane taxonomy 的业务命名是否合理，是否覆盖该品类真实的人群、场景、问题、材质/工艺、风格/视觉。
- 自有商品、店铺、品牌、竞品边界是否准确。
- 动作卡 proof standard 是否符合该品类，例如入户地垫需要防滑、吸水、刮泥、耐磨、尺寸、门缝高度、易清洁等证明。
- 禁用承诺和高风险表达是否明确，例如安全、防火、环保、儿童、老人等场景不得无证承诺。
- 旧品类词泄露是否为 blocking 问题，发现后必须回到配置或模板层修复。

### 1.7 输入责任矩阵

| 角色 | 需要提供/确认 | 典型产物 |
| --- | --- | --- |
| 业务方 | 业务目标、自有商品边界、定向观察关键词、禁用承诺、人工常识、最终 brief 可读性验收 | onboarding brief、人工审核意见 |
| 数据方 | `.env` 中的 `ZICHEN_TENANT_ID / ZICHEN_USER_ID / ZICHEN_BASE_URL`、DataAPI 权限、可用时间窗、接口失败原因 | capability matrix、raw manifest、gap report |
| 系统/agent | category profile、trigger keyword plan、shelf plan、lane taxonomy 草案、capability matrix、gap report | `category_profile.json`、`trigger_keyword_plan.json`、`shelf_collection_plan.json`、`lane_taxonomy_resolved.json` |
| 人工审核 | contentQueries、触发关键词排序、lane taxonomy、竞品边界、proof standard、最终机会卡/动作卡 | 审核记录、执行文档包 |

### 1.8 标准适配流程

```text
输入收集
-> DataAPI 能力盘点
-> CategoryProfile
-> Trigger Keyword Plan
-> Shelf Plan
-> Lane Taxonomy
-> 采集/上传 raw
-> EvidencePack
-> Findings
-> Opportunity
-> Action
-> Brief
-> L2 验收
```

| 流程步骤 | 关键产物 | 对应任务包 |
| --- | --- | --- |
| 输入收集 | onboarding brief、人工边界说明 | TP-CAT-1 前置 |
| DataAPI 能力盘点 | `dataapi_category_capability_matrix.json`、`dataapi_category_gap_report.md` | TP-CAT-1 |
| CategoryProfile | `strategy/category_profile.json`、`category_profile_bootstrap_trace.json` | TP-CAT-2 |
| Trigger Keyword Plan | `strategy/trigger_keyword_plan.json`、`trigger_keyword_ranking_report.md` | TP-CAT-2 |
| Shelf Plan | `shelf/shelf_collection_plan.json`、`shelf_plan_gap_report.md` | TP-CAT-3 |
| Lane Taxonomy | `strategy/lane_taxonomy_resolved.json`、`lane_taxonomy_gap_report.md` | TP-CAT-4 |
| 采集/上传 raw | `collection/raw_data_manifest.json`、`shelf/raw_shelf_manifest.json` | TP-CAT-7 前置 |
| EvidencePack | `evidence/evidence_pack.json` | TP-CAT-7 |
| Findings | `insight/normalized_fact_matrix.json`、`insight/insight_findings.json` | TP-CAT-7 |
| Opportunity | `opportunity_optimization_result.json`、`opportunity_quality_report.json` | TP-CAT-8 |
| Action | `action_candidate_matrix.json`、`action_quality_report.json` | TP-CAT-9 |
| Brief + L2 | `business_brief.html`、`l2_business_quality_report.json` | TP-CAT-10 |

### 1.9 硬性原则

- 新品类接入不允许改 reasoning 主逻辑来塞品类词。
- 所有品类语义必须来自 `CategoryProfile / LaneTaxonomyResolved / EvidencePack / action template config`。
- DataAPI 社媒人群只支持 persona/context，不直接证明需求。
- tenant/user/baseUrl 属于企业/租户级执行配置，应从 `.env` 或 runtime config 注入，不进入可复用的品类语义层。
- 触发关键词可以来自租户配置或 DataAPI 排序召回；租户配置关键词必须保留并补取指标，DataAPI 排序结果只能作为补充建议。
- 触发关键词和关键词指标是内容采集和机会召回入口，不等于已验证需求。
- 旧品类词泄露必须作为 blocking 问题处理。
- 自动补齐配置必须保留 source trace；缺数据写 gap，不编造。
- 无法提供的最小输入进入 gap report，而不是在下游以默认话术补齐。

## 2. 执行文档包约定

每个任务包沿用现有执行文档机制：

```text
docs/execution/category_onboarding_adaptation/
  TP-CAT-x/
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

执行状态：

```text
planned
in_progress
passed
partial_pass
blocked
superseded
```

只有 `passed`，或被人工明确接受的 `partial_pass`，才进入依赖它的下一个任务包。

## 3. 任务包格式约定

每个任务包必须包含：

- `scope`：触达的 skill、文件或产物边界。
- `inputs`：依赖的上游 artifact、DataAPI endpoint 或字段。
- `outputs`：产出物路径、新增字段或报告。
- `change-points`：关键改动要点，不展开实现细节。
- `metric`：可量化验收指标和阈值。
- `verify`：验证命令、grep 表达或人工验收点。
- `depends-on / parallel-with`：任务依赖关系。

任务编号使用 `TP-CAT-*`，避免和现有 `TP-P0/P1/P2` 冲突。

## 4. 节奏与依赖总览

```mermaid
flowchart LR
  CAT1[TP-CAT-1 DataAPI 类目能力盘点]
  CAT2[TP-CAT-2 CategoryProfile 与触发关键词自动填充]
  CAT3[TP-CAT-3 Shelf Collection Plan 自动填充]
  CAT4[TP-CAT-4 Lane Taxonomy 泛化]
  CAT5[TP-CAT-5 Skill 规范升级]
  CAT6[TP-CAT-6 品类硬编码清理与泛化测试]
  CAT7[TP-CAT-7 EvidencePack 到 Findings 回归]
  CAT8[TP-CAT-8 Opportunity Discovery 回归]
  CAT9[TP-CAT-9 Action Evaluation 回归]
  CAT10[TP-CAT-10 Business Brief 与 L2 报告验收]

  CAT1 --> CAT2
  CAT2 --> CAT3
  CAT2 --> CAT4
  CAT3 --> CAT4
  CAT4 --> CAT5
  CAT4 --> CAT6
  CAT5 --> CAT7
  CAT6 --> CAT7
  CAT7 --> CAT8
  CAT8 --> CAT9
  CAT9 --> CAT10
```

## 5. 新品类适配任务包

### TP-CAT-1：DataAPI 类目能力盘点与接口可用性矩阵

- scope：DataAPI 到新品类 bootstrap 的接口能力确认。
- inputs：
  - `DataAPI/智能体数仓完整接口文档_整理版.md`
  - 目标类目 `入户地垫 / 201829521`
  - `.env` 或 runtime config 中的 `ZICHEN_TENANT_ID / ZICHEN_USER_ID / ZICHEN_BASE_URL`
- outputs：
  - `strategy/dataapi_category_capability_matrix.json`
  - `strategy/dataapi_category_gap_report.md`
- change-points：
  - 枚举类目、关键词、社媒人群、热销商品、价格带、竞品、自有商品、评价、问大家、主图接口。
  - 每个接口标记 `available / best_effort / unavailable / auth_failed / empty_data`。
  - 对文档样例异常、返回字段为空或权限不稳定的接口标记 `best_effort`，不得作为阻塞依赖。
  - 确认 `ZICHEN_TENANT_ID / ZICHEN_USER_ID / ZICHEN_BASE_URL` 是否存在；缺失时写入 gap，不用旧品类默认值代替。
- metric：
  - `requiredEndpointCoverageRate >= 0.80`
  - `categoryIdConsistencyPass = true`
  - `dataapiGapReasonCoverageRate = 1.0`
  - `runtimeTenantConfigPass = true`
  - `runtimeBaseUrlConfigPass = true`
- verify：
  - 确认 `/data/keywords/category_list` 返回 `入户地垫 = 201829521`。
  - 确认 `.env` 或 runtime config 能解析出本轮 DataAPI 所需 tenant/user/baseUrl。
  - 确认关键接口失败时进入 gap report，而不是静默跳过。
- depends-on：无。

### TP-CAT-2：CategoryProfile 与触发关键词自动填充规范与产物

- scope：生成新品类 `strategy/category_profile.json` 和触发关键词计划。
- inputs：
  - TP-CAT-1 capability matrix
  - `/data/keywords/category_list`
  - `/data/ind/category_keywords_detail_v2`
  - `/data/ads_industry_keywords_summary_m`
  - `/data/blue_keyword_7d_v2`
  - `/data/keyword/category_requirements`
  - `/data/bluekeyword/trend`
  - `/data/media/ads_ind_social_media_persona_groups`
  - 租户配置的定向观察关键词 optional
- outputs：
  - `strategy/category_profile.json`
  - `strategy/category_profile_bootstrap_trace.json`
  - `strategy/trigger_keyword_plan.json`
  - `strategy/trigger_keyword_ranking_report.md`
- change-points：
  - 填充 `categoryId / categoryName / industryId / industryName / contentQueries / keywordSeeds`。
  - 从租户定向观察关键词生成 `configuredKeywords[] / mustCollectKeywords[]`。
  - 从 DataAPI 关键词接口按排序维度生成 `dataApiKeywordSources[] / rankedKeywords[] / suggestedExpansionKeywords[]`。
  - 对租户配置关键词补拉对应指标；接口无数据时保留关键词并写 gap。
  - 新增或规范化 `laneGroupLabels`，避免 `hairTypeLanes` 这类假发语义直接出现在业务层。
  - `contentQueries` 不等同于货架类目名，需由关键词接口和人工审核共同确认。
  - DataAPI 社媒人群只进入 persona/context，不进入 verified demand。
  - `category_profile.json` 记录 `industryId=home_decor / industryName=家居饰品`，不写死 tenant/user。
- metric：
  - `categoryProfileRequiredFieldCoverageRate = 1.0`
  - `triggerKeywordPlanCoverageRate = 1.0`
  - `configuredKeywordMetricFetchCoverageRate >= 0.80`
  - `keywordRankingTraceCoverageRate = 1.0`
  - `oldCategoryTermLeakageCount = 0`
  - `categoryProfileTraceCoverageRate >= 0.90`
  - `categoryIndustryAssignmentPass = true`
- verify：
  - `rg -n "刘海|假发|高颅顶|遮白发" strategy/category_profile.json` 无命中。
  - `categoryId` 全链路一致为 `201829521`。
  - `industryId / industryName` 分别为 `home_decor / 家居饰品`。
  - `trigger_keyword_plan.json` 包含 `configuredKeywords / mustCollectKeywords / rankedKeywords / suggestedExpansionKeywords / dataApiKeywordSources`。
  - 租户配置关键词即使无排名或无数据，也保留在 `mustCollectKeywords` 或 gap report。
- depends-on：TP-CAT-1。

### TP-CAT-3：Shelf Collection Plan 自动填充

- scope：生成新品类 `shelf/shelf_collection_plan.json`。
- inputs：
  - TP-CAT-2 `strategy/category_profile.json`
  - TP-CAT-2 `strategy/trigger_keyword_plan.json`
  - `/data/ads_page_module_metric_d`
  - `/data/goods/cate/user`
  - 热销、增速、价格带、竞品、自有商品接口能力矩阵
- outputs：
  - `shelf/shelf_collection_plan.json`
  - `shelf/shelf_plan_gap_report.md`
- change-points：
  - 自动填入 `categoryId / categoryName / dateRange / toolCalls / ownGoodsCandidates`。
  - 从 `.env` 或 runtime config 解析 `tenantId / userId / baseUrl`，materialize 到本轮 `tenantProfile` 和 `sourceConfig.baseUrl`。
  - 把 `mustCollectKeywords[]` 和高优先级 `rankedKeywords[]` 写入关键词维度货架数据拉取计划。
  - 对租户配置关键词拉取关键词指标、价格带商品或相关竞品时，必须记录 keyword source 和排序原因。
  - 仅启用 DataAPI 已确认可用接口。
  - 自有商品缺失时不阻塞，但必须写 `ownCoverageDataGap`。
  - 所有 disabled tool 必须记录原因和可恢复条件。
- metric：
  - `enabledShelfToolCoverageRate >= 0.80`
  - `ownGoodsResolutionStatus != silent_missing`
  - `shelfPlanCategoryIdConsistencyPass = true`
  - `tenantProfileResolvedFromRuntimeConfig = true`
  - `baseUrlResolvedFromRuntimeConfig = true`
  - `triggerKeywordShelfFetchCoverageRate >= 0.80`
- verify：
  - plan 中所有 `cid / category_id / categoryId` 都是 `201829521`。
  - plan 中 `tenantProfile.tenantId / tenantProfile.userId / sourceConfig.baseUrl` 来自本轮 runtime config，不沿用旧类目值。
  - plan 中关键词维度 toolCalls 覆盖 `mustCollectKeywords[]`，未覆盖项进入 gap report。
  - disabled tool 均带有 gap reason。
- depends-on：TP-CAT-2。

### TP-CAT-4：Lane Taxonomy 泛化与入户地垫赛道空间

- scope：把 lane taxonomy 从假发语义泛化为新品类语义。
- inputs：
  - `strategy/category_profile.json`
  - DataAPI 社媒人群：`identity / top_scenes / top_demands / top_pains / tfidf`
  - 关键词与货架商品卖点
  - 人工审核后的品类业务常识
- outputs：
  - `strategy/lane_taxonomy_resolved.json`
  - `strategy/lane_taxonomy_gap_report.md`
- change-points：
  - 建议 lane 组：`audienceLanes / scenarioLanes / problemLanes / materialCraftLanes / styleVisualLanes`。
  - 内部可兼容旧 key，但业务显示必须来自 `laneGroupLabels`。
  - 每条 lane 记录来源：`dataapi_persona / keyword / shelf_goods / manual_review`。
  - 入户地垫 lane 词必须来自证据或人工审核，代码不得写死。
- metric：
  - `laneGroupCoverageRate = 1.0`
  - `laneSourceTraceCoverageRate >= 0.90`
  - `oldCategoryTermLeakageCount = 0`
- verify：
  - 入户地垫 lane 应围绕真实命中词，如防滑、吸水、刮泥、耐磨、易清洗、玄关、入户门、乔迁、商铺等，具体以证据为准。
  - `rg -n "发性/问题|发量|发缝|刘海|假发|高颅顶|遮白发" strategy/lane_taxonomy_resolved.json` 无业务可见命中。
- depends-on：TP-CAT-2 / TP-CAT-3。

### TP-CAT-5：Skill 规范升级

- scope：更新 skill 说明，使新品类配置成为稳定流程。
- inputs：
  - TP-CAT-1 至 TP-CAT-4 的产物与 gap
  - 现有 P0/P1/P2 specs
- outputs：
  - 更新后的相关 skill 说明与共享 schema 原则。
- change-points：
  - `data-collection`：增加 DataAPI category bootstrap 验收口径。
  - `shelf-market-intelligence`：增加 DataAPI 生成 shelf collection plan 的规则。
  - `parameter-pack-management`：明确 `CategoryProfile` 新品类必填项。
  - `evidence-pack`：明确 DataAPI 社媒人群和 shelf facts 的证明力边界。
  - `opportunity-vector-optimizer`：明确消费配置化 lane taxonomy，不读写品类硬编码词。
  - `action-evaluation`：动作专属依据来自新品类 evidence bundle。
  - `opportunity-reasoning-report`：业务简报只显示新品类业务语言。
- metric：
  - `skillCategoryOnboardingCoverageRate = 1.0`
  - skill manifest / loader checks 全通过。
- verify：
  - `python3 skills/adapters/validate_skill_manifests.py`
  - `python3 skills/adapters/hermes_loader.py --check`
  - `python3 skills/adapters/openclaw_loader.py --check`
- depends-on：TP-CAT-4。

### TP-CAT-6：品类硬编码清理与泛化测试

- scope：清理 optimizer、brief、action-evaluation、insight-report 里的旧品类硬编码。
- inputs：
  - 代码静态扫描结果
  - TP-CAT-4 lane taxonomy
  - 入户地垫 fixture
- outputs：
  - `evaluation/category_neutrality_report.json`
  - `evaluation/category_neutrality_report.md`
- change-points：
  - 业务表达中的动作依据、详情页证明、链接裂变不再使用假发默认词。
  - 所有品类词来自 category profile、lane taxonomy、evidence facts 或 action template config。
  - 对不得完全删除的历史 fixture 文案建立路径白名单，避免误报。
- metric：
  - `oldCategoryTermLeakageCount = 0`
  - `categoryConfiguredTermUsageRate >= 0.90`
  - `categoryNeutralityFixturePass = true`
- verify：
  - 对入户地垫产物跑 `rg "刘海|假发|高颅顶|遮白发"`。
  - 单测覆盖入户地垫 fixture。
- depends-on：TP-CAT-4。

### TP-CAT-7：入户地垫 EvidencePack 到 Findings 回归

- scope：跑 P1 前半段，验证事实层能正确适配新品类。
- inputs：
  - `collection/raw_data_manifest.json`
  - `shelf/raw_shelf_manifest.json`
  - `strategy/category_profile.json`
  - `strategy/trigger_keyword_plan.json`
  - `strategy/lane_taxonomy_resolved.json`
- outputs：
  - `evidence/evidence_pack.json`
  - `insight/normalized_fact_matrix.json`
  - `insight/insight_findings.json`
- change-points：
  - 评论、问大家、评价进入 direct/reverse。
  - 关键词、货架、社媒人群进入 proxy/context。
  - 内容素材采集优先使用 `trigger_keyword_plan.rankedKeywords[].contentCollectionPriority`。
  - 租户配置关键词对应的内容素材、互动和评论要单独标记 keyword source，便于后续判断“定向观察词”和“自然排序词”的差异。
  - 负向表达和购买顾虑必须有结构化 findings。
  - DataAPI 社媒人群支持人群和场景，不支持 `demandStrength`。
- metric：
  - `inputFreshnessPass = true`
  - `factClassificationCoverageRate = 1.0`
  - `purchaseBarrierFindingCount >= 1`
  - `keywordDemandSignalCount >= 3`
  - `triggerKeywordContentCollectionCoverageRate >= 0.80`
- verify：
  - 跑 P0/P1 相关 builder。
  - EvidencePack / normalized facts 中能看到触发关键词来源和内容素材采集优先级。
  - L2 报告能区分真实低分、产物缺失、指标未实现。
- depends-on：TP-CAT-5 / TP-CAT-6。

### TP-CAT-8：入户地垫 Opportunity Discovery 回归

- scope：验证 P1 后半段机会卡是否按新品类 lane 发现。
- inputs：
  - `insight/normalized_fact_matrix.json`
  - `insight/insight_findings.json`
  - `strategy/lane_taxonomy_resolved.json`
- outputs：
  - `opportunity/lane_opportunity_candidates.json`
  - `opportunity/opportunity_vector_matrix.json`
  - `opportunity/opportunity_optimization_result.json`
  - `evaluation/opportunity_quality_report.json`
- change-points：
  - 机会必须说明命中的人群、场景、问题、材质/工艺、风格/视觉 lane。
  - proxy-only 不进入正式机会。
  - 同质机会按 `opportunityIdentityKey` 合并。
  - 机会卡不允许沿用假发里的机会主题、动作意图或证明语言。
- metric：
  - `qualifiedOpportunityRate >= 0.70`
  - `distinctOpportunityRate >= 0.70`
  - `evidenceGroundingRate >= 0.80`
  - `reverseEvidenceCoverageRate >= 0.70`
- verify：
  - 机会卡不出现旧品类词。
  - 每个正式机会有 lane summary 和证据角色说明。
- depends-on：TP-CAT-7。

### TP-CAT-9：入户地垫 Action Evaluation 回归

- scope：验证动作卡是否有新品类专属依据与可执行边界。
- inputs：
  - `opportunity/opportunity_optimization_result.json`
  - `evidence/evidence_pack.json`
  - `insight/normalized_fact_matrix.json`
  - `opportunity/score_gate_result.json`
- outputs：
  - `opportunity/action_candidate_matrix.json`
  - `opportunity/action_quality_report.json`
  - `opportunity/action_quality_report.md`
- change-points：
  - 动作专属依据围绕防滑、吸水、刮泥、耐磨、尺寸、门缝高度、清洁、主图/详情页证明等真实证据。
  - 缺详情页 9 图、竞品拆解、评价/问大家时，不得标为 `action_ready`。
  - 行动依据必须回答“为什么是这个动作”，不是复述“为什么有这个机会”。
- metric：
  - `actionSpecificityRate >= 0.80`
  - `targetObjectSpecificityRate >= 0.80`
  - `validationMetricCoverageRate >= 0.80`
  - `reusedRationaleRate <= 0.20`
- verify：
  - 每张动作卡的 `actionEvidenceBundle` 不完全复用机会依据。
  - `data_needed / blocked` 不进入正式行动卡。
- depends-on：TP-CAT-8。

### TP-CAT-10：Business Brief 与 L2 报告新品类验收

- scope：生成入户地垫业务简报和评估报告。
- inputs：
  - TP-CAT-8 / TP-CAT-9 产物
  - L2 eval builder
- outputs：
  - `opportunity/business_brief.html`
  - `opportunity/business_brief.md`
  - `opportunity/business_brief.json`
  - `evaluation/l2_business_quality_report.json`
  - `evaluation/l2_business_quality_report.md`
- change-points：
  - brief 只消费新产物，不自行推断机会或动作依据。
  - 展示新品类业务语言，不展示工程字段和旧品类话术。
  - 70 分以下机会默认不进入 HTML/MD 正文，仍保留在 JSON 供机器反查。
- metric：
  - `inputFreshnessPass = true`
  - `qualifiedOpportunityRate >= 0.70`
  - `distinctOpportunityRate >= 0.70`
  - `evidenceGroundingRate >= 0.80`
  - `executableActionRate >= 0.70`
  - `actionSpecificityRate >= 0.80`
  - `oldCategoryTermLeakageCount = 0`
- verify：
  - 打开 HTML 人工验收。
  - 跑 `build_run_eval_report.py`。
  - `rg "刘海|假发|高颅顶|遮白发" opportunity/business_brief.*` 无命中。
- depends-on：TP-CAT-9。

## 6. 指标汇总

| Task | Primary Output | Primary Metric | Target | Depends On |
| --- | --- | --- | --- | --- |
| TP-CAT-1 | `dataapi_category_capability_matrix.json` | `requiredEndpointCoverageRate` | `>= 0.80` | - |
| TP-CAT-2 | `category_profile.json` + `trigger_keyword_plan.json` | `triggerKeywordPlanCoverageRate` | `= 1.0` | TP-CAT-1 |
| TP-CAT-3 | `shelf_collection_plan.json` | `triggerKeywordShelfFetchCoverageRate` | `>= 0.80` | TP-CAT-2 |
| TP-CAT-4 | `lane_taxonomy_resolved.json` | `laneGroupCoverageRate` | `= 1.0` | TP-CAT-2/3 |
| TP-CAT-5 | skill docs | `skillCategoryOnboardingCoverageRate` | `= 1.0` | TP-CAT-4 |
| TP-CAT-6 | `category_neutrality_report.json` | `oldCategoryTermLeakageCount` | `= 0` | TP-CAT-4 |
| TP-CAT-7 | `insight_findings.json` | `triggerKeywordContentCollectionCoverageRate` | `>= 0.80` | TP-CAT-5/6 |
| TP-CAT-8 | `opportunity_optimization_result.json` | `distinctOpportunityRate` | `>= 0.70` | TP-CAT-7 |
| TP-CAT-9 | `action_quality_report.json` | `actionSpecificityRate` | `>= 0.80` | TP-CAT-8 |
| TP-CAT-10 | `business_brief.html` + L2 report | `oldCategoryTermLeakageCount` | `= 0` | TP-CAT-9 |

## 7. 执行顺序

1. `TP-CAT-1 -> TP-CAT-2 -> TP-CAT-3 -> TP-CAT-4`
2. `TP-CAT-5` 与 `TP-CAT-6` 在 TP-CAT-4 后执行。
3. `TP-CAT-7 -> TP-CAT-8 -> TP-CAT-9 -> TP-CAT-10`
4. 每个 task 执行完停下，写执行文档包，等待人工审核后再进入下一个 task。

## 8. 后续执行的最小验收命令

文档静态检查：

```bash
rg -n "TP-CAT-1|TP-CAT-10|入户地垫|201829521|home_decor|家居饰品|ZICHEN_TENANT_ID|ZICHEN_USER_ID|ZICHEN_BASE_URL|trigger_keyword_plan|mustCollectKeywords|rankedKeywords|triggerKeywordPlanCoverageRate|triggerKeywordContentCollectionCoverageRate|oldCategoryTermLeakageCount|categoryProfileRequiredFieldCoverageRate" \
  docs/specs/category_onboarding_adaptation_task_plan.md
```

新品类泄露检查示例：

```bash
rg -n "刘海|假发|高颅顶|遮白发" \
  projects/<category-project>/opportunity_tasks/<task-id>/strategy \
  projects/<category-project>/opportunity_tasks/<task-id>/insight \
  projects/<category-project>/opportunity_tasks/<task-id>/opportunity
```

L2 验收示例：

```bash
python3 skills/shared/eval/scripts/build_run_eval_report.py \
  --artifact-root projects/<category-project>/opportunity_tasks/<task-id>
```

## 9. Assumptions

- 本文档只定义任务包，不执行 DataAPI 调用，不改变 builder。
- 首个新品类验收使用 `入户地垫 / 201829521`。
- 首个新品类按 `家居饰品 / home_decor` 归属处理。
- 当前品类的 `tenantId / userId / baseUrl` 从 `.env` 或 runtime config 解析，使用 `ZICHEN_TENANT_ID / ZICHEN_USER_ID / ZICHEN_BASE_URL`。
- 入户地垫的具体 lane 词必须来自 DataAPI、社媒、评论、问大家、货架商品或人工审核后的 category profile，不在代码里写死。
- 现有 P0/P1/P2 指标继续作为主评估口径；本文新增的是新品类配置完整性和旧品类词泄露指标。
