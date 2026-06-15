from __future__ import annotations

import json
import subprocess
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
PYTHON = sys.executable
BUILDER = ROOT / "skills/core/social-persona-segments/scripts/build_social_persona_segments.py"
VALIDATOR = ROOT / "skills/core/social-persona-segments/scripts/validate_social_persona_segments.py"


def write_json(path: Path, payload: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def write_jsonl(path: Path, rows: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        "".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows),
        encoding="utf-8",
    )


def note(idx: int, *, user_id: str, days_ago: int, relevant: bool = True, liked: int = 10) -> dict:
    created_at = datetime(2026, 6, 9, tzinfo=timezone.utc) - timedelta(days=days_ago)
    title = "通勤快速出门 发量焦虑 自然无痕 刘海片" if relevant else "周末做饭 生活记录"
    desc = "担心假发感，想要遮白发和高颅顶，看起来不厚重。" if relevant else "普通生活碎片。"
    return {
        "userid": user_id,
        "note_id": f"{user_id}_note_{idx:02d}",
        "title": title,
        "desc": desc,
        "liked_count": liked,
        "collected_count": idx,
        "comment_count": idx % 3,
        "createdAt": created_at.isoformat(),
        "tags": ["刘海片", "发量焦虑"] if relevant else ["生活"],
    }


def make_artifact_root_with_xhs_raw(tmp_path: Path) -> Path:
    artifact_root = tmp_path / "persona_task"
    user_info_path = artifact_root / "collection/xhs_user_info_2026-06-09.jsonl"
    posted_notes_path = artifact_root / "collection/xhs_user_posted_notes_2026-06-09.jsonl"
    write_jsonl(
        user_info_path,
        [
            {
                "userid": "u1",
                "nickname": "通勤发量焦虑用户",
                "gender": "女",
                "age": "30",
                "ip_location": "浙江",
                "desc": "日常通勤、职场穿搭、自然变美",
                "fans": 120,
                "liked_count": 1800,
                "brand_account_info": None,
                "buyer_info": None,
                "red_official_verified": False,
            },
            {
                "userid": "seller1",
                "nickname": "品牌卖家号",
                "gender": "女",
                "ip_location": "广东",
                "brand_account_info": {"brand": "示例品牌"},
                "buyer_info": None,
                "red_official_verified": True,
            },
        ],
    )
    write_jsonl(
        posted_notes_path,
        [
            {"userid": "u1", "page": 1, "notes": [note(i, user_id="u1", days_ago=i * 5, relevant=i <= 24, liked=100 - i) for i in range(1, 31)]},
            {"userid": "seller1", "page": 1, "notes": [note(i, user_id="seller1", days_ago=i, relevant=True, liked=50) for i in range(1, 12)]},
        ],
    )
    write_json(
        artifact_root / "collection/raw_data_manifest.json",
        {
            "schemaVersion": "2.0",
            "taskId": "persona_task",
            "collector": "mediacrawler",
            "sources": [
                {
                    "datasetId": "xhs_content_primary",
                    "platform": "xhs",
                    "jobType": "keyword_search",
                    "keywords": ["刘海片", "高颅顶", "遮白发"],
                    "outputRoot": str(artifact_root / "collection"),
                    "contentFiles": [
                        {"fileName": "search_contents_2026-06-09.jsonl", "format": "jsonl", "recordCount": 0, "status": "pending_upload", "idKey": "note_id"}
                    ],
                    "commentFiles": [],
                    "loader": "mediacrawler_loader",
                    "contentIdKey": "note_id",
                    "commentJoinKey": "note_id",
                    "userProfileFiles": [
                        {"fileName": user_info_path.name, "format": "jsonl", "recordCount": 2, "status": "available", "idKey": "userid"}
                    ],
                    "userPostedNoteFiles": [
                        {
                            "fileName": posted_notes_path.name,
                            "format": "jsonl",
                            "recordCount": 2,
                            "status": "available",
                            "joinKey": "userid",
                            "selectionPolicy": {
                                "mode": "hybrid",
                                "topN": 20,
                                "timeWindowDays": 180,
                                "sortBy": "relevance_then_engagement",
                                "fallback": "if_not_enough_notes_use_recent_topN",
                                "minNotesForPersona": 8,
                            },
                        }
                    ],
                    "userProfileExecutionSummary": {
                        "status": "available",
                        "maxPersonaUsers": 100,
                        "postedNotesMaxPages": 3,
                        "maxPostedNotesPerUser": 60,
                    },
                    "status": "partial",
                }
            ],
            "overallStatus": "partial",
            "dataGaps": [],
        },
    )
    write_json(
        artifact_root / "strategy/category_profile.json",
        {
            "categoryId": "50023285",
            "categoryName": "刘海片",
            "opportunityLaneTaxonomy": {
                "audienceLanes": [
                    {"laneKey": "hair_volume_anxiety", "label": "发量焦虑用户", "terms": ["发量焦虑", "高颅顶"]},
                    {"laneKey": "white_hair_cover", "label": "遮白发用户", "terms": ["遮白发", "白发"]},
                ],
                "scenarioLanes": [
                    {"laneKey": "daily_commute_scene", "label": "通勤快速出门", "terms": ["通勤", "快速出门", "职场"]},
                ],
            },
        },
    )
    return artifact_root


def run_builder(artifact_root: Path) -> None:
    result = subprocess.run(
        [PYTHON, str(BUILDER), "--artifact-root", str(artifact_root)],
        cwd=ROOT,
        text=True,
        capture_output=True,
        check=False,
    )
    assert result.returncode == 0, result.stdout + result.stderr


