# 新品类到卡片推理端到端实施总揽

日期：2026-06-12  
状态：实施导航规范  
适用范围：以新品类为起点，跑通 Content OS 多源数据、统一事实、机会卡、动作卡、业务简报、Card Reasoning Wiki 和 open_llm_wiki 知识编译的完整流程。

首个试点品类：

```text
categoryName: 入户地垫
categoryId: 201829521
industryName: 家居饰品
industryId: home_decor
```

## 1. 文档定位

本文是实施总揽，不替代任何分册规范。它回答：

```text
新增一个品类后，按什么顺序执行？
每一步读哪份规范？
每一步输入、输出、验收指标是什么？
哪些结果进入 Content OS 正式链路？
哪些结果只进入 open_llm_wiki 知识编译和诊断？
什么时候需要人工审核？
```

四份分册职责：

| 文档 | 解决的问题 | 本文中的角色 |
|---|---|---|
| `docs/specs/category_onboarding_adaptation_task_plan.md` | 新品类如何接入、DataAPI/关键词/货架/lane 如何配置 | 类目适配输入和 `TP-CAT-*` 任务包 |
| `content-os/docs/card_reasoning_wiki_design_implementation.md` | 卡片推理系统、卡片类型、规则、关系、失败案例如何设计 | 卡片推理协议和 Runtime Ownership Matrix |
| `docs/specs/card_reasoning_wiki_unified_evidence_integration.md` | Unified Evidence Model 如何和 Card Reasoning Wiki 集成 | raw/evidence/fact/card/opportunity/action trace |
| `docs/specs/open_llm_wiki_content_os_integration_design.md` | open_llm_wiki 如何作为知识编译工作台接入 Content OS | `TP-OLW-*` adapter、wiki 编译、回流诊断 |

相关基础规范：

- `docs/specs/implementation_roadmap_p0_p1_p2.md`
- `docs/specs/unified_evidence_model_p1_design.md`
- `docs/specs/action_card_evaluation_p2_design.md`
- `docs/specs/opportunity_l2_business_quality_eval_spec.md`

## 2. 总目标

以新品类为单位，跑通以下闭环：

```text
类目输入和运行配置
→ DataAPI 能力盘点和采集计划
→ Content OS P0/P1/P2 正向链路
→ Runtime business object cards / card graph / card source mapping
→ open_llm_wiki 项目导出
→ open_llm_wiki ingest、semantic units、task index、quality report
→ 回流 Content OS reasoning diagnostics
→ 业务简报和 L2 / reasoning quality 验收
→ 新任务包、failure book、learning patch 沉淀
```

最终验收不是“能生成报告”，而是：

- 机会卡质量更可信：有明确需求、场景、人群、货架、反向证据和独立身份。
- 机会卡多样性更真实：不是标题差异或关键词变体，而是 lane / demand / scenario / audience / gap 的真实差异。
- 动作卡更可执行：有对象、动作专属依据、数据需求、验证指标和退出条件。
- 卡片推理可追溯：每个 claim 能追到 evidence/fact/sourceRef，知道用了哪些规则。
- open_llm_wiki 可查询：业务方能问清楚“为什么成立、缺什么证据、下一步怎么做”。
- 新品类不泄露旧品类语义。

## 3. 端到端流程图

```text
E2E-0 输入与边界确认
  ↓
E2E-1 CategoryProfile / Trigger Keyword / Shelf Plan / Lane Taxonomy
  ↓
E2E-2 Raw Collection / Raw Manifest / Data Gap
  ↓
E2E-3 Content OS P0/P1/P2 正向链路
  ↓
E2E-3a-1 XHS Persona Relevance Cleanup
  ↓
E2E-3a-2 Data-driven Emergent Lane Candidate Builder
  ↓
E2E-4 Runtime Cards / Card Graph / Card Source Mapping
  ↓
E2E-5 Content OS → open_llm_wiki Export
  ↓
E2E-6 open_llm_wiki Ingest / Semantic Units / Task Index / Quality Report
  ↓
E2E-7 open_llm_wiki → Content OS Import Diagnostics
  ↓
E2E-8 Business Brief / Evidence Explorer / Wiki Query 人工验收
  ↓
E2E-9 Gap / Derived Task Packages / Learning Patch
```

标准数据流：

```text
Raw Data / DataAPI / XHS / DY / Shelf
→ evidence/evidence_pack.json
→ insight/normalized_fact_matrix.json
→ insight/insight_findings.json
→ insight/social_persona_relevance_report.json
→ insight/social_persona_segments_clean.json
→ strategy/emergent_lane_candidates.json
→ strategy/emergent_lane_review_report.md
→ opportunity/opportunity_optimization_result.json
→ opportunity/action_candidate_matrix.json
→ opportunity/action_quality_report.json
→ opportunity/business_brief.html
→ reasoning/business_object_cards.json
→ reasoning/reasoning_card_graph.json
→ reasoning/card_source_mapping.json
→ open_llm_wiki project
→ .llm-wiki/semantic-units/index.json
→ .llm-wiki/task-index.json
→ .llm-wiki/quality-report.json
→ reasoning/open_llm_wiki_import_report.json
→ reasoning/card_reasoning_quality_report.json
```

## 4. Ownership 原则

本流程采用双系统分工：

```text
Content OS 管真实证据下的卡片实例、关系图、机会卡、动作卡、score、readiness 和业务报告。
open_llm_wiki 管卡片知识、规则、示例、失败案例、semantic units、task index 和质量巡检。
```

硬性边界：

- `EvidencePack 2.0` 是事实 source of truth。
- open_llm_wiki 不直接修改机会分、score gate、action readiness。
- open_llm_wiki 回流结果默认是 diagnostic / review / learning patch candidate。
- 行业 know-how 只能作为 rule、proof standard、missingProofTask，不是 evidence。
- 未审核 wiki 草稿不得进入 Content OS 运行时 compiled rules。
- 旧品类词泄露是新品类验收 blocking 问题。

## 5. E2E 阶段定义

### E2E-0：输入与边界确认

目标：明确新品类最小启动输入和人工边界。

主要参考：

- `category_onboarding_adaptation_task_plan.md` §1

输入：

- `categoryName / categoryId / industryName / industryId`
- `.env` 中的 `ZICHEN_TENANT_ID / ZICHEN_USER_ID / ZICHEN_BASE_URL`
- 业务目标：新品、改品、货架优化、内容种草、链接裂变或综合机会
- 自有商品边界：品牌、店铺、商品候选、排除项
- 数据范围：时间窗、渠道、XHS/DY/DataAPI/shelf/comments/Q&A
- 人工常识：禁用词、季节性、风险场景、不能碰的承诺

输出：

```text
strategy/onboarding_brief.md
strategy/category_runtime_config_check.json
strategy/manual_boundary_notes.md
```

验收指标：

| 指标 | 目标 |
|---|---|
| `categoryIdentityPresent` | `true` |
| `tenantRuntimeConfigPresent` | `true` |
| `businessGoalDefined` | `true` |
| `ownCompetitorBoundaryReviewed` | `true` 或 gap |
| `forbiddenClaimListPresent` | `true` 或 gap |

人工审核：

- 类目和行业是否正确。
- 自有商品和竞品边界是否可用。
- 风险承诺是否明确。

### E2E-1：类目配置与采集计划

目标：生成新品类的 `CategoryProfile`、触发关键词、货架采集计划和 lane taxonomy。

主要参考：

- `category_onboarding_adaptation_task_plan.md`
- `TP-CAT-1` 到 `TP-CAT-4`

输入：

- E2E-0 产物
- DataAPI 类目、关键词、货架、社媒人群、商品和评价能力
- 租户定向观察关键词 optional

输出：

```text
strategy/dataapi_category_capability_matrix.json
strategy/dataapi_category_gap_report.md
strategy/category_profile.json
strategy/trigger_keyword_plan.json
strategy/trigger_keyword_ranking_report.md
shelf/shelf_collection_plan.json
strategy/lane_taxonomy_resolved.json
strategy/lane_taxonomy_gap_report.md
```

验收指标：

| 指标 | 目标 |
|---|---|
| `categoryProfileRequiredFieldCoverageRate` | `>= 0.90` |
| `triggerKeywordPlanCoverageRate` | `>= 0.90` |
| `mustCollectKeywordMetricCoverageRate` | `>= 0.90` 或 gap |
| `shelfCollectionPlanExecutableRate` | `>= 0.90` |
| `laneTaxonomyReviewStatus` | `approved` 或 `emergent_needed` |
| `oldCategoryTermLeakageCount` | `= 0` |

降级：

- 没有人工 lane taxonomy 时，允许进入数据驱动 emergent lane 路径。
- DataAPI 接口不可用时写 gap，不用样例数据替代。

### E2E-2：Raw 采集与 Manifest 验收

目标：采集或上传真实 raw，并记录接口状态、分页、失败和缺口。

主要参考：

- `category_onboarding_adaptation_task_plan.md`
- `implementation_roadmap_p0_p1_p2.md` P0 freshness / lineage 原则

输入：

- `category_profile.json`
- `trigger_keyword_plan.json`
- `shelf_collection_plan.json`
- content queries / XHS / DY / shelf 配置

输出：

```text
collection/raw_data_manifest.json
collection/xhs_*.jsonl optional
collection/dy_*.jsonl optional
collection/xhs_content_raw_manifest.json optional
collection/xhs_user_info_*.jsonl optional
collection/xhs_user_posted_notes_*.jsonl optional
shelf/raw_shelf_manifest.json
shelf/raw/*.json
collection/data_gap_report.md
```

验收指标：

| 指标 | 目标 |
|---|---|
| `rawManifestPresent` | `true` |
| `shelfManifestPresent` | `true` 或 gap |
| `mustCollectKeywordRawCoverageRate` | `>= 0.80` 或 gap |
| `apiFailureReasonRecordedRate` | `= 1.0` |
| `sampleDataSubstitutionCount` | `= 0` |

#### XHS 内容与作者画像同步采集要求

当新品类 E2E 任务启用 XHS 内容采集，并且后续机会卡需要消费人群、场景或内容表达偏好时，XHS 采集必须把以下四类接口视为同一组采集与验收闭环：

```text
search_notes
  -> 采集类目相关笔记，提取 noteId、标题、正文、互动、作者 userid。

get_note_comments
  -> 采集可追溯评论，形成 direct demand / verifiedDemand 候选。

get_user_info
  -> 对 search_notes 选出的作者补用户详情，形成画像基础字段。

get_user_posted_notes
  -> 对同一批作者补历史笔记，形成 audience / scenario / expression context。
```

最小连接键必须可追溯：

```text
search_notes.note.user.userid
-> get_user_info.userid
-> get_user_posted_notes.userid / user_id / note.user.userid
```

默认采样口径：

- 从 XHS 搜索笔记作者中最多选择 `100` 位作者。
- 每位作者最多翻 `3` 页历史笔记，每人最多 `60` 条 raw posted notes。
- 画像聚合时按 `180` 天窗口 + Top `20` 条历史笔记选择。
- 过滤品牌号、买手号、官方卖家号和明显商家账号；商家画像需要单独声明，不得混入普通消费者画像。

Manifest 必须同时记录内容与画像 raw：

```text
collection/xhs_content_raw_manifest.json
collection/raw_data_manifest.json.sources[].contentFiles[]
collection/raw_data_manifest.json.sources[].commentFiles[]
collection/raw_data_manifest.json.sources[].userProfileFiles[]
collection/raw_data_manifest.json.sources[].userPostedNoteFiles[]
collection/raw_data_manifest.json.sources[].contentCommentExecutionSummary
collection/raw_data_manifest.json.sources[].userProfileExecutionSummary
```

验收指标：

