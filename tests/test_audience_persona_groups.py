from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
PYTHON = sys.executable
BUILDER = ROOT / "skills/core/social-persona-segments/scripts/build_audience_persona_groups.py"
VALIDATOR = ROOT / "skills/core/social-persona-segments/scripts/validate_audience_persona_groups.py"


def write_json(path: Path, payload: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def write_jsonl(path: Path, rows: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")


def make_artifact_root(tmp_path: Path) -> Path:
    artifact_root = tmp_path / "entryway_audience_persona_groups"
    write_json(
        artifact_root / "collection/raw_data_manifest.json",
        {
            "schemaVersion": "2.0",
            "taskId": "entryway_audience_persona_groups",
            "sources": [
                {
                    "datasetId": "xhs_persona_tikhub",
                    "platform": "xhs",
                    "outputRoot": str(artifact_root / "collection"),
                    "userProfileFiles": [
                        {"fileName": "xhs_user_info.jsonl", "status": "available", "recordCount": 3, "idKey": "userid"}
                    ],
                    "userPostedNoteFiles": [
                        {"fileName": "xhs_user_posted_notes.jsonl", "status": "available", "recordCount": 5, "joinKey": "userid"}
                    ],
                    "userProfileExecutionSummary": {
                        "status": "available",
                        "selectedAuthorCount": 3,
                        "userInfoSuccessCount": 3,
                        "postedNotesSuccessCount": 3,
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
            "riskBoundaries": {"oldCategoryForbiddenTerms": ["假发", "高颅顶", "遮白发", "发缝"]},
        },
    )
    write_json(
        artifact_root / "strategy/lane_taxonomy_resolved.json",
        {
            "audienceLanes": [{"label": "家用入户/玄关人群", "terms": ["家用", "入户", "玄关"]}],
            "scenarioLanes": [{"label": "雨雪湿鞋吸水场景", "terms": ["雨天", "湿鞋", "吸水"]}],
        },
    )
    write_json(
        artifact_root / "insight/social_persona_segments_clean.json",
        {
            "schemaVersion": "0.1.0",
            "taskId": "entryway_audience_persona_groups",
            "sourcePlatform": "xhs",
            "category": {"categoryName": "入户地垫", "categoryId": "201829521"},
            "segments": [
                {
                    "segmentId": "persona_xhs_category_relevant_users",
                    "sourcePlatform": "xhs",
                    "coreNeeds": ["门缝高度/不卡门问题", "吸水防湿问题", "防滑安全问题", "刮泥除尘问题"],
                    "scenes": ["入户门/玄关进门场景", "雨雪湿鞋吸水场景"],
                    "purchaseBarriers": ["担心滑倒/移位", "担心吸水不够/湿鞋进门"],
                    "dimensionDistributions": {
                        "coreNeeds": [
                            {"label": "门缝高度/不卡门问题", "terms": ["门缝", "厚度", "不卡门"], "sampleNoteIds": ["note_home_1"]},
                            {"label": "刮泥除尘问题", "terms": ["刮泥", "泥", "耐脏"], "sampleNoteIds": ["note_pet_1"]},
                        ],
                        "scenes": [
                            {"label": "入户门/玄关进门场景", "terms": ["玄关", "入户", "门口"], "sampleNoteIds": ["note_home_1"]},
                            {"label": "雨雪湿鞋吸水场景", "terms": ["雨天", "湿鞋", "吸水"], "sampleNoteIds": ["note_wet_1"]},
                        ],
                        "purchaseBarriers": [
                            {"label": "担心滑倒/移位", "terms": ["防滑", "滑倒", "移位"], "sampleNoteIds": ["note_wet_1"]},
                        ],
                    },
                    "attributeDistributions": {
                        "gender": [{"label": "女", "userCount": 2, "userShare": 0.6667}],
                        "ageTags": [{"label": "Age 33", "userCount": 1, "userShare": 0.3333}],
                        "regions": [{"label": "浙江", "userCount": 1, "userShare": 0.3333}],
                    },
                    "sampledUsers": [
                        {"userId": "u_home", "historyNoteCount": 2},
                        {"userId": "u_pet", "historyNoteCount": 1},
                        {"userId": "u_wet", "historyNoteCount": 1},
                    ],
                    "supportingNoteRefs": ["note_home_1", "note_pet_1", "note_wet_1"],
                    "quality": {"sampleUserCount": 3, "categoryRelevantDistributionNoteCount": 3},
                }
            ],
            "quality": {
                "oldCategoryPersonaLeakageCount": 0,
                "personaDemandStrengthLeakageCount": 0,
                "categoryRelevantHistoryNoteRate": 1.0,
            },
        },
    )
    write_json(
        artifact_root / "insight/social_persona_relevance_report.json",
        {
            "schemaVersion": "0.1.0",
            "status": "passed",
            "metrics": {
                "personaRawAvailable": True,
                "personaJoinKeyCoverageRate": 1.0,
                "oldCategoryPersonaLeakageCount": 0,
                "personaDemandStrengthLeakageCount": 0,
            },
            "rules": {"oldCategoryTermsUsed": ["假发", "高颅顶", "遮白发", "发缝"]},
        },
    )
    write_jsonl(
        artifact_root / "collection/xhs_user_info.jsonl",
        [
            {"userid": "u_home", "nickname": "新家装修用户", "gender": "女", "ip_location": "浙江", "tags": [{"name": "Age 33"}]},
            {"userid": "u_pet", "nickname": "宠物家庭用户", "gender": "女", "ip_location": "上海"},
            {"userid": "u_wet", "nickname": "湿区防滑用户", "gender": "男", "ip_location": "江苏"},
        ],
    )
    write_jsonl(
        artifact_root / "collection/xhs_user_posted_notes.jsonl",
        [
            {
                "userid": "u_home",
                "notes": [
                    {
                        "id": "note_home_1",
                        "display_title": "新家玄关终于严丝合缝",
                        "desc": "入户地垫薄一点不卡门，玄关软装也更有氛围感。",
                        "likes": 30,
                        "collected_count": 4,
                        "comments_count": 2,
                    },
                    {
                        "id": "note_old_1",
                        "display_title": "高颅顶假发片",
                        "desc": "旧类目词不能进入人群画像。",
                        "likes": 99,
                    },
                ],
            },
            {
                "id": "note_pet_1",
                "user": {"userid": "u_pet", "nickname": "宠物家庭用户"},
                "display_title": "小狗回家脚底全是泥",
                "desc": "宠物家庭门口地垫需要刮泥耐脏，入户更好清洁。",
                "likes": 16,
                "comments_count": 3,
            },
            {
                "id": "note_wet_1",
                "user": {"userid": "u_wet", "nickname": "湿区防滑用户"},
                "display_title": "浴室门口也要吸水防滑",
                "desc": "雨天湿鞋和浴室湿区都怕滑倒，吸水防滑地垫更安心。",
                "likes": 12,
            },
        ],
    )
    return artifact_root


def load_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def append_jsonl(path: Path, rows: list[dict]) -> None:
    with path.open("a", encoding="utf-8") as handle:
        for row in rows:
            handle.write(json.dumps(row, ensure_ascii=False) + "\n")


def run_builder(artifact_root: Path) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [PYTHON, str(BUILDER), "--artifact-root", str(artifact_root)],
        cwd=ROOT,
        text=True,
        capture_output=True,
        check=False,
    )


def test_audience_persona_groups_are_built_from_clean_persona_and_xhs_history_notes(tmp_path: Path) -> None:
    artifact_root = make_artifact_root(tmp_path)

    result = run_builder(artifact_root)

    assert result.returncode == 0, result.stdout + result.stderr
    groups_doc = load_json(artifact_root / "insight/audience_persona_groups.json")
    report_text = (artifact_root / "insight/audience_persona_groups_report.md").read_text(encoding="utf-8")
    groups = groups_doc["groups"]
    labels = {group["label"] for group in groups}
    payload = json.dumps(groups_doc, ensure_ascii=False)

    assert groups_doc["schemaVersion"] == "0.1.0"
    assert groups_doc["sourcePlatform"] == "xhs"
    assert groups_doc["quality"]["audiencePersonaGroupCount"] >= 3
    assert groups_doc["quality"]["personaGroupEvidenceCoverageRate"] >= 0.9
    assert groups_doc["quality"]["dominantPersonaGroupCoverageRate"] >= 0.9
    assert groups_doc["quality"]["oldCategoryPersonaLeakageCount"] == 0
    assert groups_doc["quality"]["personaGroupDemandStrengthLeakageCount"] == 0
    assert "新家装修/玄关软装用户" in labels
    assert "宠物家庭入户清洁用户" in labels
    assert "浴室/湿区防滑吸水用户" in labels
    assert "demandStrength" not in payload
    for forbidden in ["假发", "高颅顶", "遮白发", "发缝"]:
        assert forbidden not in payload
    assert "Audience Persona Groups Report" in report_text
    assert "属性：" in report_text
    assert "主画像：" in report_text
    assert "女 · Age 33 · 浙江 · 新家装修/玄关软装用户" in report_text
    assert "性别：" in report_text
    assert "年龄：" in report_text
    assert "地域：" in report_text

    for group in groups:
        assert group["sourcePlatform"] == "xhs"
        assert group["proofPower"] == "context"
        assert group["userCount"] >= 1
        assert group["historyNoteCount"] >= 1
        assert group["supportingUserRefs"]
        assert group["supportingNoteRefs"]
        assert group["coreNeeds"] or group["scenes"]
        assert set(group["attributeDistribution"]) == {"gender", "ageTags", "regions"}
        summary = group["audienceAttributeSummary"]
        assert set(summary) == {"gender", "ageTags", "regions", "summaryText"}
        assert "性别：" in summary["summaryText"]
        assert "年龄：" in summary["summaryText"]
        assert "地域：" in summary["summaryText"]
        dominant = group["dominantPersonaGroup"]
        assert dominant["label"].endswith(group["label"])
        assert set(dominant["attributeCombo"]) == {"gender", "ageTag", "region"}
        if summary["ageTags"] != "待补":
            assert dominant["attributeCombo"]["ageTag"] != "年龄待补"
        assert dominant["userCount"] >= 1
        assert 0 < dominant["userShare"] <= 1
        assert dominant["proofPower"] == "context"
        assert group["attributeCombinationDistribution"]

    validator = subprocess.run(
        [PYTHON, str(VALIDATOR), "--artifact-root", str(artifact_root)],
        cwd=ROOT,
        text=True,
        capture_output=True,
        check=False,
    )
    assert validator.returncode == 0, validator.stdout + validator.stderr


def test_dominant_persona_group_uses_top_observed_age_when_exact_combo_has_missing_age(tmp_path: Path) -> None:
    artifact_root = make_artifact_root(tmp_path)
    append_jsonl(
        artifact_root / "collection/xhs_user_info.jsonl",
        [
            {"userid": "u_home_missing_age_1", "nickname": "玄关用户1", "gender": "女", "ip_location": "浙江"},
            {"userid": "u_home_missing_age_2", "nickname": "玄关用户2", "gender": "女", "ip_location": "浙江"},
        ],
    )
    append_jsonl(
        artifact_root / "collection/xhs_user_posted_notes.jsonl",
        [
            {
                "id": "note_home_missing_age_1",
                "user": {"userid": "u_home_missing_age_1"},
                "display_title": "新家玄关地垫不卡门",
                "desc": "入户门口地垫薄一点，玄关更整洁。",
                "likes": 4,
            },
            {
                "id": "note_home_missing_age_2",
                "user": {"userid": "u_home_missing_age_2"},
                "display_title": "装修后入户地垫安排上了",
                "desc": "新家门口地垫防滑耐脏，玄关软装更完整。",
                "likes": 5,
            },
        ],
    )

    result = run_builder(artifact_root)

    assert result.returncode == 0, result.stdout + result.stderr
    groups_doc = load_json(artifact_root / "insight/audience_persona_groups.json")
    home_group = next(group for group in groups_doc["groups"] if group["label"] == "新家装修/玄关软装用户")

    assert home_group["audienceAttributeSummary"]["ageTags"] != "待补"
    assert home_group["dominantPersonaGroup"]["attributeCombo"]["ageTag"] != "年龄待补"
    assert home_group["dominantPersonaGroup"]["attributeCombo"]["ageTag"] == "Age 33"
    assert home_group["dominantPersonaGroup"]["selectionRule"] == "top_marginal_gender_age_region"