def load(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def test_social_persona_builder_filters_merchants_and_selects_hybrid_history_notes(tmp_path: Path) -> None:
    artifact_root = make_artifact_root_with_xhs_raw(tmp_path)

    run_builder(artifact_root)

    doc = load(artifact_root / "insight/social_persona_segments.json")
    assert doc["segments"]
    assert doc["sourcePlatform"] == "xhs"
    assert doc["quality"]["sampleUserCount"] == 1
    assert doc["quality"]["filteredMerchantCount"] == 1
    assert doc["quality"]["sampledHistoryNoteCount"] <= 20
    segment = doc["segments"][0]
    assert segment["historyNoteSelection"]["topN"] == 20
    assert segment["historyNoteSelection"]["timeWindowDays"] == 180
    assert segment["quality"]["filteredMerchantCount"] == 1
    assert segment["quality"]["sampledHistoryNoteCount"] <= 20
    assert "通勤快速出门" in segment["scenes"]
    assert "发量焦虑" in json.dumps(segment["coreNeeds"], ensure_ascii=False)
    assert any(user["userId"] == "u1" for user in segment["sampledUsers"])
    assert all(user["userId"] != "seller1" for user in segment["sampledUsers"])


def test_social_persona_builder_recovers_multiline_jsonl_records(tmp_path: Path) -> None:
    artifact_root = make_artifact_root_with_xhs_raw(tmp_path)
    posted_notes_path = artifact_root / "collection/xhs_user_posted_notes_2026-06-09.jsonl"
    rows = posted_notes_path.read_text(encoding="utf-8").splitlines()
    first_row = rows[0]
    split_at = first_row.index("担心假发感")
    rows[0:1] = [first_row[:split_at], first_row[split_at:]]
    posted_notes_path.write_text("\n".join(rows) + "\n", encoding="utf-8")

    run_builder(artifact_root)

    doc = load(artifact_root / "insight/social_persona_segments.json")
    assert doc["segments"]
    assert doc["quality"]["sampleUserCount"] == 1
    assert doc["quality"]["sampledHistoryNoteCount"] > 0


def test_social_persona_builder_outputs_statistical_distributions(tmp_path: Path) -> None:
    artifact_root = make_artifact_root_with_xhs_raw(tmp_path)

    run_builder(artifact_root)

    doc = load(artifact_root / "insight/social_persona_segments.json")
    segment = doc["segments"][0]
    distributions = segment["dimensionDistributions"]

    audience = next(item for item in distributions["coreNeeds"] if item["label"] == "发量焦虑")
    assert audience["userCount"] == 1
    assert audience["noteCount"] == 20
    assert audience["tf"] >= 20
    assert audience["idf"] > 0
    assert audience["tfIdfScore"] == round(audience["tf"] * audience["idf"], 4)
    assert audience["interactionTotal"] > 0
    assert audience["sampleNoteIds"]
    assert audience["audienceProfileDistribution"]["gender"][0] == {"label": "女", "userCount": 1, "userShare": 1.0}
    assert audience["audienceProfileDistribution"]["ageTags"][0] == {"label": "30", "userCount": 1, "userShare": 1.0}

    scene = next(item for item in distributions["scenes"] if item["label"] == "通勤快速出门")
    assert scene["noteShare"] == 1.0
    assert scene["tfIdfScore"] == round(scene["tf"] * scene["idf"], 4)

    barrier = next(item for item in distributions["purchaseBarriers"] if item["label"] == "怕假发感")
    assert barrier["noteCount"] == 20
    assert barrier["tf"] >= 20
    assert barrier["tfIdfScore"] == round(barrier["tf"] * barrier["idf"], 4)

    attrs = segment["attributeDistributions"]
    assert attrs["gender"][0] == {"label": "女", "userCount": 1, "userShare": 1.0}
    assert attrs["ageTags"][0] == {"label": "30", "userCount": 1, "userShare": 1.0}
    assert attrs["regions"][0] == {"label": "浙江", "userCount": 1, "userShare": 1.0}

    engagement = segment["engagementSummary"]
    assert engagement["userCount"] == 1
    assert engagement["noteCount"] == 20
    assert engagement["totalInteraction"] > 0
    assert engagement["averageInteractionPerNote"] > 0

    keyword = next(item for item in segment["keywordStats"] if item["term"] == "高颅顶")
    assert keyword["tf"] >= 20
    assert keyword["documentFrequency"] == 20
    assert keyword["idf"] > 0

    negative = next(item for item in segment["negativeExpressionStats"] if item["label"] == "怕假发感")
    assert negative["sourceType"] == "history_note"
    assert negative["noteCount"] == 20
    assert negative["tf"] >= 20
    assert negative["audienceProfileDistribution"]["gender"][0]["label"] == "女"

    for key in ("coreNeeds", "scenes", "purchaseBarriers"):
        scores = [item["tfIdfScore"] for item in distributions[key]]
        assert scores == sorted(scores, reverse=True)


def test_social_persona_segments_are_not_demand_strength_evidence(tmp_path: Path) -> None:
    artifact_root = make_artifact_root_with_xhs_raw(tmp_path)

    run_builder(artifact_root)

    doc = load(artifact_root / "insight/social_persona_segments.json")
    payload = json.dumps(doc, ensure_ascii=False)
    assert "demandStrength" not in payload
    assert "audienceLaneSupport" in payload
    assert "scenarioPreference" in payload

    validator = subprocess.run(
        [PYTHON, str(VALIDATOR), "--artifact-root", str(artifact_root)],
        cwd=ROOT,
        text=True,
        capture_output=True,
        check=False,
    )
    assert validator.returncode == 0, validator.stdout + validator.stderr