| 指标 | 目标 |
|---|---|
| `xhsContentNoteCount` | `> 0` 或明确 no-data gap |
| `xhsCommentCount` | `> 0` 或明确 comments gap |
| `selectedAuthorCount` | `> 0` when XHS persona enabled |
| `userInfoSuccessCount` | `> 0` when XHS persona enabled |
| `postedNotesSuccessCount` | `> 0` when XHS persona enabled |
| `userProfileFilesAvailableRate` | `= 1.0` for declared available files |
| `userPostedNoteFilesAvailableRate` | `= 1.0` for declared available files |
| `personaJoinKeyCoverageRate` | `>= 0.90` |
| `merchantAccountFilteredCount` | present, can be `0` |

如果只完成 `search_notes/get_note_comments`，则本轮只能声明“内容与评论 direct demand 可用”；不得声明 `audienceFacts/scenarioFacts` 就绪。缺 `get_user_info/get_user_posted_notes` 时，必须在 `raw_data_manifest` 和 `data_gap_report.md` 记录 `xhs_persona_raw_not_collected`。

XHS 作者画像不直接证明需求成立。后续必须先生成 `insight/social_persona_segments.json`，再由 EvidencePack 映射为：

```text
audienceLaneSupport
scenarioPreference
contentExpressionPreference
```

这些 evidence 只能进入 `audienceFacts / scenarioFacts / contentExpressionPreference`，不能进入 `demandStrength`、`verifiedDemand` 或独立机会放大依据。

人工审核：

- 抽样检查 raw 是否真实来自当前类目。
- 检查租户定向关键词是否没有被排序结果覆盖掉。
- 随机抽查 5 个 XHS 作者，确认其来自类目相关 `search_notes`，`get_user_info.userid` 与历史笔记作者一致，历史笔记与品类、人群或场景有关。

#### TP-E2E-2e：DataAPI v2 Tool Registry Runner Adapter

触发条件：E2E-2 发现新品类货架、关键词、竞品、自有商品、评论、视觉、投流或社媒人群接口不是旧 `sky_tree.market.* / /ind-api` 接口族，而是 DataAPI `/data/...`、`/goods/...`、`/agent/...`、`/get_*` 等接口族；或人工 curl 已验证 DataAPI v2 接口可用，但现有 runner 尚不能自动采集。

目标：让 DataAPI raw 采集从“人工 curl 验证”升级为“可重复、可配置、可扩展的 tool registry runner”，并继续满足 E2E-2 的 raw manifest、gap、lineage 和 secret hygiene 约束。首批 E2E 只跑必要 smoke/core 接口，但 runner 设计不能硬编码在首批接口列表上。

输入：

- `shelf/shelf_collection_plan_dataapi_v2.json`
- `strategy/dataapi_tool_registry.json` optional
- `DataAPI/category-tree.json`
- `DataAPI/智能体数仓完整接口文档_整理版.md`
- `.env` 或 runtime secret source：
  - `ZICHEN_TENANT_ID`
  - `ZICHEN_USER_ID`
  - `ZICHEN_BASE_URL`
  - `ZICHEN_APP_CODE_KEY`
  - `ZICHEN_APP_CODE`

接口契约：

```text
URL:
  如果 ZICHEN_BASE_URL 已经以 /data 结尾：
    {baseUrl}/{relativeEndpointWhenBaseUrlIncludesData}
  否则：
    {baseUrl}{docEndpoint}

Query:
  tenantId={ZICHEN_TENANT_ID}
  userId={ZICHEN_USER_ID}

Headers:
  x-ca-appCodeKey: {ZICHEN_APP_CODE_KEY}
  x-ca-appCode: {ZICHEN_APP_CODE}
  Content-Type: application/json

Body:
  tool-specific params from shelf_collection_plan_dataapi_v2.json
  or strategy/dataapi_tool_registry.json
```

接口目录来源：

```text
Source of catalog:
  DataAPI/智能体数仓完整接口文档_整理版.md

Runner contract:
  1. 从 DataAPI 文档或人工整理 registry 读取 tool definitions。
  2. 从 shelf_collection_plan_dataapi_v2.json 读取本轮 enabled tools。
  3. 对 enabled tools 执行真实调用或记录 unsupported_tool_gap。
  4. 不允许 silent skip；不允许用首批接口列表代表完整 DataAPI 能力边界。
```

`dataapi_tool_registry` 最小字段：

```text
toolName
module
businessPurpose
method
docEndpoint
relativeEndpointWhenBaseUrlIncludesData
queryParams
headers
bodySchema
requiredParams
pagination
outputPath
evidenceRole
proofPower
targetArtifact
enabled
dependsOn
secretPolicy
knownDocIssues
```

接口分组要求：

| 接口组 | 典型 endpoint | 进入链路 |
|---|---|---|
| 类目/公共配置 | `/data/goods/dim_ea_tb_cate`、`/data/cust/category_list`、`/data/keywords/category_list`、`/data/ads_data_source_cate_d`、`/data/ads_page_module_metric_d` | `CategoryProfile`、采集时间窗、指标口径 |
| 类目销售/增长 | `/data/ads_category_analysis_y`、`/data/ads_category_analysis_m`、`/data/ads_category_growth_stats_y` | 类目趋势、机会背景、freshness |
| 热销/增速商品 | `/data/ads_ind_trade_category_goods_m`、`/data/ads_ind_sycm_speed_category_goods_m`、`/data/ads_ind_trade_category_goods_w`、`/data/ads_ind_sycm_category_speed_goods_w`、`/data/cust/ads_top_rising_cid_goods_analysis_m` | shelf / competitor proxy facts |
| 价格带 | `/data/ads_price_range_rank_m`、`/data/ads_goods_price_range_rank_m`、`/data/ads_price_range_rank_m_cust_price`、`/data/ads_goods_price_range_rank_m_cust_price`、`/data/cust/ads_price_range_analysis_m` | price lane、benchmark、动作对象边界 |
| 关键词/需求分类 | `/data/bluekeyword/list`、`/data/keyword/trend`、`/data/keyword/category_requirements`、`/data/bluekeyword/trend`、`/data/blue_keyword_relation`、`/data/blue_keyword_7d`、`/data/blue_keyword_7d_v2`、`/data/ind/category_keywords_detail`、`/data/ind/category_keywords_detail_v2`、`/data/keywords_element_d`、`/data/ads_industry_keywords_summary_m`、`/data/ads_industry_keywords_7d` | trigger keywords、keyword proxy facts、emergent lane seed |
| 竞争/市场结构 | `/data/competition_pattern_analysis_v3`、`/data/shop_competition_pattern_analysis_v3`、`/data/ads_cust_competition_pattern_m`、`/data/dim_ind_goods_m`、`/data/agent/competition_pattern_analysis_v3`、`/data/ads_shop_analysis_m`、`/data/ads_rpt_category_top300_analysis`、`/get_sku_info_pro` | competitor facts、benchmark objects、market structure、SKU-level benchmark |
| 自有商品/经营指标 | `/data/dim_goods_shop_basic_all`、`/data/goods/goods_ad_data_summary`、`/goods/ads_mature_plan_agg_nd`、`/data/goods/ads_fact_item_summary_d`、`/data/goods/list/byUserIds`、`/data/goods/scene_summary_d`、`/data/goods/ind_sum`、`/data/goods/ind_info` | own coverage、reverse evidence、action target objects |
| 评论/问大家/用户表达 | `/get_positive_comment_data`、`/product_comment_content2`、`/product_question_content2`、`/agent/taotian_comment_keywords` | demand direct/proxy、purchase barriers、action proof tasks |
| 视觉/详情页 | `/get_main_image_info`、`/data/cust/ads_ecommerce_visual_analysis_m`、`/data/cust/ads_goods_visual_analysis_m`、`/data/cust/ads_ec_goods_visual_analysis_m` | visual proof、详情页 9 图拆解、素材动作依据 |
| 投流/链接 | `/data/cust/ads_ad_flow_goods_7d`、`/data/cust/ads_ad_flow_plan_goods_promotion_7d`、`/data/cust/ads_ad_flow_plan_goods_keyword_7d`、`/data/goods/ads_wxt_goods_ad_data_sr`、`/data/goods/ads_promotion_paid_metrics_summary_d` | link split test、traffic validation metrics |
| 社媒人群 | `/data/media/ads_ind_social_media_persona_groups`、`/get_crowd_gender_info`、`/get_crowd_age_info` | persona/context only，不直接证明需求 |
| 智能任务/诊断 | `/data/goods/ads_goods_shop_goods_task_1d`、`/data/goods/ads_goods_shop_goods_task_cm`、`/data/goods/ads_goods_shop_goods_task_cw`、`/data/goods/diagnosis_content`、`/self-api/data/goods/goods_info` | diagnostic/supporting facts，不替代 opportunity/action 计算 |

首批 E2E 必跑 smoke/core 接口：

| 数据目标 | endpoint |
|---|---|
| 租户类目树 | `/data/goods/dim_ea_tb_cate` |
| 月热销商品 | `/data/ads_ind_trade_category_goods_m` |
| 月增速商品 | `/data/ads_ind_sycm_speed_category_goods_m` |
| 周热销商品 | `/data/ads_ind_trade_category_goods_w` |
| 周增速商品 | `/data/ads_ind_sycm_category_speed_goods_w` |
| 价格带概览 | `/data/ads_price_range_rank_m` |
| 价格带商品 | `/data/ads_goods_price_range_rank_m_cust_price` |
| 近 7 天行业关键词 | `/data/ads_industry_keywords_7d` |

说明：首批接口只用于验证 `入户地垫 / 201829521` 的 DataAPI v2 endpoint family、鉴权、类目参数、分页、raw 写盘和 manifest gap 闭环。后续某个品类或动作需要评论、问大家、视觉、投流、社媒人群或智能任务时，必须通过 `dataapi_tool_registry.enabled=true` 加入本轮 plan；runner 若尚不支持该 tool，必须记录 `unsupported_tool_gap`，不能静默跳过。

输出：

```text
strategy/dataapi_tool_registry.json optional
shelf/raw_shelf_manifest.json
shelf/raw/monthly_top_goods.json
shelf/raw/monthly_speed_goods.json
shelf/raw/weekly_top_goods.json
shelf/raw/weekly_speed_goods.json
shelf/raw/price_band_summary.json
shelf/raw/industry_keywords_7d.json
shelf/raw/price_band_goods_*.json
shelf/raw/dataapi_*.json
collection/raw_data_manifest.json
collection/data_gap_report.md
```

验收指标：

| 指标 | 目标 |
|---|---|
| `categoryTreeCategoryValidated` | `true` |
| `shelfEndpointFamilyValid` | `true` |
| `dataApiEndpointFamilyValid` | `true` |
| `dataApiHeaderAuthPresent` | `true` |
| `rawSecretLeakageCount` | `0` |
| `shelfRawFileCount` | `> 0` 或真实 API gap |
| `dataApiRawFileCount` | `> 0` 或真实 API gap |
| `apiFailureReasonRecordedRate` | `= 1.0` |
| `sampleDataSubstitutionCount` | `= 0` |
| `firstPassInterfaceCoverageRate` | `= 1.0` 或真实 API gap |
| `configuredToolCoverageRate` | `= 1.0`，以本轮 enabled tools 为分母 |
| `unsupportedConfiguredToolCount` | `= 0`；如大于 0，本轮最多 `partial_pass` |
| `catalogTraceCoverageRate` | `= 1.0`，每个 tool execution 可追到 DataAPI 文档或 registry |

实现约束：

