from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
PYTHON = sys.executable
BUILDER = ROOT / "skills/core/social-persona-segments/scripts/build_xhs_persona_relevance_cleanup.py"
VALIDATOR = ROOT / "skills/core/social-persona-segments/scripts/validate_xhs_persona_relevance_cleanup.py"


def write_json(path: Path, payload: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def write_jsonl(path: Path, rows: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")


def make_artifact_root(tmp_path: Path) -> Path:
    artifact_root = tmp_path / "entryway_persona_cleanup"
    write_json(
        artifact_root / "collection/raw_data_manifest.json",
        {
            "schemaVersion": "2.0",
            "taskId": "entryway_persona_cleanup",
            "sources": [
                {
                    "datasetId": "xhs_persona_tikhub",
                    "platform": "xhs",
                    "userProfileFiles": [
                        {"fileName": "xhs_user_info.jsonl", "status": "available", "recordCount": 2, "idKey": "userid"}
                    ],
                    "userPostedNoteFiles": [
                        {"fileName": "xhs_user_posted_notes.jsonl", "status": "available", "recordCount": 4, "joinKey": "userid"}
                    ],
                    "userProfileExecutionSummary": {
                        "status": "available",
                        "selectedAuthorCount": 2,
                        "userInfoSuccessCount": 2,
                        "postedNotesSuccessCount": 2,
                        "filteredAccountCount": 1,
                    },
                }
            ],
        },
    )
    write_json(
        artifact_root / "strategy/category_profile.json",
        {
            "schemaVersion": "0.1.0",
            "category": {"categoryName": "入户地垫", "categoryId": "201829521", "industryId": "home_decor"},
            "keywordSeeds": ["入户地垫", "玄关地垫", "防滑地垫", "吸水地垫"],
            "proofStandards": [{"label": "防滑"}, {"label": "吸水"}, {"label": "刮泥/除尘"}],
            "riskBoundaries": {"oldCategoryForbiddenTerms": ["刘海", "假发", "高颅顶", "遮白发"]},
        },
    )
    write_json(
        artifact_root / "strategy/trigger_keyword_plan.json",
        {
            "mustCollectKeywords": ["入户地垫", "防滑地垫"],
            "rankedKeywords": [
                {"keyword": "玄关地垫"},
                {"keyword": "吸水地垫"},
            ],
            "excludedKeywords": [{"keyword": "假发"}],
        },
    )
    write_json(
        artifact_root / "strategy/lane_taxonomy_resolved.json",
        {
            "audienceLanes": [
                {"label": "家用入户/玄关人群", "terms": ["家用", "入户", "玄关"]},
            ],
            "scenarioLanes": [
                {"label": "雨雪湿鞋吸水场景", "terms": ["雨天", "湿鞋", "吸水"]},
            ],
        },
    )
    write_json(
        artifact_root / "evidence/evidence_pack.json",
        {"schemaVersion": "0.1.0", "evidence": []},
    )
    write_json(
        artifact_root / "insight/social_persona_segments.json",
        {
            "schemaVersion": "0.1.0",
            "taskId": "entryway_persona_cleanup",
            "sourcePlatform": "xhs",
            "segments": [
                {
                    "personaId": "persona_xhs_category_relevant_users",
                    "name": "XHS 品类相关用户画像",
                    "coreNeeds": ["发量焦虑", "玄关防滑"],
                    "scenes": ["旅行拍照", "雨天进门"],
                    "purchaseBarriers": ["怕厚重", "担心滑倒"],
                    "keywords": ["入户地垫", "高颅顶"],
                    "dimensionDistributions": {
                        "coreNeeds": [
                            {
                                "label": "发量焦虑",
                                "terms": ["发量焦虑", "高颅顶", "发缝"],
                                "userCount": 1,
                                "noteCount": 1,
                                "tfIdfScore": 8.0,
                                "sampleNoteIds": ["old_note"],
                            },
                            {
                                "label": "玄关防滑",
                                "terms": ["玄关", "防滑", "入户地垫"],
                                "userCount": 2,
                                "noteCount": 3,
                                "tfIdfScore": 12.0,
                                "sampleNoteIds": ["mat_note_1", "mat_note_2"],
                            },
                        ],
                        "scenes": [
                            {
                                "label": "雨天进门",
                                "terms": ["雨天", "湿鞋", "吸水"],
                                "userCount": 2,
                                "noteCount": 3,
                                "tfIdfScore": 11.0,
                                "sampleNoteIds": ["mat_note_1"],
                            }
                        ],
                        "purchaseBarriers": [
                            {
                                "label": "担心滑倒",
                                "terms": ["滑倒", "防滑"],
                                "userCount": 1,
                                "noteCount": 1,
                                "tfIdfScore": 5.0,
                                "sampleNoteIds": ["mat_note_3"],
                            },
                            {
                                "label": "怕厚重",
                                "terms": ["厚重"],
                                "userCount": 1,
                                "noteCount": 1,
                                "tfIdfScore": 4.0,
                                "sampleNoteIds": ["offtopic_note"],
                            },
                        ],
                    },
                    "quality": {
                        "sampleUserCount": 2,
                        "sampledHistoryNoteCount": 4,
                        "filteredMerchantCount": 1,
                    },
                    "evidenceRoles": ["audienceLaneSupport", "scenarioPreference", "contentExpressionPreference"],
                    "sampledUsers": [
                        {"userId": "u1", "historyNoteCount": 2},
                        {"userId": "u2", "historyNoteCount": 2},
                    ],
                    "sourceRefs": ["collection/raw_data_manifest.json#xhs_user_profile"],
                    "confidence": "medium",
                }
            ],
            "quality": {
                "sampleUserCount": 2,
                "sampledHistoryNoteCount": 4,
                "filteredMerchantCount": 1,
            },
        },
    )
    return artifact_root


def add_raw_posted_notes_for_rebuild(artifact_root: Path) -> None:
    collection = artifact_root / "collection"
    write_jsonl(
        collection / "xhs_user_info.jsonl",
        [
            {"userid": "u1", "nickname": "装修用户", "gender": "女", "ip_location": "浙江"},
            {"userid": "u2", "nickname": "家居用户", "gender": "女", "ip_location": "上海"},
        ],
    )
    write_jsonl(
        collection / "xhs_user_posted_notes.jsonl",
        [
            {
                "userid": "u1",
                "notes": [
                    {
                        "id": "mat_note_1",
                        "display_title": "雨天进门终于不滑了",
                        "desc": "入户门地垫吸水防滑，湿鞋进门也不怕滑倒，玄关看起来也整洁。",
                        "likes": 30,
                        "collected_count": 4,
                        "comments_count": 2,
                    },
                    {
                        "id": "mat_note_2",
                        "display_title": "门口地垫不卡门",
                        "desc": "玄关地垫厚度刚好，开门不卡门，刮泥耐脏好清洗。",
                        "likes": 16,
                    },
                ],
            },
            {
                "userid": "u2",
                "notes": [
                    {
                        "id": "mat_note_3",
                        "display_title": "宠物家庭也能用的入户地垫",
                        "desc": "小狗回家脚底有泥，门口地垫刮泥耐脏，图案可爱有氛围感。",
                        "likes": 12,
                    },
                    {
                        "id": "old_note",
                        "display_title": "高颅顶刘海片",
                        "desc": "假发刘海遮白发，不应该进入入户地垫画像。",
                        "likes": 99,
                    },
                ],
            },
        ],
    )


def run_builder(artifact_root: Path, *, rebuild_category_labels: bool = False) -> None:
    cmd = [PYTHON, str(BUILDER), "--artifact-root", str(artifact_root)]
    if rebuild_category_labels:
        cmd.append("--rebuild-category-labels")
    result = subprocess.run(
        cmd,
        cwd=ROOT,
        text=True,
        capture_output=True,
        check=False,
    )
    assert result.returncode == 0, result.stdout + result.stderr


def load(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def test_xhs_persona_cleanup_filters_old_category_terms_and_preserves_context_boundary(tmp_path: Path) -> None:
    artifact_root = make_artifact_root(tmp_path)

    run_builder(artifact_root)

    clean = load(artifact_root / "insight/social_persona_segments_clean.json")
    report = load(artifact_root / "insight/social_persona_relevance_report.json")
    segment_payload = json.dumps(clean["segments"], ensure_ascii=False)

    assert clean["schemaVersion"] == "0.1.0"
    assert clean["sourcePlatform"] == "xhs"
    assert clean["quality"]["oldCategoryPersonaLeakageCount"] == 0
    assert clean["quality"]["personaDemandStrengthLeakageCount"] == 0
    assert clean["quality"]["personaJoinKeyCoverageRate"] >= 0.9
    assert clean["segments"][0]["relevanceStatus"] == "accepted"
    assert clean["segments"][0]["coreNeeds"] == ["玄关防滑"]
    assert clean["segments"][0]["scenes"] == ["雨天进门"]
    assert clean["segments"][0]["purchaseBarriers"] == ["担心滑倒"]
    assert "demandStrength" not in segment_payload
    for forbidden in ["发量焦虑", "高颅顶", "发缝", "假发", "旅行拍照"]:
        assert forbidden not in segment_payload

    assert report["metrics"]["personaRawAvailable"] is True
    assert report["metrics"]["merchantFilteredCount"] == 1
    assert report["metrics"]["oldCategoryPersonaLeakageCount"] == 0
    assert report["filteredItems"]
    assert report["filteredItems"][0]["reason"] in {"old_category_leakage", "low_category_relevance"}

    validator = subprocess.run(
        [PYTHON, str(VALIDATOR), "--artifact-root", str(artifact_root)],
        cwd=ROOT,
        text=True,
        capture_output=True,
        check=False,
    )
    assert validator.returncode == 0, validator.stdout + validator.stderr


def test_xhs_persona_cleanup_rebuilds_category_aware_labels_from_posted_notes(tmp_path: Path) -> None:
    artifact_root = make_artifact_root(tmp_path)
    add_raw_posted_notes_for_rebuild(artifact_root)

    run_builder(artifact_root, rebuild_category_labels=True)

    clean = load(artifact_root / "insight/social_persona_segments_clean.json")
    report = load(artifact_root / "insight/social_persona_relevance_report.json")
    segment = clean["segments"][0]
    segment_payload = json.dumps(segment, ensure_ascii=False)

    assert report["status"] == "passed"
    assert report["metrics"]["categoryAwareRebuildEnabled"] is True
    assert report["metrics"]["rawPostedNoteCount"] == 4
    assert report["metrics"]["categoryAwareRebuiltLabelCount"] >= 4
    assert report["metrics"]["categoryRelevantHistoryNoteRate"] > 0.5
    assert segment["categoryAwareRebuild"]["enabled"] is True
    assert "防滑安全问题" in segment["coreNeeds"]
    assert "雨雪湿鞋吸水场景" in segment["scenes"]
    assert "门缝高度/不卡门问题" in segment["purchaseBarriers"]
    assert "mat_note_1" in segment["supportingNoteRefs"]
    assert "mat_note_2" in segment["supportingNoteRefs"]
    assert "old_note" not in segment["supportingNoteRefs"]
    for forbidden in ["高颅顶", "刘海", "假发", "遮白发"]:
        assert forbidden not in segment_payload

    validator = subprocess.run(
        [PYTHON, str(VALIDATOR), "--artifact-root", str(artifact_root)],
        cwd=ROOT,
        text=True,
        capture_output=True,
        check=False,
    )
    assert validator.returncode == 0, validator.stdout + validator.stderr
