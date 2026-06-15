# TP-E2E-3f-d Task Brief

Task: `TP-E2E-3f-d：Clean Persona Consumption Rewire`

## Goal

修复画像清洗产物没有完全替换旧 persona 输入的问题，确保 EvidencePack、normalized fact matrix、insight findings 和 optimizer 不再消费 `insight/social_persona_segments.json` 中的旧类目画像语义。

## Scope

- `build_evidence_pack.py` 在 `--artifact-root` 模式下优先读取 `insight/social_persona_segments_clean.json`。
- persona evidence 的 `sourceRef.rawPath` 使用实际输入路径。
- `personaIngest.sourceRef` 记录实际画像输入路径。
- 重建 entryway 项目的 EvidencePack、normalized fact matrix 和 optimizer/findings。

## Acceptance

- 当 clean 与旧 persona 同时存在时，EvidencePack 选择 clean 文件。
- `evidence_pack.json / normalized_fact_matrix.json / insight_findings.json / opportunity_optimization_result.json` 不再出现旧假发画像词：`发量 / 发缝 / 高颅顶 / 怕厚重 / 担心不自然 / 旅行拍照`。
- 画像仍保留为 `context`，不进入 direct demand。