- 不删除旧 Sky Tree runner 能力；旧品类回归仍可能依赖 `sky_tree.market.*`。
- endpoint family 必须由 plan/source config 选择，不能靠品类名称硬编码。
- DataAPI runner 必须按 tool registry 驱动；接口组、endpoint、method、query/body 参数、分页和 outputPath 都来自配置或 registry，不写死在品类脚本里。
- DataAPI 文档中返回示例为空、字段说明为空、路径含占位符、请求路径重复或乱码的接口，进入 `knownDocIssues`，运行时可采集但必须在 manifest 中标注风险。
- runner 可以记录 `envKey`、header 名、endpoint、query param 名，但不得把 `ZICHEN_APP_CODE_KEY / ZICHEN_APP_CODE` 的明文值写入任何 artifact、日志或执行文档。
- `tenantId/userId` 是企业运行配置，不得被 Evidence Explorer 当作消费者用户。
- 如果 DataAPI 返回签名错误、鉴权失败、空数据、分页失败，必须进入 `raw_shelf_manifest.dataGaps[]`，不能用样例数据补齐。
- 社媒人群、年龄/性别分布、投流指标、视觉分析等接口只能按 `evidenceRole / proofPower` 进入对应事实角色，不能因为来自 DataAPI 就直接当作需求成立证据。

测试建议：

```text
1. Synthetic runner test:
   - 输入 DataAPI v2 plan
   - 断言调用 /data/... endpoint
   - 断言 query 包含 tenantId/userId
   - 断言 header 包含 x-ca-appCodeKey/x-ca-appCode
   - 断言 artifact 不包含 secret 明文

2. Tool registry test:
   - 输入包含评论/视觉/投流/社媒人群的 registry
   - enabled tool 能生成 tool execution 或 unsupported_tool_gap
   - configuredToolCoverageRate 以 enabled tools 计算
   - unknown endpoint 不 silent skip

3. Legacy regression test:
   - 旧 sky_tree.market plan 仍走 legacy endpoint catalog
   - 旧 tests/test_shelf_collection_runner_contract.py 不回退

4. E2E fixture test:
   - 用入户地垫 category tree fixture 验证 categoryPath
   - raw_shelf_manifest 写入 dataapi.growth.* tool executions
```

状态规则：

- `passed`：DataAPI v2 runner 成功执行本轮 enabled tools，写入 raw files，且 manifest/gap 可解释所有失败；不代表 DataAPI 文档里全部接口都已实现。
- `partial_pass`：接口鉴权和 endpoint family 正确，但部分接口真实返回空、业务日期无数据、文档字段不完整，或存在已记录的 `unsupported_tool_gap`；gap 记录完整且不影响当前 E2E 最小验收。
- `blocked`：缺 `ZICHEN_APP_CODE_KEY / ZICHEN_APP_CODE`、endpoint 拼接错误、secret 泄露、仍调用 `/ind-api`、或本轮 required enabled tool 被静默跳过。

#### TP-E2E-2k：DataAPI Keyword Intelligence Runner

触发条件：E2E-2 发现 `strategy/trigger_keyword_plan.json` 仍是人工 bootstrap，或者 `shelf/raw/industry_keywords_7d.json` 为空，但 DataAPI 文档中存在可用的关键词明细、蓝海词、趋势和关联图谱接口。

目标：把关键词采集从单一 `industry_keywords_7d` 扩展成可重复的 keyword intelligence runner，产出 `keyword/raw_keyword_manifest.json`、多接口 raw、`trigger_keyword_ranking_report.md`，并回写 `trigger_keyword_plan.json` 的真实指标和排序来源。

输入：

- `strategy/trigger_keyword_plan.json`
- `shelf/shelf_collection_plan_dataapi_v2.json`
- `DataAPI/智能体数仓完整接口文档_整理版.md`
- `.env` 或 runtime secret source：
  - `ZICHEN_TENANT_ID`
  - `ZICHEN_USER_ID`
  - `ZICHEN_BASE_URL`
  - `ZICHEN_APP_CODE_KEY`
  - `ZICHEN_APP_CODE`

首批支持接口：

| 数据目标 | endpoint | 说明 |
|---|---|---|
| 近 7 天行业关键词 | `/data/ads_industry_keywords_7d` | 兼容旧 shelf 关键词工具；为空时只记录 gap，不终止 runner |
| 类目搜索词明细 | `/data/ind/category_keywords_detail_v2` | 优先补齐搜索人气、供需比、点击率、支付买家、蓝海标记 |
| 月度关键词 | `/data/ads_industry_keywords_summary_m` | 当 7 天接口为空时提供月度 fallback |
| 类目蓝海词 | `/data/blue_keyword_7d_v2` | 提供补充词和蓝海代理指标 |
| 关键词趋势 | `/data/bluekeyword/trend` | 对 `mustCollectKeywords` 和高优先级词逐词拉趋势 |
| 关键词关联图谱 | `/data/blue_keyword_relation` | 发现相关词、词簇和 emergent lane seed |

输出：

```text
keyword/raw_keyword_manifest.json
keyword/raw/industry_keywords_7d.json
keyword/raw/category_keywords_detail_v2.json
keyword/raw/ads_industry_keywords_summary_m.json
keyword/raw/blue_keyword_7d_v2.json
keyword/raw/bluekeyword_trend_<keyword>.json
keyword/raw/blue_keyword_relation.json
strategy/trigger_keyword_ranking_report.md
strategy/trigger_keyword_plan.json
```

验收指标：

| 指标 | 目标 |
|---|---|
| `keywordRunnerImplemented` | `true` |
| `keywordToolCatalogCoverageRate` | `>= 0.80`，以首批支持接口为分母 |
| `keywordRawFileCount` | `> 0` 或真实 API gap |
| `configuredKeywordMetricFetchCoverageRate` | `>= 0.80` 或真实 API gap |
| `mustCollectKeywordMetricCoverageRate` | `>= 0.80` 或真实 API gap |
| `keywordRankingTraceCoverageRate` | `= 1.0` |
| `keywordProxyBoundaryPass` | `true`，产物不得生成或派生 `demandStrength` |
| `rawSecretLeakageCount` | `0` |
| `sampleDataSubstitutionCount` | `0` |

实现约束：

- 租户配置关键词必须保留；即使接口无指标，也只能标记 `missing_metric_gap`，不能从 `mustCollectKeywords` 删除。
- DataAPI 推荐关键词只能作为补充建议和内容采集优先级，不能直接替代人工关注词。
- 关键词指标属于 proxy/context，可进入 keyword proxy facts、emergent lane seed 和内容采集计划；不能单独证明需求成立。
- `industry_keywords_7d` 为空时，必须继续执行 detail/monthly/blue/trend/relation fallback 接口。
- runner 不写明文 appCode、appCodeKey、tenantId、userId 到业务可见报告；manifest 只记录 env-key presence 或脱敏 source trace。

测试建议：

```text
1. Synthetic multi-endpoint test:
   - industry_keywords_7d 返回空
   - category_keywords_detail_v2 / monthly / blue / trend / relation 返回 synthetic rows
   - 断言 keyword/raw 下有 raw 文件，manifest 有 source trace
   - 断言 trigger_keyword_plan.rankedKeywords[].metrics 被回写

2. Proxy boundary test:
   - keyword runner 的 manifest、plan、report 全文不包含 demandStrength
   - 关键词接口只标记 proxy/context，不进入 direct demand

3. Secret hygiene test:
   - manifest/report 不包含 ZICHEN_APP_CODE_KEY / ZICHEN_APP_CODE 明文

4. Legacy regression test:
   - run_shelf_collection.py 的既有 shelf runner contract 不回退
```

#### TP-E2E-2m：Shelf Data Completeness Probe

触发条件：基础 shelf runner 已能跑通热销/增速/价格带，但机会卡和动作卡仍缺竞品结构、自有商品经营、视觉证明、评论问大家和投流验证数据；或 DataAPI 文档存在大量货架相关接口，但尚不确定哪些对当前租户/类目可用。

目标：对 DataAPI 文档中的货架候选接口做小样本 smoke probe，输出可用性、字段、空数据、失败原因和链路归属，不把 probe 结果直接当成机会或动作。

输入：

- `shelf/shelf_collection_plan_dataapi_v2.json`
- `strategy/trigger_keyword_plan.json` optional
- `DataAPI/智能体数仓完整接口文档_整理版.md`
- `.env` 或 runtime secret source：
  - `ZICHEN_TENANT_ID`
  - `ZICHEN_USER_ID`
  - `ZICHEN_BASE_URL`
  - `ZICHEN_APP_CODE_KEY`
  - `ZICHEN_APP_CODE`

首批 probe 接口组：

| 接口组 | endpoint | downstream role |
|---|---|---|
| 类目趋势/指标口径 | `/data/ads_category_analysis_y`、`/data/ads_category_analysis_m`、`/data/ads_category_growth_stats_y`、`/data/ads_page_module_metric_d`、`/data/ads_data_source_cate_trade_d` | category context / freshness / metric availability |
| 竞争格局/竞品 | `/data/competition_pattern_analysis_v3`、`/data/shop_competition_pattern_analysis_v3`、`/data/ads_cust_competition_pattern_m`、`/data/dim_ind_goods_m`、`/data/ads_shop_analysis_m`、`/data/ads_rpt_category_top300_analysis`、`/get_sku_info_pro` | competitor facts / benchmark objects / SKU-level benchmark |
| 自有商品/经营指标 | `/data/dim_ind_goods_m`、`/data/goods/list/byUserIds`、`/agent/dim_goods_shop_basic_all`、`/agent/goods_id/ads_fact_item_summary_d`、`/goods/ads_mature_plan_agg_nd`、`/data/goods/ads_fact_item_summary_d`、`/data/goods/ads_fact_item_summary_nd`、`/data/goods/ads_goods_shop_goods_task_cm`、`/data/goods/ads_goods_shop_goods_task_cw` | own coverage / reverse evidence / action target objects |
| 视觉/详情页 | `/get_main_image_info`、`/analysis/main_detail_p`、`/data/cust/ads_ecommerce_visual_analysis_m`、`/data/cust/ads_goods_visual_analysis_m`、`/data/cust/ads_ec_goods_visual_analysis_m` | visual proof / detail-page proof tasks |
| 评论/问大家 | `/get_positive_comment_data`、`/product_comment_content2`、`/product_question_content2`、`/agent/taotian_comment_keywords` | purchase barriers / review evidence / proof tasks |
| 投流/链接验证 | `/data/cust/ads_ad_flow_goods_7d`、`/data/cust/ads_ad_flow_plan_goods_promotion_7d`、`/data/cust/ads_ad_flow_plan_goods_keyword_7d`、`/data/goods/goods_ad_data_summary`、`/data/goods/ads_wxt_goods_ad_data_sr`、`/data/goods/ads_promotion_paid_metrics_summary_d` | traffic validation / link split metrics |

输出：

```text
shelf/probe/shelf_data_completeness_probe.json
shelf/probe/shelf_data_completeness_probe.md
shelf/probe/raw/*.json
collection/data_gap_report.md  # optional append/update
```

probe result 最小字段：

```text
probeId
group
toolName
method
docEndpoint
relativeEndpointWhenBaseUrlIncludesData
requestPreview
status = available | empty_data | failed | unsupported | skipped_missing_dependency
recordCount
fieldCoverage[]
requiredParamsPresent
downstreamRole
proofPower = direct | proxy | diagnostic | reverse
recommendedStage = now | next_phase | action_phase | skip
warnings[]
rawResponsePath
```

验收指标：

| 指标 | 目标 |
|---|---|
| `probeRunnerImplemented` | `true` |
| `candidateEndpointCount` | `>= 20` |
| `probeAttemptCoverageRate` | `>= 0.80` synthetic；live 可按权限/gap 降级 |
| `gapReasonCoverageRate` | `1.0` |
| `downstreamRoleCoverageRate` | `1.0` |
| `rawSecretLeakageCount` | `0` |
| `sampleDataSubstitutionCount` | `0` |

