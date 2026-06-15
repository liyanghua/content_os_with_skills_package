# 04 Gap To Target

## Summary

TP-P1-4 本轮验收通过，没有阻塞 TP-P1-5 的差距。

但当前 `insight_findings.json` 仍是第一版机器洞察，距离长期目标还有几个可迭代缺口。

## Gaps

### gap-demand-term-cleaning

- Blocking: false for TP-P1-4, recommended before TP-P1-5 scoring use
- Current: `demandConcentrations[0].summary` 抽出了 `流泪、黑脸、捂脸、泪奔、黄脸祈祷` 等表情/语气 token，不能代表真实业务需求。
- Target: demand concentration 必须优先输出痛点/任务/需求词，例如 `怕假发感、厚重、不自然、色差、遮白发、高颅顶、发缝、轻薄、购买入口`；表情、语气词、泛化停用词必须过滤或降权。
- Acceptance: WIG 的 `demandConcentrations[0].summary` 不出现表情/语气词，并至少出现 3 个业务需求词；对应 finding 输出 `filteredNoiseTerms[]` 与 `businessDemandTerms[]`。
- Impact: 如果不处理，TP-P1-5 的 `demandCluster + painJob` 可能被噪声词牵引，影响机会主题、identity key 和去重判断。

### gap-insight-findings-ranking-depth

- Blocking: false
- Current: finding 排序使用可解释的简单强度：proofPower + supportCount + channel diversity + confidence。
- Target: 对需求、场景、购买顾虑和负向表达进一步引入 TF-IDF、命中笔记数、命中用户数、互动权重和负向率。
- Impact: 不阻塞 TP-P1-5，但会影响后续机会多样性和机会优先级精度。

### gap-persona-structured-distribution

- Blocking: false
- Current: persona sample stats 已透传 `sampleUserCount / sampledHistoryNoteCount / genderRatio`，synthetic 测试覆盖 `audienceProfileDistribution`。
- Target: 真实 `social_persona_segments.json` 后续需要稳定输出 `tfIdfScore / audienceProfileDistribution / negativeExpressionStats`，由 normalized matrix 透传并被 findings 消费。
- Impact: 不阻塞当前链路；会影响“人群画像分布”对机会卡的解释力。

### gap-findings-not-consumed-by-discovery

- Blocking: false for TP-P1-4, true for TP-P1-5 completion
- Current: `insight_findings.json` 已生成，但当前 optimizer 的 candidate generation 还没有消费它。
- Target: TP-P1-5 中 lane-first discovery 应使用 `insight_findings + normalized_fact_matrix + lane_evidence_matrix` 生成候选，而不是只基于旧 candidate cards / tagged evidence。
- Impact: 这是下一 TP 的主要工作，不属于本轮范围。

### gap-finding-report-human-readable

- Blocking: false
- Current: 本轮只生成 JSON，没有单独 HTML/MD finding report。
- Target: 后续可以给 Evidence Explorer 或 evaluation report 增加 findings 视图，帮助人工审核洞察来源。
- Impact: 不阻塞计算链路。

## Risks

- 当前负向表达词表是规则型，能覆盖 WIG 主要顾虑，但对新品类需要持续扩展。
- shelf/competitor finding 暂时是聚合摘要，未拆到详情页 9 图证明顺序。
- `factPayload` 会增加 normalized matrix 文件体积；当前 WIG 可接受，后续大规模项目需要关注 artifact size。

## Blocking Decision

本轮无 blocking gap。可以进入 TP-P1-5，但 TP-P1-5 必须明确消费 `insight_findings.json`，否则 P1 的“事实归一 → 机器洞察 → 赛道驱动发现”链路仍未闭合。
