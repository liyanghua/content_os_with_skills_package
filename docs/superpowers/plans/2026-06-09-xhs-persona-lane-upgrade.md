# XHS Persona Lane Upgrade Implementation Plan

> **For agentic workers:** REQUIRED: Use superpowers:subagent-driven-development (if subagents available) or superpowers:executing-plans to implement this plan. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Add a measurable XHS user-persona pipeline that turns category-relevant users and historical notes into optional `SocialPersonaSegments`, then uses those segments to improve audience lane discovery without treating persona history as verified demand.

**Architecture:** Keep responsibilities separated: `data-collection` declares and records XHS/DY raw collection; a shared content evidence protocol normalizes note content, engagement, and comments across channels while preserving `platform/channel`; a new content-fact transformer builds `insight/social_persona_segments.json`; `opportunity-vector-optimizer` consumes that optional fact file to improve `audienceLanes` and lane quality metrics; `business_brief` only renders aggregate persona/lane language. No score, GAP, action-plan status, or canvas trace is changed by persona data.

**Tech Stack:** Python 3, JSON contracts, pytest, existing Content OS skill manifests and validators.

---

## File Structure

- Create: `skills/core/social-persona-segments/SKILL.md`
  - Documents the transformer from XHS raw user data to `SocialPersonaSegments`.
- Create: `skills/core/social-persona-segments/skill_manifest.json`
  - Declares optional content-side persona aggregation skill.
- Create: `skills/core/social-persona-segments/openclaw.yaml`
  - Keeps adapter loaders aware of the new skill.
- Create: `skills/core/social-persona-segments/scripts/build_social_persona_segments.py`
  - Reads raw XHS user info and posted-note JSONL files from `collection/raw_data_manifest.json`.
  - Writes `insight/social_persona_segments.json`.
- Create: `skills/core/social-persona-segments/scripts/validate_social_persona_segments.py`
  - Validates output schema, history-note selection policy, quality counters, and proof-role guardrails.
- Create: `tests/test_social_persona_segments.py`
  - Covers Top N/time-window selection, merchant filtering, output quality counters, and no `demandStrength` usage.
- Modify: `skills/shared/schemas.md`
  - Add `ContentEvidenceProtocol` for unified XHS/DY note, engagement, and comment fields.
- Modify: `skills/core/evidence-pack/references/content_evidence_mapping.md`
  - Document XHS/DY field mapping to the unified protocol and parent-content joins.
- Modify: `skills/core/evidence-pack/scripts/build_evidence_pack.py`
  - Consume normalized protocol fields when candidates provide them, while preserving current backward-compatible candidates.
- Modify: `tests/test_evidence_pack_mapping.py`
  - Assert XHS and DY content candidates map to the same EvidencePack field shape with distinct channel labels.
- Modify: `skills/core/data-collection/templates/collection_plan.json`
  - Keep `userProfileCollection` and `userPostedNotesPolicy` as the raw collection contract.
- Modify: `skills/core/data-collection/templates/raw_data_manifest.json`
  - Keep `userProfileFiles` and `userPostedNoteFiles` as pending/available raw inputs.
- Modify: `skills/core/opportunity-vector-optimizer/scripts/build_opportunity_vector_optimizer.py`
  - Load optional `insight/social_persona_segments.json`.
  - Add persona support into `lane_evidence_matrix.json` and lane candidate quality fields.
- Modify: `skills/core/opportunity-vector-optimizer/scripts/validate_opportunity_vector_optimizer.py`
  - Validate persona-backed lane evidence when present.
- Modify: `tests/test_opportunity_vector_optimizer.py`
  - Assert persona-backed audience lanes improve lane matrix while remaining non-demand evidence.
- Modify: `skills/core/opportunity-reasoning-report/scripts/build_business_brief.py`
  - Render aggregate persona/lane language only when available; never display user IDs or raw user fields.
- Modify: `tests/test_business_brief_contract.py`
  - Assert visible report shows aggregate persona/lane summaries and no raw user identifiers.

## Task 1: Unified Content Evidence Protocol

- [ ] **Step 1: Write the failing tests**

Extend `tests/test_evidence_pack_mapping.py` with two synthetic content candidates, one XHS and one DY:

```python
def test_xhs_and_dy_content_candidates_share_normalized_protocol(tmp_path):
    artifact_root = make_artifact_root(tmp_path)
    write_content_candidates(
        artifact_root,
        [
            {
                "evidenceType": "contentEvidence",
                "platform": "xhs",
                "channel": "xiaohongshu",
                "content": {
                    "contentId": "xhs_note_1",
                    "contentType": "note",
                    "title": "通勤前快速遮发缝",
                    "desc": "出门前夹一下更自然",
                    "authorUserId": "xhs_u1",
                    "coverUrl": "https://xhs.example/cover.jpg",
                    "sourceKeyword": "刘海片",
                },
            },
            {
                "evidenceType": "contentEvidence",
                "platform": "dy",
                "channel": "douyin",
                "content": {
                    "contentId": "dy_aweme_1",
                    "contentType": "video",
                    "title": "高颅顶刘海片测评",
                    "desc": "近景看发缝",
                    "authorUserId": "dy_u1",
                    "coverUrl": "https://dy.example/cover.jpg",
                    "sourceKeyword": "刘海假发片",
                },
            },
        ],
    )

    run_evidence_pack_builder(artifact_root)

    pack = load_json(artifact_root / "evidence/evidence_pack.json")
    blocks = pack["evidenceBlocks"]
    assert {b["facts"]["platform"] for b in blocks} == {"xhs", "dy"}
    assert {b["facts"]["channel"] for b in blocks} == {"xiaohongshu", "douyin"}
    assert all("contentId" in b["facts"] for b in blocks)
    assert all("coverUrl" in b["facts"] for b in blocks)
```

Add a joinability test:

```python
def test_content_engagement_and_comments_remain_joinable_by_content_id(tmp_path):
    artifact_root = make_artifact_root_with_content_protocol(tmp_path, content_id="xhs_note_1")

    run_evidence_pack_builder(artifact_root)

    pack = load_json(artifact_root / "evidence/evidence_pack.json")
    by_type = {block["type"]: block for block in pack["evidenceBlocks"]}
    assert by_type["contentEvidence"]["facts"]["contentId"] == "xhs_note_1"
    assert by_type["engagementEvidence"]["facts"]["contentId"] == "xhs_note_1"
    assert by_type["commentEvidence"]["facts"]["contentId"] == "xhs_note_1"
    assert "demandStrength" not in by_type["engagementEvidence"]["usableFor"]
```

- [ ] **Step 2: Run tests to verify they fail**

Run:

```bash
PYTHONDONTWRITEBYTECODE=1 content-os/.venv/bin/python -m pytest tests/test_evidence_pack_mapping.py -q
```

Expected: FAIL until EvidencePack consumes normalized `ContentEvidenceProtocol`.

- [ ] **Step 3: Implement protocol mapping**

In `build_evidence_pack.py`:

- Prefer normalized `content / engagement / comments` fields when present.
- Preserve `platform` and `channel` in `facts`.
- Keep XHS/DY raw-only fields inside `rawFields` or `sourceRef`.
- Preserve existing legacy candidate mapping so current artifacts still build.
- Keep `engagementEvidence.usableFor` as `contentPotential`; never add `demandStrength`.
- Keep `commentEvidence.usableFor` as `demandStrength` only when `commentText` is present and traceable.

- [ ] **Step 4: Run tests to verify they pass**

Run:

```bash
PYTHONDONTWRITEBYTECODE=1 content-os/.venv/bin/python -m pytest tests/test_evidence_pack_mapping.py tests/test_evidence_pack_report.py -q
```

Expected: PASS.

## Task 2: Contract Tests For Social Persona Builder

- [ ] **Step 1: Write the failing tests**

Add `tests/test_social_persona_segments.py` with synthetic raw data:

```python
def test_social_persona_builder_filters_merchants_and_selects_hybrid_history_notes(tmp_path):
    artifact_root = make_artifact_root_with_xhs_raw(
        tmp_path,
        user_profiles=[
            {"userid": "u1", "gender": 1, "tags": [{"name": "Age 30"}], "brand_account_info": None, "buyer_info": None},
            {"userid": "seller1", "brand_account_info": {"conversions": []}},
        ],
        posted_notes={
            "u1": make_notes(count=30, category_relevant=12, within_days=180),
            "seller1": make_notes(count=20, category_relevant=20, within_days=180),
        },
    )

    run_builder(artifact_root)

    doc = load_json(artifact_root / "insight/social_persona_segments.json")
    assert doc["segments"]
    assert doc["segments"][0]["historyNoteSelection"]["topN"] == 20
    assert doc["segments"][0]["historyNoteSelection"]["timeWindowDays"] == 180
    assert doc["segments"][0]["quality"]["filteredMerchantCount"] == 1
    assert doc["segments"][0]["quality"]["sampledHistoryNoteCount"] <= 20
```

Add a second test:

```python
def test_social_persona_segments_are_not_demand_strength_evidence(tmp_path):
    artifact_root = make_artifact_root_with_xhs_raw(tmp_path)

    run_builder(artifact_root)

    doc = load_json(artifact_root / "insight/social_persona_segments.json")
    assert "demandStrength" not in json.dumps(doc, ensure_ascii=False)
    assert "audienceLaneSupport" in json.dumps(doc, ensure_ascii=False)
```

- [ ] **Step 2: Run tests to verify they fail**

Run:

```bash
PYTHONDONTWRITEBYTECODE=1 content-os/.venv/bin/python -m pytest tests/test_social_persona_segments.py -q
```

Expected: FAIL because `build_social_persona_segments.py` does not exist.

- [ ] **Step 3: Implement minimal builder**

Implement `build_social_persona_segments.py` with:

- JSONL loader for `userProfileFiles` and `userPostedNoteFiles`.
- Merchant filter using `brand_account_info`, `buyer_info`, `red_official_verified`, and configured `excludeAccountTypes`.
- Hybrid note selection:
  - Include notes within `timeWindowDays` first.
  - Score by category keyword hits in title/desc/tags, then engagement.
  - Cap to `topN`.
  - If selected notes are fewer than `minNotesForPersona`, backfill recent high-engagement notes.
- Deterministic aggregation:
  - Gender ratio, age range, region distribution.
  - Core needs and scenes from lane keyword matches.
  - Purchase barriers from configured pain keywords and note/comment text.
  - Quality counters and `dataGaps`.
- Output `insight/social_persona_segments.json`.

- [ ] **Step 4: Run tests to verify they pass**

Run:

```bash
PYTHONDONTWRITEBYTECODE=1 content-os/.venv/bin/python -m pytest tests/test_social_persona_segments.py -q
```

Expected: PASS.

## Task 3: Social Persona Skill Metadata

- [ ] **Step 1: Write the failing manifest test**

Extend `tests/test_data_collection_optional_runtime_contract.py` or add a new test:

```python
def test_social_persona_skill_manifest_declares_optional_contract():
    manifest = load_json(ROOT / "skills/core/social-persona-segments/skill_manifest.json")
    assert manifest["skillId"] == "social-persona-segments"
    assert any(item["contract"] == "SocialPersonaSegments" for item in manifest["produces"])
```

- [ ] **Step 2: Run test to verify it fails**

Run:

```bash
PYTHONDONTWRITEBYTECODE=1 content-os/.venv/bin/python -m pytest tests/test_data_collection_optional_runtime_contract.py -q
```

Expected: FAIL until metadata files exist.

- [ ] **Step 3: Add metadata**

Create `SKILL.md`, `skill_manifest.json`, and `openclaw.yaml`. Document:

- Inputs: `collection/raw_data_manifest.json`, XHS raw user info JSONL, XHS raw posted notes JSONL, category/lane keywords.
- Output: `insight/social_persona_segments.json`.
- Guardrails: aggregate personas only, no score changes, no demandStrength proof, no visible raw user IDs in business reports.

- [ ] **Step 4: Run manifest and loader checks**

Run:

```bash
python3 skills/adapters/validate_skill_manifests.py
python3 skills/adapters/hermes_loader.py --check
python3 skills/adapters/openclaw_loader.py --check
```

Expected: all pass.

## Task 4: Lane Matrix Persona Support

- [ ] **Step 1: Write the failing optimizer test**

Update `tests/test_opportunity_vector_optimizer.py`:

```python
def test_optimizer_uses_social_persona_segments_for_audience_lanes(tmp_path):
    artifact_root = make_vector_optimizer_fixture(tmp_path)
    write_social_persona_segments(
        artifact_root,
        core_needs=["发量焦虑", "自然无痕"],
        scenes=["通勤快速出门", "职场近景不穿帮"],
    )

    run_optimizer(artifact_root)

    matrix = load_json(artifact_root / "insight/lane_evidence_matrix.json")
    assert matrix["quality"]["socialPersonaSegmentCount"] == 1
    assert "发量焦虑" in json.dumps(matrix, ensure_ascii=False)
    assert "通勤快速出门" in json.dumps(matrix, ensure_ascii=False)
    assert "demandStrength" not in json.dumps(matrix.get("personaEvidence", {}), ensure_ascii=False)
```

- [ ] **Step 2: Run test to verify it fails**

Run:

```bash
PYTHONDONTWRITEBYTECODE=1 content-os/.venv/bin/python -m pytest tests/test_opportunity_vector_optimizer.py::test_optimizer_uses_social_persona_segments_for_audience_lanes -q
```

Expected: FAIL because optimizer does not attach persona support.