状态规则：

- `passed`：probe runner 能对候选接口生成完整可用性矩阵，所有失败/空数据都有原因，且无 secret leak。
- `partial_pass`：synthetic 合同通过，但 live probe 尚未跑；或 live probe 有接口失败但 gap 原因完整。
- `blocked`：无法解析 DataAPI runtime config、probe 静默跳过 enabled endpoint、或 artifact 泄露明文凭据。

实现约束：

- probe 只判断接口可用性和字段情况，不生成机会卡、不改 score、不改 action readiness。
- 对 `返回示例为空对象 / 字段说明为空 / 路径含占位符 / GET/POST 参数位置不一致` 的接口要保留 `knownDocIssues`。
- 有 dependency 的接口，例如评论/主图/投流依赖 `goods_id_list`，如果本轮没有商品 ID，只能标 `skipped_missing_dependency`，不能伪造商品 ID。
- `tenantId/userId` 是企业运行配置，不得作为消费者用户进入 Evidence Explorer。

#### TP-E2E-2m-a：DataAPI Probe Parameter + URL Calibration

触发条件：`TP-E2E-2m-live` 真实 probe 发现接口返回 `application/cbor + NullPointerException`、`Required parameters:userIdList Does not exist`、`SQL run failed`、或 `code != 200` 的 JSON 错误，但当前 probe report 将其归为 `failed / empty_data`，无法区分“真实无数据”和“runner 调用不准”。

目标：校准 DataAPI probe 的 URL 拼接、参数命名、参数位置、参数格式和状态分类，让后续货架完整性探针能可靠回答“这个接口对当前租户/类目是否可用”，而不是把参数错误误判成业务数据缺口。

输入：

- `projects/entryway-mat/opportunity_tasks/e2e_201829521/shelf/probe/shelf_data_completeness_probe.json`
- `projects/entryway-mat/opportunity_tasks/e2e_201829521/shelf/probe/raw/*.json`
- `projects/entryway-mat/opportunity_tasks/e2e_201829521/shelf/shelf_collection_plan_dataapi_v2.json`
- `DataAPI/智能体数仓完整接口文档_整理版.md`
- `.env` runtime keys，只在本机运行时读取，不写入 artifact 明文

根因假设：

| 问题 | 当前现象 | 需要校准的层 |
|---|---|---|
| 非 `/data` endpoint URL 拼接 | `/agent/...`、`/goods/...`、`/get_*` 返回 CBOR/NullPointer | 当 `ZICHEN_BASE_URL` 已以 `/5/data/` 结尾时，非 `/data` 文档路径需要回退到 `/5/` 根路径再拼接 |
| query/body 参数名不匹配 | `/data/goods/list/byUserIds` 返回 `Required parameters:userIdList Does not exist` | 参数名从 `user_id_list` 校准为 `userIdList`，并明确 query 参数 |
| 参数格式不匹配 | `biz_month_list=2026-05` 被 SQL cast 成 decimal | 校准 array/list 参数的编码方式，例如 quoted list、逗号列表、或 body/query 位置 |
| JSON 错误被当空数据 | `code=10005/10301` 仍归为 `empty_data` | 状态分类新增 `parameter_error / api_error` |
| 自有商品依赖源不准 | own operation 使用市场榜单 goodsId | 自有商品 probe 先用租户/用户商品池生成 `ownGoodsIdsCsv`，市场榜单 goodsId 只用于竞品/市场 proxy |

需要修改的文件：

```text
skills/core/shelf-market-intelligence/scripts/probe_shelf_data_completeness.py
skills/core/shelf-market-intelligence/scripts/run_shelf_collection.py
skills/core/shelf-market-intelligence/SKILL.md
tests/test_shelf_data_completeness_probe_contract.py
tests/test_shelf_collection_runner_contract.py
docs/execution/category_to_card_reasoning_e2e/201829521-entryway-mat/run-*/...
```

核心改造点：

1. URL resolver：
   - `/data/...`：如果 configured base 已含 `/data`，继续使用 stripped relative endpoint。
   - `/agent/...`、`/goods/...`、`/get_*`、`/analysis/...`、`/product_*`：如果 configured base 已含 `/data`，需要先移除末尾 `/data`，再按 doc endpoint 拼接。
   - report 中写入 `resolvedUrlFamily`，但不得写入完整 secret query。

2. 参数形态 registry：
   - 为每个 probe endpoint 显式记录 `queryParams`、`bodyParams`、`paramEncoding`。
   - 首批必须校准：
     - `/data/goods/list/byUserIds`：`userIdList` query。
     - `/data/goods/ads_fact_item_summary_d`：`goods_id_list/start_date/end_date` body，必要时带 `userIdList` query 或记录文档冲突。
     - `/data/goods/ads_fact_item_summary_nd`：quoted goods list body。
     - `/data/goods/ads_goods_shop_goods_task_cm`：`biz_month_list` 的真实编码方式。
     - `/agent/dim_goods_shop_basic_all`：`goods_ids` query + 非 `/data` URL family。
     - `/goods/ads_mature_plan_agg_nd`：非 `/data` URL family + own goods list。

3. 状态分类：
   - `available`：`code=200` 且有 `data.result` rows，或该接口文档定义的成功结构有可用数据。
   - `empty_data`：`code=200` 且请求参数确认正确，但 result 为空。
   - `parameter_error`：返回 `Required parameters`、参数类型转换、必填缺失、SQL cast 参数错误。
   - `api_error`：服务端异常、CBOR 错误、NullPointer、非 JSON 错误。
   - `skipped_missing_dependency`：缺少自有 goodsId、shopId、keyword 等 runtime 依赖。

4. 自有商品 seed：
   - 先从 `/data/goods/list/byUserIds` 或 `/self-api/data/goods/ind-dim_goods_shop_basic_all` 获取 `ownGoodsIdsCsv`。
   - 如果 `/data/dim_ind_goods_m` 已被业务确认是租户商品池，也可以作为 `ownGoodsIdsCsv` 的 seed 来源。
   - 自有 `ownGoodsIdsCsv` 也可作为 `/get_sku_info_pro?goods_id_list=${ownGoodsIdsCsv}` 的输入，用于拉取竞品 SKU 分析；该结果进入 `competitorBenchmark / competitionGap`，不能进入 `ownCoverage` 或 `verifiedDemand`。
   - own operation / visual / review / traffic action-phase probe 默认使用 own goods ids。
   - market top goods ids 保留为 `marketSampleGoodsIds`，不得混入 own goods evidence。

输出：

```text
shelf/probe/shelf_data_completeness_probe.json
shelf/probe/shelf_data_completeness_probe.md
shelf/probe/raw/*.json
docs/execution/category_to_card_reasoning_e2e/201829521-entryway-mat/run-*/...
```

新增或收紧指标：

| 指标 | 目标 |
|---|---|
| `nonDataEndpointUrlCalibrationCoverageRate` | `1.0` |
| `parameterErrorMisclassifiedCount` | `0` |
| `apiErrorMisclassifiedCount` | `0` |
| `ownGoodsSeedResolved` | `true` 或明确 `skipped_missing_dependency` |
| `ownGoodsMarketGoodsMixingCount` | `0` |
| `probeStatusTaxonomyCoverageRate` | `1.0` |
| `rawSecretLeakageCount` | `0` |

验收：

```bash
PYTHONDONTWRITEBYTECODE=1 content-os/.venv/bin/python -m pytest \
  tests/test_shelf_data_completeness_probe_contract.py \
  tests/test_shelf_collection_runner_contract.py \
  -q

python3 skills/adapters/validate_skill_manifests.py
python3 skills/adapters/hermes_loader.py --check
python3 skills/adapters/openclaw_loader.py --check
```

可选 live 验收：

```bash
PYTHONDONTWRITEBYTECODE=1 content-os/.venv/bin/python \
  skills/core/shelf-market-intelligence/scripts/probe_shelf_data_completeness.py \
  --artifact-root projects/entryway-mat/opportunity_tasks/e2e_201829521 \
  --collection-plan projects/entryway-mat/opportunity_tasks/e2e_201829521/shelf/shelf_collection_plan_dataapi_v2.json \
  --timeout-sec 45
```

状态规则：

- `passed`：synthetic tests 证明 URL/参数/status 分类正确，live probe 不再把已知参数错误归为 `empty_data`。
- `partial_pass`：synthetic tests 通过，但部分 live endpoint 仍返回服务端异常；报告必须明确 `api_error` 和下一步人工/接口方确认项。
- `blocked`：无法确定 base URL family、无法获取自有商品 seed、或修正后仍泄露 runtime secret。

#### TP-E2E-2m-b：DataAPI Calibrated Live Reprobe

触发条件：`TP-E2E-2m-a` 已完成 URL family、参数形态、状态分类和 own goods seed 校准，需要用真实 DataAPI 重新生成 shelf completeness probe，验证旧的 `failed / empty_data` 是否被更准确地归类。

目标：用校准后的 probe runner 重跑 `shelf_data_completeness_probe`，输出新版 endpoint matrix，并比较旧版结果：

- `failed` 是否下降或被拆分为 `api_error / parameter_error / skipped_missing_dependency`。
- `goods_list_by_user_ids` 是否能作为 own goods seed 返回自有商品。
- own operation / visual / review / traffic probe 是否不再混用 market sample goods。
- `rawSecretLeakageCount=0`。

输入：

```text
projects/entryway-mat/opportunity_tasks/e2e_201829521/shelf/shelf_collection_plan_dataapi_v2.json
content-os/.env runtime secrets
skills/core/shelf-market-intelligence/scripts/probe_shelf_data_completeness.py
```

输出：

```text
projects/entryway-mat/opportunity_tasks/e2e_201829521/shelf/probe/shelf_data_completeness_probe.json
projects/entryway-mat/opportunity_tasks/e2e_201829521/shelf/probe/shelf_data_completeness_probe.md
projects/entryway-mat/opportunity_tasks/e2e_201829521/shelf/probe/raw/*.json
docs/execution/category_to_card_reasoning_e2e/201829521-entryway-mat/run-*/...
```

验收：

```bash
PYTHONDONTWRITEBYTECODE=1 content-os/.venv/bin/python \
  skills/core/shelf-market-intelligence/scripts/probe_shelf_data_completeness.py \
  --artifact-root projects/entryway-mat/opportunity_tasks/e2e_201829521 \
  --collection-plan projects/entryway-mat/opportunity_tasks/e2e_201829521/shelf/shelf_collection_plan_dataapi_v2.json \
  --timeout-sec 45

jq '.quality' projects/entryway-mat/opportunity_tasks/e2e_201829521/shelf/probe/shelf_data_completeness_probe.json
```

状态规则：

- `passed`：live probe 完成，secret 不泄露，状态分类可信，旧参数/URL 误判消失。
- `partial_pass`：live probe 完成，但部分 endpoint 仍 `api_error / parameter_error / skipped_missing_dependency`，原因已记录并可决定后续 runner 任务。
- `blocked`：live probe 无法完成、runtime auth 不可用、或 artifact 泄露 secret。

#### TP-E2E-2m-c：Dim Goods Seed + Agent Goods Core Metrics Probe

触发条件：`TP-E2E-2m-b` live probe 显示 `/data/goods/list/byUserIds` 仍不能稳定返回自有商品 seed，但用户已验证当前租户/用户下 `/data/dim_ind_goods_m` 能返回商品列表，且 `/agent/goods_id/ads_fact_item_summary_d` 能按 `goods_id` 返回商品核心经营指标。

目标：把 `/data/dim_ind_goods_m` 纳入 goods seed 来源，并用 seed 出来的 `goods_id` 触发 `/agent/goods_id/ads_fact_item_summary_d` 小样本探针，恢复商品级经营指标、视觉、评论、问大家和投流接口的依赖入口。

