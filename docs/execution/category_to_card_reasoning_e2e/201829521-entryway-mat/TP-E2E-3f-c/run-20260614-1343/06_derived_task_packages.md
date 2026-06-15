# Derived Task Packages

## TP-E2E-3g：Category-aware Business Brief Validator

Priority: `P0 blocking for category E2E acceptance`

Source: `TP-E2E-3f-c`

Problem:

- Current brief validator still requires wig-specific proof tasks.
- Entryway-mat should validate against防滑、吸水、刮泥、尺寸、门缝高度、清洁、材质耐用等 proof standards.

Acceptance:

- `validate_business_brief.py` passes for entryway-mat when the report is category-correct.
- Old category term leakage in JSON/MD/HTML is a blocking issue.

## TP-E2E-3h：Direct P1/P2 Opportunity Brief Rendering

Priority: `P0 for readable new-category brief`

Source: `TP-E2E-3f-c`

Problem:

- Brief still references missing legacy reasoning/action artifacts.
- Opportunity framework/detail remains thin despite optimizer and action quality artifacts being available.

Acceptance:

- Brief renders opportunity details from `opportunity_optimization_result.json`, `action_candidate_matrix.json`, and `action_quality_report.json`.
- Missing legacy refs no longer fail new-category brief validation.

## TP-E2E-3i：Action-specific Evidence Tightening

Priority: `P1`

Source: `TP-E2E-3f-c`

Problem:

- `actionSpecificityRate = 0.3333`
- `actionEvidenceOverlapRate = 0.6667`

Acceptance:

- `actionSpecificityRate >= 0.70`
- `actionEvidenceOverlapRate` decreases from current baseline.
- Each action card separates opportunity evidence from action-specific evidence.

## TP-E2E-3f-d：Raw JSONL Writer Audit

Priority: `P2`

Source: `TP-E2E-3f-c`

Problem:

- Historical note raw contained JSON objects split across physical lines.
- Builder is now tolerant, but collector/raw writer should be audited so future files remain strict JSONL.

Acceptance:

- Collector tests cover note descriptions with raw physical newline characters.
- Written JSONL has one parseable JSON object per physical line.