- [ ] **Step 3: Implement persona support in optimizer**

In `build_opportunity_vector_optimizer.py`:

- Load optional `insight/social_persona_segments.json`.
- Add `personaEvidence` or equivalent to `lane_evidence_matrix.json`.
- Map `coreNeeds` to `audienceLanes` and `hairTypeLanes` only when terms match lane taxonomy.
- Map `scenes` to `scenarioLanes` only when terms match taxonomy.
- Mark support role as `audienceLaneSupport` / `scenarioPreference`, never `demandStrength`.
- Increase quality metrics:
  - `socialPersonaSegmentCount`
  - `personaBackedAudienceLaneCount`
  - `personaBackedScenarioLaneCount`
  - `personaDataGapCount`

- [ ] **Step 4: Run optimizer tests**

Run:

```bash
PYTHONDONTWRITEBYTECODE=1 content-os/.venv/bin/python -m pytest tests/test_opportunity_vector_optimizer.py -q
```

Expected: PASS.

## Task 5: Business Brief Persona/Lane Expression

- [ ] **Step 1: Write the failing brief test**

Update `tests/test_business_brief_contract.py`:

```python
def test_business_brief_shows_aggregate_persona_lanes_without_raw_user_ids(tmp_path):
    artifact_root = copy_g1_fixture(tmp_path)
    write_social_persona_segments(artifact_root)
    run_full_brief_chain(artifact_root)

    html = (artifact_root / "opportunity/business_brief.html").read_text(encoding="utf-8")
    assert "人群画像" in html or "人群赛道" in html
    assert "发量焦虑" in html
    assert "通勤快速出门" in html
    assert "userid" not in html
    assert "red_id" not in html
    assert "nickname" not in html
```

- [ ] **Step 2: Run test to verify it fails**

Run:

```bash
PYTHONDONTWRITEBYTECODE=1 content-os/.venv/bin/python -m pytest tests/test_business_brief_contract.py::test_business_brief_shows_aggregate_persona_lanes_without_raw_user_ids -q
```

Expected: FAIL until brief consumes optimizer persona lane summary.

- [ ] **Step 3: Implement minimal rendering**

In `build_business_brief.py`:

- Read `laneSummary` and persona-backed lane summaries from optimization outputs.
- Show only aggregate `人群 / 场景 / 发性或问题 / 工艺 / 风格 / 缺失 lane`.
- Hide all raw XHS identifiers and raw user fields.
- If persona segments are missing or low-confidence, show `待补人群画像` instead of inventing audience detail.

- [ ] **Step 4: Run brief tests**

Run:

```bash
PYTHONDONTWRITEBYTECODE=1 content-os/.venv/bin/python -m pytest tests/test_business_brief_contract.py tests/test_reasoning_canvas_clickable_report.py -q
```

Expected: PASS.

## Task 6: End-To-End Evaluation

- [ ] **Step 1: Add quality report assertions**

Extend optimizer/evaluation tests to assert:

- `personaBackedAudienceLaneCount`
- `personaBackedScenarioLaneCount`
- `validatedLaneCoverageRate`
- `proxyOnlyCandidateCount`
- `duplicateByLaneOverlapRate`

- [ ] **Step 2: Run full relevant regression**

Run:

```bash
PYTHONDONTWRITEBYTECODE=1 content-os/.venv/bin/python -m pytest \
  tests/test_social_persona_segments.py \
  tests/test_data_collection_optional_runtime_contract.py \
  tests/test_evidence_pack_mapping.py \
  tests/test_opportunity_vector_optimizer.py \
  tests/test_business_brief_contract.py \
  tests/test_reasoning_canvas_clickable_report.py -q

python3 skills/adapters/validate_skill_manifests.py
python3 skills/adapters/hermes_loader.py --check
python3 skills/adapters/openclaw_loader.py --check
```

Expected: all pass.

## Evaluation Criteria

Each implementation increment should be measurable:

- 人群清晰度：正式机会是否出现来自聚合画像的 audience lane，而不是泛化“女性用户”。
- 场景真实性：通勤、职场、旅行拍照、婚礼等场景是否只有在画像/评论/内容证据命中后出现。
- 需求证明边界：历史笔记是否只作为 persona/lane support，不进入 demandStrength。
- 重复机会降低：同一 demand cluster 下没有独立 audience/scenario/craft/style 差异的候选是否被合并。
- 反向证据可见：自有已覆盖、proxy-only、缺用户画像是否能进入 optimizer quality 和业务简报分组解释。
- 可迁移性：没有 XHS 用户画像 raw 时，全链路仍可运行，并显示 data gap 而不是编造人群画像。