输入：

```text
projects/entryway-mat/opportunity_tasks/e2e_201829521/shelf/shelf_collection_plan_dataapi_v2.json
projects/entryway-mat/opportunity_tasks/e2e_201829521/shelf/probe/raw/dataapi_shelf_dim_ind_goods_m.json optional existing seed
content-os/.env runtime secrets
DataAPI/智能体数仓完整接口文档_整理版.md
```

实现要点：

1. goods seed 顺序：
   - 优先保留已有 `shelf/raw/own_goods.json` 和 `shelf/raw/own_goods_metrics_nd.json`。
   - 当前 DataAPI v2 入户地垫链路允许使用 `/data/dim_ind_goods_m` 作为本租户商品 seed，并在 report 中写明 `ownGoodsSeedSource=dataapi.shelf.dim_ind_goods_m`。
   - `/data/goods/list/byUserIds` 降级为可选 seed 来源；失败时不再阻塞 `dim_ind_goods_m` 已返回的商品级 probe。

2. 商品核心指标探针：
   - 新增 endpoint：`/agent/goods_id/ads_fact_item_summary_d`。
   - 参数位置：`goods_id/start_time/end_time` 放 query，body 可为空。
   - `goods_id` 来自 seed 的 `firstGoodsId`。
   - `start_time/end_time` 默认使用 latest completed week 的 `weekEndDate`。

3. 事实边界：
   - 本任务只恢复商品级 raw/probe 能力，不直接生成机会卡或动作卡。
   - `dim_ind_goods_m` 的商品 seed 必须带 source trace；若后续业务方发现它包含竞品/行业样本，需要在 CategoryProfile/own goods boundary 中人工确认。
   - market hot/speed/price-band goods 仍只能作为 `marketSampleGoodsIds`，不得混入 own operation probes。

输出：

```text
skills/core/shelf-market-intelligence/scripts/probe_shelf_data_completeness.py
tests/test_shelf_data_completeness_probe_contract.py
projects/entryway-mat/opportunity_tasks/e2e_201829521/shelf/probe/shelf_data_completeness_probe.json  # live rerun optional
docs/execution/category_to_card_reasoning_e2e/201829521-entryway-mat/run-*/...
```

新增或收紧指标：

| 指标 | 目标 |
|---|---|
| `ownGoodsSeedResolved` | `true` when `dim_ind_goods_m` returns goods rows |
| `ownGoodsSeedSource` | present in `sampleInputs` |
| `agentGoodsCoreMetricsProbeAvailable` | true or explicit `empty_data/parameter_error/api_error` with warning |
| `ownGoodsMarketGoodsMixingCount` | `0` |
| `rawSecretLeakageCount` | `0` |

验收：

```bash
PYTHONDONTWRITEBYTECODE=1 content-os/.venv/bin/python -m pytest \
  tests/test_shelf_data_completeness_probe_contract.py \
  tests/test_shelf_collection_runner_contract.py \
  tests/test_dataapi_keyword_runner_contract.py \
  -q
```

可选 live 验收：

```bash
PYTHONDONTWRITEBYTECODE=1 content-os/.venv/bin/python \
  skills/core/shelf-market-intelligence/scripts/probe_shelf_data_completeness.py \
  --artifact-root projects/entryway-mat/opportunity_tasks/e2e_201829521 \
  --collection-plan projects/entryway-mat/opportunity_tasks/e2e_201829521/shelf/shelf_collection_plan_dataapi_v2.json \
  --timeout-sec 45
```

状态规则：

- `passed`：synthetic contract 证明 `dim_ind_goods_m` seed 能触发 `/agent/goods_id/ads_fact_item_summary_d`，且旧的 market goods 混用仍为 0。
- `partial_pass`：synthetic contract 通过，但 live endpoint 返回空或服务端错误；必须记录为接口/数据 gap。
- `blocked`：无法从任何真实 seed 来源拿到商品 ID，或 runtime artifact 泄露 secret。

### E2E-3：Content OS P0/P1/P2 正向链路

目标：从 raw 和配置生成正式 Content OS artifacts。

主要参考：

- `implementation_roadmap_p0_p1_p2.md`
- `unified_evidence_model_p1_design.md`
- `action_card_evaluation_p2_design.md`
- `opportunity_l2_business_quality_eval_spec.md`

输入：

- E2E-1 / E2E-2 产物

输出：

```text
evidence/evidence_pack.json
insight/normalized_fact_matrix.json
insight/insight_findings.json
opportunity/opportunity_optimization_result.json
opportunity/score_gate_result.json
opportunity/action_candidate_matrix.json
opportunity/action_quality_report.json
opportunity/business_brief.json
opportunity/business_brief.md
opportunity/business_brief.html
evaluation/l2_business_quality_report.json
evaluation/l2_business_quality_report.md
```

验收指标：

| 指标 | 目标 |
|---|---|
| `inputFreshnessPass` | `true` |
| `lineageBlockCoverageRate` | `= 1.0` |
| `qualifiedOpportunityRate` | 不低于 baseline 或明确 gap |
| `distinctOpportunityRate` | 不低于 baseline 或明确 gap |
| `evidenceGroundingRate` | 不低于 baseline |
| `reverseEvidenceCoverageRate` | 不低于 baseline |
| `actionReadyOpportunityRate` | 不低于 baseline 或明确 gap |
| `actionSpecificityRate` | 不低于 baseline |
| `standaloneActionLeakageCount` | `= 0` |
| `oldCategoryTermLeakageCount` | `= 0` |

降级：

- 低分机会默认不进入业务简报可见正文。
- proxy-only opportunity 不进入 validated opportunities。
- `data_needed / blocked` 动作不进入正式行动卡。

#### TP-E2E-3f：XHS Author Persona Collection And Downstream Rebuild

触发条件：E2E-3 或 TP-E2E-3b 已经采集 XHS 内容/评论，但 `insight/social_persona_segments.json` 缺失，或 `normalized_fact_matrix.audienceFacts/scenarioFacts` 为 `0`，导致机会卡无法消费人群画像、场景结构和作者历史笔记信号。

目标：把 XHS 作者画像采集纳入内容采集闭环，并从 EvidencePack 开始重建后续 P1/P2 链路，验证人群画像和场景结构是否进入可计算层。

输入：

```text
strategy/category_profile.json
strategy/trigger_keyword_plan.json
collection/xhs_content_notes_*.jsonl optional existing
collection/xhs_note_comments_*.jsonl optional existing
collection/raw_data_manifest.json
content-os/.env runtime secrets:
  TIKHUB_API_KEY
```

执行命令：

```bash
cd /Users/yichen/Desktop/OntologyBrain/content_os

ROOT=projects/entryway-mat/opportunity_tasks/e2e_201829521
ENV_FILE=/Users/yichen/Desktop/OntologyBrain/content_os/content-os/.env
PY=content-os/.venv/bin/python

PYTHONDONTWRITEBYTECODE=1 $PY \
  skills/core/data-collection/scripts/collect_xhs_persona_tikhub.py \
  --artifact-root $ROOT \
  --env-file $ENV_FILE \
  --keywords 入户地垫 门口地垫 玄关地垫 \
  --max-users 100 \
  --search-pages 3 \
  --search-page-size 20 \
  --posted-notes-max-pages 3 \
  --max-posted-notes-per-user 60 \
  --time-filter 一周内

PYTHONDONTWRITEBYTECODE=1 $PY \
  skills/core/social-persona-segments/scripts/build_social_persona_segments.py \
  --artifact-root $ROOT

PYTHONDONTWRITEBYTECODE=1 $PY \
  skills/core/social-persona-segments/scripts/validate_social_persona_segments.py \
  --artifact-root $ROOT

PYTHONDONTWRITEBYTECODE=1 $PY \
  skills/core/evidence-pack/scripts/build_evidence_pack.py \
  --artifact-root $ROOT

PYTHONDONTWRITEBYTECODE=1 $PY \
  skills/core/evidence-pack/scripts/build_normalized_fact_matrix.py \
  --artifact-root $ROOT

PYTHONDONTWRITEBYTECODE=1 $PY \
  skills/core/opportunity-vector-optimizer/scripts/build_opportunity_vector_optimizer.py \
  --artifact-root $ROOT

PYTHONDONTWRITEBYTECODE=1 $PY \
  skills/core/opportunity-score-gate/scripts/build_score_gate_result.py \
  --artifact-root $ROOT

PYTHONDONTWRITEBYTECODE=1 $PY \
  skills/reasoning/action-evaluation/scripts/build_action_evaluation.py \
  --artifact-root $ROOT

PYTHONDONTWRITEBYTECODE=1 $PY \
  skills/core/opportunity-reasoning-report/scripts/build_business_brief.py \
  --artifact-root $ROOT

PYTHONDONTWRITEBYTECODE=1 $PY \
  skills/shared/eval/scripts/build_run_eval_report.py \
  --artifact-root $ROOT
```

输出：

```text
collection/xhs_user_info_*.jsonl
collection/xhs_user_posted_notes_*.jsonl
collection/raw_data_manifest.json
insight/social_persona_segments.json
evidence/evidence_pack.json
insight/normalized_fact_matrix.json
insight/insight_findings.json
insight/opportunity_optimization_result.json
opportunity/score_gate_result.json
opportunity/action_candidate_matrix.json
opportunity/action_quality_report.json
opportunity/business_brief.{json,md,html}
eval/run_eval_report.json
```

验收指标：

| 指标 | 目标 |
|---|---|
| `selectedAuthorCount` | `> 0` |
| `userInfoSuccessCount` | `> 0` |
| `postedNotesSuccessCount` | `> 0` |
| `socialPersonaSegmentCount` | `> 0` 或明确 filtered/no-data gap |
| `sampleUserCount` | `> 0` |
| `sampledHistoryNoteCount` | `>= 8` for minimally useful persona sample |
| `socialPersonaEvidenceCount` | `> 0` |
| `audienceFactsCount` | `> 0` |
| `scenarioFactsCount` | `> 0` |
| `personaEvidenceDemandStrengthLeakageCount` | `= 0` |
| `validatedOpportunityCount` | 不低于上一轮，或明确 persona 后重新分流原因 |
| `oldCategoryTermLeakageCount` | `= 0` |

验收脚本：

```bash
python3 - <<'PY'
import json
from pathlib import Path
root = Path("projects/entryway-mat/opportunity_tasks/e2e_201829521")

pack = json.loads((root/"evidence/evidence_pack.json").read_text())
mat = json.loads((root/"insight/normalized_fact_matrix.json").read_text())
persona = json.loads((root/"insight/social_persona_segments.json").read_text())
opt = json.loads((root/"insight/opportunity_optimization_result.json").read_text())
aq = json.loads((root/"opportunity/action_quality_report.json").read_text())
ev = json.loads((root/"eval/run_eval_report.json").read_text())

blocks = pack["evidenceBlocks"]
persona_blocks = [b for b in blocks if b.get("type") == "socialPersonaEvidence"]
payload = json.dumps(persona_blocks, ensure_ascii=False)

print("socialPersonaSegments:", len(persona.get("segments", [])))
print("sampleUserCount:", persona.get("quality", {}).get("sampleUserCount"))
print("sampledHistoryNoteCount:", persona.get("quality", {}).get("sampledHistoryNoteCount"))
print("socialPersonaEvidence:", len(persona_blocks))
print("personaSignalRoles:", sorted({b.get("signalRole") for b in persona_blocks}))
print("audienceFacts:", len(mat["factGroups"]["audienceFacts"]))
print("scenarioFacts:", len(mat["factGroups"]["scenarioFacts"]))
print("personaDemandStrengthLeakage:", payload.count("demandStrength"))
print("validatedOpportunities:", len(opt["validatedOpportunities"]))
print("candidateOpportunities:", len(opt["candidateOpportunities"]))
print("actionSpecificityRate:", aq["metrics"].get("actionSpecificityRate"))
print("inputFreshnessPass:", ev.get("inputFreshnessPass"))
print("overallPass:", ev.get("overallPass"))
PY
```

状态规则：

- `passed`：画像 raw、persona segment、socialPersonaEvidence、audienceFacts、scenarioFacts 全部非空，且没有 demandStrength 泄露。
- `partial_pass`：作者画像 raw 已采到，但 segments 为空；必须说明是商家过滤、历史笔记过期、品类相关度不足还是接口字段缺失。
- `blocked`：TikHub 鉴权失败、网络不可用、`get_user_info/get_user_posted_notes` 无法返回可解析 raw，或 manifest 无法建立 userid join key。

边界：

- XHS 作者画像只支持 audience/scenario/expression context，不直接证明需求成立。
- 历史笔记不能进入 `verifiedDemand`、`demandStrength` 或 score gate 的 direct demand。
- 如果只补画像，不补 DY，本轮仍应保留 DY gap，不用 XHS 画像代替 DY 证据。
- 本任务不解决 brief 低分 validated opportunity 可见性；该问题进入 `TP-E2E-3h`。

#### TP-E2E-3f-c：Manifest Reconciliation

触发条件：XHS 内容/评论采集和 XHS 作者画像采集已经分别成功，但 `collection/raw_data_manifest.json` 只能表达其中一类来源，导致下游只能看到 content/comment 或 persona 的一部分。

目标：把 content/comment/persona 三类 XHS raw 来源合并成一个统一 `collection/raw_data_manifest.json`，作为后续 EvidencePack、SocialPersonaSegments、NormalizedFactMatrix 的唯一 raw manifest 入口。

输入：

```text
collection/xhs_content_raw_manifest.json
collection/raw_data_manifest.json  # persona manifest before reconciliation
collection/xhs_content_notes_*.jsonl
collection/xhs_note_comments_*.jsonl
collection/xhs_search_notes_*.jsonl
collection/xhs_user_info_*.jsonl
collection/xhs_user_posted_notes_*.jsonl
```

输出：

```text
collection/raw_data_manifest.json
```

统一 manifest 必须包含：

```text
sources[].datasetId = xhs_content_tikhub
sources[].datasetId = xhs_persona_tikhub
quality.contentCommentSourcePresent = true
quality.personaSourcePresent = true
quality.contentCommentPersonaUnified = true
reconciliation.contentManifestRef
reconciliation.personaManifestRef
reconciliation.recordCountCorrections[]
```

执行命令：

```bash
ROOT=projects/entryway-mat/opportunity_tasks/e2e_201829521
PY=content-os/.venv/bin/python

PYTHONDONTWRITEBYTECODE=1 $PY \
  skills/core/data-collection/scripts/reconcile_xhs_manifests.py \
  --artifact-root $ROOT

PYTHONDONTWRITEBYTECODE=1 $PY \
  skills/core/data-collection/scripts/validate_mediacrawler_manifest.py \
  --raw-manifest $ROOT/collection/raw_data_manifest.json
```

验收指标：

| 指标 | 目标 |
|---|---|
| `contentCommentSourcePresent` | `true` |
| `personaSourcePresent` | `true` |
| `contentCommentPersonaUnified` | `true` |
| `rawManifestValidationPass` | `true` |
| `recordCountMatchesDiskRows` | `true` |

重建范围：

```text
build_social_persona_segments.py
validate_social_persona_segments.py
build_evidence_pack.py
build_normalized_fact_matrix.py
build_opportunity_vector_optimizer.py
build_score_gate_result.py
build_action_evaluation.py
build_business_brief.py
build_run_eval_report.py --fixture-id <category-fixture-id>
```

状态规则：

- `passed`：统一 manifest 验证通过，画像进入 `socialPersonaEvidence/audienceFacts/scenarioFacts`，后续 P1/P2 产物可重建。
- `partial_pass`：统一 manifest 验证通过，但后续 business brief 或 L2 仍因类别化 validator、旧 legacy refs、动作具体度不足等非 manifest 问题失败。
- `blocked`：任一 source 缺失、recordCount 无法校准、manifest validator 失败，或 persona builder 无法读取 raw。

### E2E-3a：Data-driven Emergent Lane Discovery

目标：从真实 raw/evidence/finding 中发现数据驱动的 emergent lane，补充或挑战 E2E-1 的人工 lane 草案。

本任务必须拆为两个串行任务：

```text
TP-E2E-3a-1：XHS Persona Relevance Cleanup
  ↓
TP-E2E-3a-1a：Category-aware Persona Label Rebuild
  ↓
TP-E2E-3a-1c：Audience Persona Group Builder
  ↓
TP-E2E-3a-2：Emergent Lane Candidate Builder
```

拆分原因：

- XHS 作者画像和历史笔记是人群/场景 context，不是需求直接证明；进入 lane discovery 前必须先做品类相关性、旧类目污染和商家号过滤。
- emergent lane candidate 需要消费清洗后的 persona、direct content/comment demand、keyword proxy、shelf proxy 和 reverse evidence，不能直接把原始画像词当 lane。
- 当前入户地垫试点已经采到 XHS 作者画像，但 `social_persona_segments.json` 仍可能混入旧类目词或泛生活场景，因此 3a-1 是 3a-2 的质量门槛。
- TP-E2E-3a-1a 解决“需求/场景/顾虑标签”重建，TP-E2E-3a-1c 进一步解决“业务可读的人群画像分组”。没有 3a-1c 时，后续只能消费属性分布和场景标签，不能生成可靠 audience lane。

主要参考：

- `unified_evidence_model_p1_design.md`
- `opportunity_vector_discovery_spec.md`
- `category_to_card_reasoning_end_to_end_implementation_guide.md` 的 E2E-1 lane 降级原则

共同前置条件：

```text
E2E-2 raw manifests exist
E2E-3 / TP-E2E-3f 至少已生成：
- evidence/evidence_pack.json
- insight/normalized_fact_matrix.json
- insight/insight_findings.json
- insight/social_persona_segments.json
```

#### TP-E2E-3a-1：XHS Persona Relevance Cleanup

目标：把 XHS 作者画像和历史笔记先清洗成“可被机会链路消费的人群/场景 context”，过滤旧类目污染、低相关历史笔记、商家/买手/官方账号，并输出可审计的 relevance report。

输入：

```text
collection/raw_data_manifest.json
collection/xhs_user_info_*.jsonl
collection/xhs_user_posted_notes_*.jsonl
insight/social_persona_segments.json
strategy/category_profile.json
strategy/trigger_keyword_plan.json
strategy/lane_taxonomy_resolved.json
evidence/evidence_pack.json
```

输出：

```text
insight/social_persona_segments_clean.json
insight/social_persona_relevance_report.json
insight/social_persona_relevance_report.md
```

清洗规则：

- 用 `category_profile.categoryName/categoryId/coreTerms/proofStandards/riskBoundaries` 和 `trigger_keyword_plan` 判定品类相关性。
- 使用 `riskBoundaries.oldCategoryForbiddenTerms`、历史试点禁用词和业务 proof terms 黑名单过滤旧类目污染，例如入户地垫中不得出现假发类目的发量、发缝、网底、试戴等画像结论。
- 用户画像只允许贡献 `audienceLaneSupport / scenarioPreference / contentExpressionPreference`，不得派生或写入 `demandStrength`。
- 历史笔记必须保留 join key：`authorUserId/userid`、`noteId`、`sourcePlatform=xhs`、raw path 或 evidence/fact ref。
- 对商家号、买手号、官方卖家号和低相关作者做显式统计，不静默删除。
- 接口没有返回的性别、年龄、主页、red_id 等字段不得编造；如果 DataAPI/XHS 返回了真实标签，只能作为分布字段记录。

清洗后 segment 最小字段：

```json
{
  "segmentId": "xhs_persona_segment_001",
  "sourcePlatform": "xhs",
  "categoryId": "201829521",
  "categoryName": "入户地垫",
  "relevanceStatus": "accepted",
  "audienceSignals": [],
  "scenarioSignals": [],
  "contentExpressionSignals": [],
  "sampleUserCount": 0,
  "sampledHistoryNoteCount": 0,
  "filteredHistoryNoteCount": 0,
  "merchantFilteredCount": 0,
  "oldCategoryLeakageTerms": [],
  "supportingUserRefs": [],
  "supportingNoteRefs": [],
  "dataGaps": []
}
```

验收指标：

| 指标 | 目标 |
|---|---|
| `personaRawAvailable` | `true` |
| `personaJoinKeyCoverageRate` | `>= 0.90` |
| `oldCategoryPersonaLeakageCount` | `= 0` |
| `categoryRelevantUserRate` | 诊断指标，必须输出 |
| `categoryRelevantHistoryNoteRate` | 诊断指标，必须输出 |
| `cleanPersonaSegmentCount` | `>= 1` 或明确 no-data gap |
| `merchantFilteredCount` | 必须输出统计 |
| `personaDemandStrengthLeakageCount` | `= 0` |

验证命令：

```bash
PYTHONDONTWRITEBYTECODE=1 content-os/.venv/bin/python -m pytest \
  tests/test_xhs_persona_relevance_cleanup.py -q

rg -n "发量|发缝|网底|试戴|demandStrength" \
  projects/entryway-mat/opportunity_tasks/e2e_201829521/insight/social_persona_segments_clean.json \
  projects/entryway-mat/opportunity_tasks/e2e_201829521/insight/social_persona_relevance_report.json
```

状态规则：

- `passed`：clean persona 产物存在，旧类目污染为 0，join key 覆盖达标，可进入 TP-E2E-3a-2。
- `partial_pass`：clean persona 可用但样本量或相关率偏低；3a-2 可运行，但 lane promotion 只能 `needs_human_review`。
- `blocked`：persona raw 缺失、manifest 不可读、旧类目污染未清理、或所有 segment 被过滤且没有 gap report。

#### TP-E2E-3a-1a：Category-aware Persona Label Rebuild

目标：从 XHS 作者历史笔记 raw 中按新品类重建 `coreNeeds / scenes / purchaseBarriers`，修复上游 persona 聚合仍使用旧类目词表导致的画像结构过薄问题。

输入：

```text
collection/raw_data_manifest.json
collection/xhs_user_posted_notes_*.jsonl
insight/social_persona_segments.json
strategy/category_profile.json
strategy/trigger_keyword_plan.json
strategy/lane_taxonomy_resolved.json
```

输出：

```text
insight/social_persona_segments_clean.json
insight/social_persona_relevance_report.json
insight/social_persona_relevance_report.md
```

核心规则：

- 使用 `strategy/category_profile.json` 的 proof standards 和 `strategy/lane_taxonomy_resolved.json` 的 lane terms 生成类目化标签。
- 重建标签只允许作为 `context`，不得进入 `demandStrength`。
- 重建前后都必须保持 `oldCategoryPersonaLeakageCount = 0`。
- 原始 `social_persona_segments.json` 不被覆盖；重建结果只写入 clean persona。

验收指标：

| 指标 | 目标 |
|---|---|
| `categoryAwareRebuildEnabled` | `true` |
| `categoryAwareRebuiltLabelCount` | `>= 1` |
| `categoryRelevantHistoryNoteRate` | 高于 3a-1 baseline，或解释 raw 弱 |
| `cleanCoreNeedsCount` / `cleanScenesCount` | 至少一个 `>= 1` |
| `oldCategoryPersonaLeakageCount` | `= 0` |
| `personaDemandStrengthLeakageCount` | `= 0` |

#### TP-E2E-3a-1c：Audience Persona Group Builder

目标：在 3a-1a 已有属性分布和类目化需求/场景/顾虑标签的基础上，生成业务可读的人群画像分组。该任务回答“是谁在这些场景里表达这些需求”，而不是只列出性别、年龄、地域和需求标签。

输入：

```text
insight/social_persona_segments_clean.json
insight/social_persona_relevance_report.json
collection/xhs_user_posted_notes_*.jsonl
collection/xhs_user_info_*.jsonl
strategy/category_profile.json
strategy/lane_taxonomy_resolved.json
```

输出：

```text
insight/audience_persona_groups.json
insight/audience_persona_groups_report.md
```

人群画像分组最小字段：

```json
{
  "groupId": "audience_persona_entryway_001",
  "label": "新家装修/玄关软装用户",
  "sourcePlatform": "xhs",
  "proofPower": "context",
  "userCount": 0,
  "historyNoteCount": 0,
  "interactionTotal": 0,
  "attributeDistribution": {
    "gender": [],
    "ageTags": [],
    "regions": []
  },
  "audienceAttributeSummary": {
    "gender": "女97%、男3%",
    "ageTags": "Age 306%、Age 333%",
    "regions": "浙江13%、北京10%",
    "summaryText": "性别：女97%、男3%；年龄：Age 306%、Age 333%；地域：浙江13%、北京10%"
  },
  "attributeCombinationDistribution": [
    {
      "label": "女 · Age 30 · 浙江",
      "attributeCombo": {"gender": "女", "ageTag": "Age 30", "region": "浙江"},
      "userCount": 0,
      "userShare": 0,
      "historyNoteCount": 0,
      "interactionTotal": 0
    }
  ],
  "dominantPersonaGroup": {
    "label": "女 · Age 30 · 浙江 · 新家装修/玄关软装用户",
    "attributeCombo": {"gender": "女", "ageTag": "Age 30", "region": "浙江"},
    "userCount": 0,
    "userShare": 0,
    "selectionRule": "top_marginal_gender_age_region",
    "proofPower": "context"
  },
  "coreNeeds": [],
  "scenes": [],
  "purchaseBarriers": [],
  "expressionStyle": [],
  "supportingUserRefs": [],
  "supportingNoteRefs": [],
  "dataGaps": []
}
```

建议初始分组策略：

- 从 `sampledUsers[].topHistoryNotes` 和 raw posted notes 中识别生活/装修语境，如 `新家装修`, `玄关软装`, `宠物家庭`, `浴室/湿区`, `老人儿童防滑`, `颜值氛围家居`。
- 每个 group 必须绑定至少一个 `coreNeeds` 或 `scenes`，并保留用户数、笔记数、互动量和 supporting note refs。
- 性别、年龄、地域既要保留完整 `attributeDistribution`，也要计算 `attributeCombinationDistribution`。
- `attributeCombinationDistribution` 记录真实 exact `性别-年龄-地域` 三元组，用于审计缺失值和组合分布。
- `dominantPersonaGroup` 必须由各维度可观测 Top 值组合加上人群语境标签组成，例如 `女 · Age 30 · 浙江 · 新家装修/玄关软装用户`。
- 当 exact 三元组里缺年龄的用户更多，但 group 的年龄边际分布存在 Top 年龄标签时，`dominantPersonaGroup` 应使用该 Top 年龄标签，而不是退化为 `年龄待补`。
- `dominantPersonaGroup` 只用于业务阅读和 audience lane 命名建议，不能单独构成机会，也不能作为 direct demand 证据。
- 如果年龄、性别或地域缺失，组合字段必须显式写 `年龄待补`、`性别待补` 或 `地域待补`，不得推断或编造。
- 没有真实 raw 字段时不得编造职业、收入、家庭结构、年龄段或性别。

验收指标：

| 指标 | 目标 |
|---|---|
| `audiencePersonaGroupCount` | `>= 1` 或明确 no-data gap |
| `personaGroupEvidenceCoverageRate` | `>= 0.90` |
| `personaGroupAttributeCoverage.gender` | 诊断输出 |
| `personaGroupAttributeCoverage.ageTags` | 诊断输出 |
| `personaGroupAttributeCoverage.regions` | 诊断输出 |
| `dominantPersonaGroupCoverageRate` | `>= 0.90` 或明确 no-data gap |
| `oldCategoryPersonaLeakageCount` | `= 0` |
| `personaGroupDemandStrengthLeakageCount` | `= 0` |

边界：

- `audience_persona_groups.json` 是 audience lane/context 输入，不是 direct demand 证据。
- 3a-1c 不修改 `lane_taxonomy_resolved.json`，不生成机会卡，不改 score。
- 3a-2 生成 emergent lane 时应优先消费 3a-1c 的人群分组，而不是直接从 raw 用户昵称推断人群。

#### TP-E2E-3a-2：Emergent Lane Candidate Builder

目标：基于清洗后的 persona、direct content/comment demand、keyword proxy、shelf proxy 和 reverse evidence，生成可审核的 emergent lane candidates。该任务只产出候选和审核建议，不自动覆盖稳定 `lane_taxonomy_resolved.json`。

输入：

```text
evidence/evidence_pack.json
insight/normalized_fact_matrix.json
insight/insight_findings.json
insight/social_persona_segments_clean.json
insight/social_persona_relevance_report.json
insight/audience_persona_groups.json
strategy/category_profile.json
strategy/trigger_keyword_plan.json
strategy/lane_taxonomy_resolved.json
```

输出：

```text
strategy/emergent_lane_candidates.json
strategy/emergent_lane_review_report.md
strategy/lane_taxonomy_merge_suggestions.json
strategy/lane_taxonomy_gap_report.md
```

候选 lane 最小字段：

```json
{
  "laneCandidateId": "emergent_lane_001",
  "laneType": "scenarioLane",
  "label": "雨雪天进门防滑吸水",
  "sourceMode": "data_driven_emergent_lane",
  "needsHumanReview": true,
  "supportingEvidenceRefs": [],
  "supportingFactRefs": [],
  "supportingFindingRefs": [],
  "supportingPersonaRefs": [],
  "proofPowerMix": {
    "direct": 0,
    "proxy": 0,
    "context": 0,
    "reverse": 0
  },
  "tfIdfTerms": [],
  "sampleStats": {
    "userCount": 0,
    "historyNoteCount": 0,
    "commentCount": 0,
    "contentCount": 0,
    "keywordCount": 0,
    "productCount": 0,
    "interactionTotal": 0
  },
  "relationToExistingLane": "new",
  "contaminationFlags": [],
  "confidence": 0.0,
  "reviewStatus": "needs_human_review"
}
```

发现策略：

- 从 direct demand rows 中抽取高 TF-IDF 的 pain/job/problem terms。
- 从 content/comment rows 中抽取场景表达和使用语境。
- 从 `social_persona_segments_clean.json` 抽取 audience、scenario 和表达偏好，但保持 context-only 边界。
- 从 keyword/shelf rows 中抽取 proxy trend 和货架承接方向。
- 从 own coverage / reverse rows 中抽取缺口和阻断。
- 对每个候选计算 `relationToExistingLane`：`new | merge | rename | reject`，避免把人工 lane 和数据 lane 变成重复表达。
- 将相近词聚成 lane candidate，并保留 source evidence refs。

验收指标：

| 指标 | 目标 |
|---|---|
| `emergentLaneCandidateCount` | `>= 1` 或明确 no-data gap |
| `emergentLaneTraceCoverageRate` | `>= 0.90` |
| `candidateEvidenceGroundingRate` | `>= 0.90` |
| `directSupportedEmergentLaneRate` | 仅作诊断，不设硬阈值 |
| `proxyOnlyEmergentLaneCount` | 明确记录 |
| `emergentLaneHumanReviewRequiredRate` | `= 1.0` for new lanes |
| `candidateWithoutEvidenceCount` | `= 0` |
| `oldCategoryLaneLeakageCount` | `= 0` |
| `dataDrivenLanePromotionRate` | 诊断指标，必须输出 |

验证命令：

```bash
PYTHONDONTWRITEBYTECODE=1 content-os/.venv/bin/python -m pytest \
  tests/test_emergent_lane_candidate_builder.py -q

rg -n "emergentLaneCandidateCount|oldCategoryLaneLeakageCount|relationToExistingLane|needsHumanReview" \
  projects/entryway-mat/opportunity_tasks/e2e_201829521/strategy/emergent_lane_candidates.json \
  projects/entryway-mat/opportunity_tasks/e2e_201829521/strategy/emergent_lane_review_report.md
```

边界：

- emergent lane 可以参与候选发现，但默认 `needsHumanReview=true`。
- 没有 direct evidence 的 emergent lane 只能是 proxy/context lane。
- TF-IDF 高不等于 validated opportunity。
- 人工审核通过后，才能通过后续 merge/promotion 任务进入稳定 `LaneTaxonomyResolved`。
- 即使 lane 被接受，机会仍必须满足 audience/scenario/problem/shelf/reverse 等证据组合要求。
- TP-E2E-3a-2 不改 score gate，不生成正式机会，不修改 business brief；这些变化必须由后续 opportunity optimizer / score gate / brief 任务消费。

### E2E-4：Runtime Cards 与 Trace 生成

目标：基于 Content OS 真实 artifacts 生成运行时业务对象卡、卡片关系图和 card source mapping。

主要参考：

- `card_reasoning_wiki_unified_evidence_integration.md`
- `card_reasoning_wiki_design_implementation.md` §2.2 Runtime Ownership Matrix

输入：

```text
evidence/evidence_pack.json
insight/normalized_fact_matrix.json
insight/insight_findings.json
opportunity/opportunity_optimization_result.json
opportunity/action_candidate_matrix.json
opportunity/action_quality_report.json
```

输出：

```text
reasoning/business_object_cards.json
reasoning/reasoning_card_graph.json
reasoning/card_source_mapping.json
reasoning/card_reasoning_quality_report.json
reasoning/card_reasoning_quality_report.md
```

验收指标：

| 指标 | 目标 |
|---|---|
| `cardTraceCoverageRate` | `>= 0.95` |
| `rawTraceCoverageRate` | `>= 0.90` |
| `wikiRuleCoverageRate` | `>= 0.90` |
| `unsupportedClaimCount` | `= 0` |
| `proxyMisuseViolationCount` | `= 0` |
| `forbiddenEdgeCount` | `= 0` |
| `knowhowAsEvidenceViolationCount` | `= 0` |

边界：

- Runtime cards 由 Content OS 生成。
- Wiki rules 只作为规则引用，不替代 evidence/fact。

### E2E-5：Content OS 导出 open_llm_wiki Project

目标：把当前 Content OS 项目快照导出成标准 open_llm_wiki 项目。

主要参考：

- `open_llm_wiki_content_os_integration_design.md`
- `TP-OLW-1`
- `TP-OLW-2`

输入：

- E2E-3 / E2E-4 产物
- P1/P2 specs
- category profile / lane taxonomy / action proof standard

输出：

```text
open_llm_wiki_project/
  purpose.md
  schema.md
  SchemaProfile.yaml
  ExpertGuidanceProfile.yaml
  EvaluationProfile.yaml
  StrategyProfile.yaml
  raw/content_os_artifacts/content_os_export_manifest.json
  raw/content_os_artifacts/**/*
```

验收指标：

| 指标 | 目标 |
|---|---|
| `artifactExportCoverageRate` | `>= 0.95` |
| `sourceRefCoverageRate` | `>= 0.95` |
| `profileGenerationPass` | `true` |
| `privacyRedactionPass` | `true` |
| `contentOsSourceRefUriPass` | `true` |

sourceRef 格式：

```text
content_os://{artifactRoot}/{relativeArtifactPath}#{jsonPointer}
```

### E2E-6：open_llm_wiki Ingest 与知识编译

目标：在 open_llm_wiki 中完成 ingest、wiki 编译、semantic units、task index 和 quality report。

主要参考：

- `open_llm_wiki_technical_report.md`
- `open_llm_wiki_content_os_integration_design.md`
- `TP-OLW-3`

输入：

- E2E-5 导出的 open_llm_wiki project

输出：

```text
open_llm_wiki_project/wiki/**/*.md
open_llm_wiki_project/.llm-wiki/semantic-units/index.json
open_llm_wiki_project/.llm-wiki/task-index.json
open_llm_wiki_project/.llm-wiki/quality-report.json
open_llm_wiki_project/wiki/quality/index.md
```

验收指标：

| 指标 | 目标 |
|---|---|
| `wikiCompilePass` | `true` |
| `qualityReportAvailable` | `true` |
| `semanticUnitCoverageRate` | `>= 0.80` |
| `taskIndexActionMatchRate` | `>= 0.90` |
| `wikiQuerySmokeTestPass` | `true` |
| `privacyRedactionPass` | `true` |

人工查询验收示例：

```text
这个品类最主要的机会是什么？
这个机会为什么成立？
哪些证据是 direct，哪些只是 proxy？
哪些动作可以做，哪些动作缺数据？
入户地垫的防滑/吸水/尺寸/门缝高度证明标准在哪里？
```

### E2E-7：open_llm_wiki 回流 Content OS 诊断

目标：读取 open_llm_wiki 输出，回流为 Content OS 的 reasoning diagnostics，而不是覆盖正式业务结果。

主要参考：

- `open_llm_wiki_content_os_integration_design.md`
- `TP-OLW-4` 到 `TP-OLW-6`

输入：

```text
open_llm_wiki_project/.llm-wiki/semantic-units/index.json
open_llm_wiki_project/.llm-wiki/task-index.json
open_llm_wiki_project/.llm-wiki/quality-report.json
open_llm_wiki_project/wiki/**/*.md
```

输出：

```text
reasoning/open_llm_wiki_import_report.json
reasoning/open_llm_wiki_task_review.json
reasoning/card_reasoning_quality_report.json
reasoning/card_reasoning_quality_report.md
reasoning/learning_patch_candidates.md
```

验收指标：

| 指标 | 目标 |
|---|---|
| `importableSemanticUnitRate` | `>= 0.80` |
| `missingSourceRefCount` | `= 0` for formal card claim |
| `unsupportedClaimCount` | `= 0` |
| `proxyMisuseViolationCount` | `= 0` |
| `knowhowAsEvidenceViolationCount` | `= 0` |
| `taskIndexActionMatchRate` | `>= 0.90` |

边界：

- 回流结果只写 diagnostic / review。
- 不直接改 `opportunity_optimization_result.json`。
- 不直接改 `action_quality_report.json`。
- 不直接改 `business_brief.html`。

### E2E-8：业务验收

目标：让业务方和数据方共同判断本轮新品类全流程是否达标。

输入：

- `business_brief.html`
- `evidence_pack_report.html`
- `evaluation/l2_business_quality_report.md`
- `reasoning/card_reasoning_quality_report.md`
- open_llm_wiki 项目查询结果

验收维度：

| 维度 | 通过标准 |
|---|---|
| 类目准确 | 无旧品类词泄露，无错误行业语义 |
| 证据可信 | direct/proxy/context/reverse/gap 区分清楚 |
| 机会质量 | 机会不是关键词堆砌，有独立需求/场景/人群/货架差异 |
| 机会多样性 | 不同机会有不同 identityKey 或明确合并原因 |
| 动作可执行 | 行动对象、依据、数据需求、验证指标、退出条件明确 |
| 卡片追溯 | 机会/动作/claim 能追到 evidence/fact/sourceRef |
| open_llm_wiki 可问 | 能回答“为什么、缺什么、怎么验证、规则在哪里” |
| 隐私安全 | 不展示 tenant/user/token/消费者个人 ID 等敏感信息 |

人工审核结论：

```text
passed
partial_pass
blocked
```

### E2E-9：差距、任务包和学习沉淀

目标：把本轮未达标项转成后续任务包，而不是散落在对话里。

输出：

```text
docs/execution/category_to_card_reasoning_e2e/<categoryId>/run-YYYYMMDD-HHMM/
  00_task_brief.md
  01_execution_process.md
  02_result_artifacts.md
  03_evaluation_report.md
  04_gap_to_target.md
  05_next_steps.md
  06_derived_task_packages.md
  artifacts_manifest.json

reasoning/learning_patch_candidates.md
reasoning/failure_case_candidates.md
```

常见 derived task：

```text
TP-CAT-gap-keyword-noise
TP-CAT-gap-lane-taxonomy-review
TP-P1-gap-demand-term-extraction
TP-P2-gap-action-specific-evidence
TP-WIKI-gap-unsupported-claim
TP-OLW-gap-task-index-action-match
```

## 6. 执行文档包要求

每次跑一个新品类，必须生成执行文档包：

```text
docs/execution/category_to_card_reasoning_e2e/
  {categoryId}-{categoryName}/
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

`artifacts_manifest.json` 最小结构：

```json
{
  "runId": "run-YYYYMMDD-HHMM",
  "categoryId": "201829521",
  "categoryName": "入户地垫",
  "status": "partial_pass",
  "startedAt": "",
  "completedAt": "",
  "contentOsArtifactRoot": "",
  "openLlmWikiProjectPath": "",
  "changedFiles": [],
  "generatedArtifacts": [],
  "metrics": {
    "inputFreshnessPass": null,
    "qualifiedOpportunityRate": null,
    "distinctOpportunityRate": null,
    "actionSpecificityRate": null,
    "cardTraceCoverageRate": null,
    "semanticUnitCoverageRate": null,
    "taskIndexActionMatchRate": null,
    "proxyMisuseViolationCount": null,
    "oldCategoryTermLeakageCount": null
  },
  "gaps": [],
  "derivedTaskPackages": []
}
```

状态枚举：

```text
planned
in_progress
passed
partial_pass
blocked
superseded
```

## 7. 人工确认点

以下步骤必须人工确认：

| 步骤 | 人工确认内容 |
|---|---|
| E2E-0 | 业务目标、自有商品边界、禁用承诺、竞品边界 |
| E2E-1 | 触发关键词、content queries、lane taxonomy、proof standard |
| E2E-2 | raw 样本是否真实、接口 gap 是否可接受 |
| E2E-3 | 机会卡和动作卡是否有业务意义 |
| E2E-4 | card trace 是否足以解释推理 |
| E2E-6 | open_llm_wiki 查询是否能回答业务问题 |
| E2E-8 | 最终业务简报是否可决策、可派工、可验收 |

## 8. 失败和降级策略

| 失败场景 | 降级策略 |
|---|---|
| DataAPI 无数据或鉴权失败 | 写 data gap，不用样例数据替代 |
| DataAPI endpoint family 与租户不匹配 | 进入 `TP-E2E-2e`，修 runner adapter 后重跑 E2E-2 |
| DataAPI 缺 `x-ca-appCodeKey/x-ca-appCode` | 标记 `dataApiHeaderAuthPresent=false`，补 runtime secret 后重跑 |
| 没有人工 lane taxonomy | 启用 data-driven emergent lane，标记 `needsHumanReview=true` |
| 只有关键词/货架 proxy | 不进入 validated opportunity |
| 缺 direct demand evidence | 输出 candidate / data gap / missingProofTask |
| 动作缺目标对象 | readiness 降为 `blocked` 或 `data_needed` |
| 动作缺动作专属依据 | 不计入 action-specific，进入 P2 gap |
| open_llm_wiki 未跑通 | 不阻塞 Content OS 正向链路，只标记 wiki compile gap |
| open_llm_wiki 回流 claim 缺 sourceRef | 不进入正式 card，只进入 review |
| 旧品类词泄露 | blocking，回到配置、模板或 overlay 修复 |
| know-how 被当 evidence | blocking，降级为 ruleApplied / proofRequirement |

## 9. 首个新品类执行建议

对 `入户地垫 / 201829521`，建议先按以下最小闭环跑：

```text
1. E2E-0：确认类目、租户配置、自有商品边界、禁用承诺。
2. E2E-1：生成 category_profile、trigger_keyword_plan、shelf_collection_plan，lane taxonomy 可先草案。
3. E2E-2：先采集 shelf/DataAPI 关键数据和内容触发关键词样本；如果该品类走 DataAPI v2 `/data/...`、`/goods/...`、`/agent/...`、`/get_*` 等接口族，先完成 `TP-E2E-2e` tool registry runner adapter。
4. E2E-3：跑 Content OS P0/P1/P2，生成 business brief 和 L2。
5. E2E-5：导出 open_llm_wiki project。
6. E2E-6：用 open_llm_wiki 查询验证“机会、动作、缺证据、规则”。
7. E2E-7：只回流 diagnostics，不改正式机会和动作。
8. E2E-8：人工验收业务简报和 wiki 查询质量。
```

第一轮不强求：

- open_llm_wiki 直接参与运行时生成机会卡。
- 自动把 wiki 规则发布为 compiled rules。
- 完全自动生成稳定 lane taxonomy。

第一轮必须达成：

- Content OS 正向链路可跑。
- 所有关键 artifact 有 lineage / sourceRef。
- 业务简报无旧品类词泄露。
- open_llm_wiki 能读懂 Content OS 导出的项目。
- 回流诊断不越权改 score/readiness。

## 10. 验收命令模板

文档静态检查：

```bash
rg -n "E2E-0|E2E-9|入户地垫|201829521|open_llm_wiki|card_source_mapping|semanticUnitCoverageRate|taskIndexActionMatchRate|oldCategoryTermLeakageCount" \
  docs/specs/category_to_card_reasoning_end_to_end_implementation_guide.md
```

Content OS 正向链路验收：

```bash
python3 skills/shared/eval/scripts/build_run_eval_report.py \
  --artifact-root <artifact-root> \
  --fixture-id <category-fixture-id>
```

关键产物检查：

```bash
test -f <artifact-root>/evidence/evidence_pack.json
test -f <artifact-root>/insight/normalized_fact_matrix.json
test -f <artifact-root>/insight/insight_findings.json
test -f <artifact-root>/opportunity/action_quality_report.json
test -f <artifact-root>/opportunity/business_brief.html
```

open_llm_wiki 导出检查：

```bash
test -f <open-llm-wiki-project>/purpose.md
test -f <open-llm-wiki-project>/schema.md
test -f <open-llm-wiki-project>/SchemaProfile.yaml
test -f <open-llm-wiki-project>/raw/content_os_artifacts/content_os_export_manifest.json
```

回流诊断检查：

```bash
test -f <artifact-root>/reasoning/open_llm_wiki_import_report.json
test -f <artifact-root>/reasoning/card_reasoning_quality_report.json
```

## 11. 不做的事

本总揽文档不要求：

- 合并 Content OS 和 open_llm_wiki 代码库。
- 让 open_llm_wiki 直接改 Content OS 正式机会或动作。
- 一次性实现所有 `TP-CAT / TP-P / TP-WIKI / TP-OLW`。
- 把行业 know-how 当作 direct evidence。
- 在没有人工确认时把 emergent lane 固化为稳定 lane taxonomy。

## 12. 下一步

建议下一步按本文创建第一个执行文档包：

```text
docs/execution/category_to_card_reasoning_e2e/201829521-入户地垫/run-YYYYMMDD-HHMM/
```

第一轮只执行：

```text
E2E-0 输入与边界确认
E2E-1 类目配置与采集计划
```

完成后停下审核，再决定是否进入 E2E-2 raw 采集和 E2E-3 Content OS 正向链路。
