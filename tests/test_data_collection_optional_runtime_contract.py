from __future__ import annotations

import json
import importlib.util
import subprocess
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
VALIDATOR = ROOT / "skills/core/data-collection/scripts/validate_mediacrawler_manifest.py"
RAW_TEMPLATE = ROOT / "skills/core/data-collection/templates/raw_data_manifest.json"
COLLECTION_TEMPLATE = ROOT / "skills/core/data-collection/templates/collection_plan.json"
TIKHUB_COLLECTOR = ROOT / "skills/core/data-collection/scripts/collect_xhs_persona_tikhub.py"
RECONCILE_XHS_MANIFESTS = ROOT / "skills/core/data-collection/scripts/reconcile_xhs_manifests.py"
SOCIAL_PERSONA_BUILDER = ROOT / "skills/core/social-persona-segments/scripts/build_social_persona_segments.py"


def load_tikhub_collector():
    spec = importlib.util.spec_from_file_location("collect_xhs_persona_tikhub", TIKHUB_COLLECTOR)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def load_reconcile_module():
    spec = importlib.util.spec_from_file_location("reconcile_xhs_manifests", RECONCILE_XHS_MANIFESTS)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def write_json(path: Path, payload: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def test_mediacrawler_templates_do_not_require_inner_content_os_runtime() -> None:
    for arg, path in (
        ("--collection-plan", COLLECTION_TEMPLATE),
        ("--raw-manifest", RAW_TEMPLATE),
    ):
        result = subprocess.run(
            [sys.executable, str(VALIDATOR), arg, str(path)],
            cwd=ROOT,
            text=True,
            capture_output=True,
            check=False,
        )
        assert result.returncode == 0, result.stdout + result.stderr


def test_xhs_user_posted_notes_policy_is_contractualized() -> None:
    plan = json.loads(COLLECTION_TEMPLATE.read_text(encoding="utf-8"))
    xhs_source = next(source for source in plan["sources"] if source["platform"] == "xhs")
    dy_source = next(source for source in plan["sources"] if source["platform"] == "dy")

    policy = xhs_source.get("userPostedNotesPolicy")
    assert policy == {
        "mode": "hybrid",
        "topN": 20,
        "timeWindowDays": 180,
        "sortBy": "relevance_then_engagement",
        "fallback": "if_not_enough_notes_use_recent_topN",
        "minNotesForPersona": 8,
    }

    user_tasks = xhs_source.get("userProfileCollection")
    assert user_tasks["enabled"] is True
    assert user_tasks["userSelection"] == "category_relevant_authors"
    assert user_tasks["maxPersonaUsers"] == 100
    assert user_tasks["postedNotesMaxPages"] == 3
    assert user_tasks["maxPostedNotesPerUser"] == 60
    assert user_tasks["excludeAccountTypes"] == ["brand", "buyer", "official_seller"]
    assert "get_user_info" in user_tasks["endpoints"]
    assert "get_user_posted_notes" in user_tasks["endpoints"]
    assert "userProfileCollection" not in dy_source
    assert "userPostedNotesPolicy" not in dy_source

    raw_manifest = json.loads(RAW_TEMPLATE.read_text(encoding="utf-8"))
    xhs_manifest = next(source for source in raw_manifest["sources"] if source["platform"] == "xhs")
    dy_manifest = next(source for source in raw_manifest["sources"] if source["platform"] == "dy")
    execution_summary = xhs_manifest.get("userProfileExecutionSummary")
    assert execution_summary["maxPersonaUsers"] == 100
    assert execution_summary["postedNotesMaxPages"] == 3
    assert execution_summary["maxPostedNotesPerUser"] == 60
    assert execution_summary["status"] == "pending_upload"
    assert "userProfileExecutionSummary" not in dy_manifest

    schema_doc = (ROOT / "skills/shared/schemas.md").read_text(encoding="utf-8")
    for token in (
        "historyNoteSelection",
        "userPostedNotesPolicy",
        "sampledHistoryNoteCount",
        "filteredOutOfWindowCount",
        "filteredLowRelevanceCount",
        "历史笔记用于理解长期人群画像",
    ):
        assert token in schema_doc


def test_social_persona_skill_manifest_declares_optional_contract() -> None:
    manifest_path = ROOT / "skills/core/social-persona-segments/skill_manifest.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    assert manifest["skillId"] == "social-persona-segments"
    assert any(item["contract"] == "RawDataManifest" for item in manifest["consumes"])
    assert any(item["contract"] == "SocialPersonaSegments" for item in manifest["produces"])


class FakeTikHubPersonaClient:
    def __init__(self) -> None:
        self.posted_note_calls: list[tuple[str, str]] = []

    def search_notes(self, *, keyword: str, page: int, page_size: int, sort_type: str, time_filter: str) -> dict:
        assert keyword == "刘海片"
        assert page_size == 20
        assert sort_type == "general"
        assert time_filter == "一周内"
        if page > 1:
            return {"items": [], "next_page": None}
        return {
            "items": [
                {
                    "note": {
                        "id": "note_1",
                        "title": "刘海片高颅顶分享",
                        "desc": "通勤快速出门也自然",
                        "liked_count": 88,
                        "comments_count": 12,
                        "xsec_token": "token_1",
                        "user": {"userid": "u1", "red_id": "red_u1", "nickname": "发量焦虑用户"},
                    }
                },
                {
                    "note": {
                        "id": "note_2",
                        "title": "遮白发刘海片",
                        "desc": "担心假发感",
                        "liked_count": 30,
                        "comments_count": 4,
                        "xsec_token": "token_2",
                        "user": {"userid": "seller1", "red_id": "red_seller", "nickname": "品牌号"},
                    }
                },
            ],
            "next_page": None,
        }

    def get_user_info(self, user_id: str) -> dict:
        if user_id == "seller1":
            return {
                "userid": "seller1",
                "red_id": "red_seller",
                "nickname": "品牌号",
                "brand_account_info": {"brand": "demo"},
                "buyer_info": None,
                "red_official_verified": True,
            }
        return {
            "userid": "u1",
            "red_id": "red_u1",
            "nickname": "发量焦虑用户",
            "gender": 1,
            "fans": 1200,
            "ip_location": "Zhejiang",
            "tags": [{"name": "Age 30"}],
            "brand_account_info": None,
            "buyer_info": None,
            "red_official_verified": False,
        }

    def get_user_posted_notes(self, user_id: str, *, cursor: str = "") -> dict:
        self.posted_note_calls.append((user_id, cursor))
        if user_id != "u1":
            raise AssertionError("merchant-like accounts should not fetch posted notes")
        if not cursor:
            return {
                "has_more": True,
                "notes": [
                    {
                        "id": "hist_1",
                        "display_title": "通勤快速出门 发量焦虑",
                        "desc": "高颅顶自然无痕",
                        "create_time": 1780272000,
                        "likes": 50,
                        "cursor": "cursor_1",
                        "user": {"userid": "u1", "nickname": "发量焦虑用户"},
                    }
                ],
            }
        return {
            "has_more": False,
            "notes": [
                {
                    "id": "hist_2",
                    "display_title": "职场遮白发",
                    "desc": "怕厚重不自然",
                    "create_time": 1780272000,
                    "likes": 30,
                    "cursor": "cursor_2",
                    "user": {"userid": "u1", "nickname": "发量焦虑用户"},
                }
            ],
        }


class FailingSearchTikHubPersonaClient:
    def search_notes(self, *, keyword: str, page: int, page_size: int, sort_type: str, time_filter: str) -> dict:
        raise RuntimeError("tls handshake failed")

    def get_user_info(self, user_id: str) -> dict:
        raise AssertionError("no authors should be fetched when search fails")

    def get_user_posted_notes(self, user_id: str, *, cursor: str = "") -> dict:
        raise AssertionError("posted notes should not be fetched when search fails")


def test_tikhub_xhs_persona_collector_writes_raw_files_and_manifest(tmp_path: Path) -> None:
    collector = load_tikhub_collector()
    artifact_root = tmp_path / "xhs_persona_task"
    client = FakeTikHubPersonaClient()

    result = collector.collect_xhs_persona(
        artifact_root=artifact_root,
        keywords=["刘海片"],
        client=client,
        max_persona_users=2,
        search_pages=1,
        search_page_size=20,
        posted_notes_max_pages=2,
        max_posted_notes_per_user=60,
        sort_type="general",
        time_filter="一周内",
        date_label="2026-06-09",
    )

    assert result["userInfoSuccessCount"] == 2
    assert result["postedNotesSuccessCount"] == 1
    assert result["filteredAccountCount"] == 1
    assert client.posted_note_calls == [("u1", ""), ("u1", "cursor_1")]

    collection_dir = artifact_root / "collection"
    search_rows = (collection_dir / "xhs_search_notes_2026-06-09.jsonl").read_text(encoding="utf-8").splitlines()
    user_rows = (collection_dir / "xhs_user_info_2026-06-09.jsonl").read_text(encoding="utf-8").splitlines()
    posted_rows = (collection_dir / "xhs_user_posted_notes_2026-06-09.jsonl").read_text(encoding="utf-8").splitlines()
    assert len(search_rows) == 2
    assert len(user_rows) == 2
    assert len(posted_rows) == 2

    manifest = json.loads((collection_dir / "raw_data_manifest.json").read_text(encoding="utf-8"))
    xhs_source = next(source for source in manifest["sources"] if source["platform"] == "xhs")
    assert xhs_source["toolAdapter"] == "tikhub"
    assert xhs_source["userProfileFiles"][0]["status"] == "available"
    assert xhs_source["userProfileFiles"][0]["recordCount"] == 2
    assert xhs_source["userPostedNoteFiles"][0]["status"] == "available"
    assert xhs_source["userPostedNoteFiles"][0]["recordCount"] == 2
    summary = xhs_source["userProfileExecutionSummary"]
    assert summary["selectedAuthorCount"] == 2
    assert summary["userInfoSuccessCount"] == 2
    assert summary["postedNotesSuccessCount"] == 1
    assert summary["filteredAccountCount"] == 1

    validation = subprocess.run(
        [
            sys.executable,
            str(VALIDATOR),
            "--raw-manifest",
            str(collection_dir / "raw_data_manifest.json"),
            "--data-gap-report",
            str(collection_dir / "data_gap_report.json"),
        ],
        cwd=ROOT,
        text=True,
        capture_output=True,
        check=False,
    )
    assert validation.returncode == 0, validation.stdout + validation.stderr


def test_tikhub_xhs_persona_collector_records_search_failures_without_traceback(tmp_path: Path) -> None:
    collector = load_tikhub_collector()
    artifact_root = tmp_path / "xhs_persona_task"

    result = collector.collect_xhs_persona(
        artifact_root=artifact_root,
        keywords=["刘海片"],
        client=FailingSearchTikHubPersonaClient(),
        max_persona_users=2,
        search_pages=1,
        date_label="2026-06-09",
    )

    assert result["status"] == "partial"
    assert result["selectedAuthorCount"] == 0
    assert result["searchFailureCount"] == 1
    assert result["searchFailures"][0]["keyword"] == "刘海片"
    assert "tls handshake failed" in result["searchFailures"][0]["error"]

    collection_dir = artifact_root / "collection"
    assert (collection_dir / "xhs_search_notes_2026-06-09.jsonl").read_text(encoding="utf-8") == ""
    manifest = json.loads((collection_dir / "raw_data_manifest.json").read_text(encoding="utf-8"))
    assert manifest["overallStatus"] == "partial"
    assert manifest["sources"][0]["status"] == "partial"

    gap_report = json.loads((collection_dir / "data_gap_report.json").read_text(encoding="utf-8"))
    assert any(gap["gapType"] == "xhs_persona_no_authors" for gap in gap_report["gaps"])


def test_tikhub_xhs_persona_manifest_validates_user_profile_file_counts(tmp_path: Path) -> None:
    collector = load_tikhub_collector()
    artifact_root = tmp_path / "xhs_persona_task"
    collector.collect_xhs_persona(
        artifact_root=artifact_root,
        keywords=["刘海片"],
        client=FakeTikHubPersonaClient(),
        max_persona_users=2,
        search_pages=1,
        posted_notes_max_pages=2,
        date_label="2026-06-09",
    )

    manifest_path = artifact_root / "collection/raw_data_manifest.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    xhs_source = next(source for source in manifest["sources"] if source["platform"] == "xhs")
    xhs_source["userProfileFiles"][0]["recordCount"] = 999
    manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    validation = subprocess.run(
        [
            sys.executable,
            str(VALIDATOR),
            "--raw-manifest",
            str(manifest_path),
        ],
        cwd=ROOT,
        text=True,
        capture_output=True,
        check=False,
    )
    assert validation.returncode != 0
    assert "userProfileFiles[0].recordCount" in validation.stderr


def test_tikhub_xhs_persona_collector_output_feeds_social_persona_segments(tmp_path: Path) -> None:
    collector = load_tikhub_collector()
    artifact_root = tmp_path / "xhs_persona_task"
    collector.collect_xhs_persona(
        artifact_root=artifact_root,
        keywords=["刘海片"],
        client=FakeTikHubPersonaClient(),
        max_persona_users=2,
        search_pages=1,
        posted_notes_max_pages=2,
        date_label="2026-06-09",
    )

    result = subprocess.run(
        [sys.executable, str(SOCIAL_PERSONA_BUILDER), "--artifact-root", str(artifact_root)],
        cwd=ROOT,
        text=True,
        capture_output=True,
        check=False,
    )
    assert result.returncode == 0, result.stdout + result.stderr

    persona_doc = json.loads((artifact_root / "insight/social_persona_segments.json").read_text(encoding="utf-8"))
    assert persona_doc["segments"]
    segment = persona_doc["segments"][0]
    assert segment["quality"]["sampleUserCount"] == 1
    assert segment["quality"]["filteredMerchantCount"] == 1
    assert "audienceLaneSupport" in segment["evidenceRoles"]
    assert "scenarioPreference" in segment["evidenceRoles"]
    assert "demandStrength" not in json.dumps(persona_doc, ensure_ascii=False)
    assert "发量焦虑" in json.dumps(segment["coreNeeds"], ensure_ascii=False)
    assert "通勤快速出门" in json.dumps(segment["scenes"], ensure_ascii=False)


def test_reconcile_xhs_manifests_merges_content_comment_and_persona_sources(tmp_path: Path) -> None:
    reconcile = load_reconcile_module()
    artifact_root = tmp_path / "entryway"
    collection_dir = artifact_root / "collection"
    collection_dir.mkdir(parents=True)

    for file_name, rows in {
        "xhs_content_notes_2026-06-14.jsonl": [{"note_id": "n1"}],
        "xhs_note_comments_2026-06-14.jsonl": [{"id": "c1", "note_id": "n1"}],
        "xhs_search_notes_2026-06-14.jsonl": [{"note_id": "n1", "user": {"userid": "u1"}}],
        "xhs_user_info_2026-06-14.jsonl": [{"userid": "u1", "nickname": "普通用户"}],
        "xhs_user_posted_notes_2026-06-14.jsonl": [{"userid": "u1", "id": "h1"}],
    }.items():
        (collection_dir / file_name).write_text(
            "\n".join(json.dumps(row, ensure_ascii=False) for row in rows) + "\n",
            encoding="utf-8",
        )

    content_manifest = {
        "schemaVersion": "2.0",
        "taskId": "entryway",
        "collector": "tikhub",
        "collectorVersion": "app_v2",
        "collectedAt": "2026-06-14T01:00:00+00:00",
        "sources": [
            {
                "datasetId": "xhs_content_tikhub",
                "platform": "xhs",
                "toolAdapter": "tikhub",
                "jobType": "keyword_search",
                "keywords": ["入户地垫"],
                "outputRoot": str(collection_dir),
                "contentFiles": [{"fileName": "xhs_content_notes_2026-06-14.jsonl", "format": "jsonl", "recordCount": 1, "status": "available"}],
                "commentFiles": [{"fileName": "xhs_note_comments_2026-06-14.jsonl", "format": "jsonl", "recordCount": 1, "status": "available"}],
                "loader": "tikhub_xhs_content_loader",
                "contentIdKey": "note_id",
                "commentJoinKey": "note_id",
                "contentCommentExecutionSummary": {"status": "available", "contentNoteCount": 1, "commentCount": 1},
                "status": "completed",
            }
        ],
        "overallStatus": "completed",
        "dataGaps": [],
    }
    persona_manifest = {
        "schemaVersion": "2.0",
        "taskId": "entryway",
        "collector": "tikhub",
        "collectorVersion": "app_v2",
        "collectedAt": "2026-06-14T02:00:00+00:00",
        "sources": [
            {
                "datasetId": "xhs_persona_tikhub",
                "platform": "xhs",
                "toolAdapter": "tikhub",
                "jobType": "keyword_search",
                "keywords": ["入户地垫"],
                "outputRoot": str(collection_dir),
                "contentFiles": [{"fileName": "xhs_search_notes_2026-06-14.jsonl", "format": "jsonl", "recordCount": 1, "status": "available"}],
                "commentFiles": [],
                "loader": "tikhub_xhs_persona_loader",
                "contentIdKey": "note_id",
                "commentJoinKey": "note_id",
                "userProfileFiles": [{"fileName": "xhs_user_info_2026-06-14.jsonl", "format": "jsonl", "recordCount": 1, "status": "available"}],
                "userPostedNoteFiles": [{"fileName": "xhs_user_posted_notes_2026-06-14.jsonl", "format": "jsonl", "recordCount": 999, "status": "available", "selectionPolicy": {"topN": 20}}],
                "userProfileExecutionSummary": {"status": "available", "selectedAuthorCount": 1, "userInfoSuccessCount": 1, "postedNotesSuccessCount": 1},
                "status": "completed",
            }
        ],
        "overallStatus": "completed",
        "dataGaps": [],
    }
    write_json(collection_dir / "xhs_content_raw_manifest.json", content_manifest)
    write_json(collection_dir / "raw_data_manifest.json", persona_manifest)

    result = reconcile.reconcile_xhs_manifests(artifact_root=artifact_root)

    assert result["overallStatus"] == "completed"
    assert [source["datasetId"] for source in result["sources"]] == ["xhs_content_tikhub", "xhs_persona_tikhub"]
    content_source, persona_source = result["sources"]
    assert content_source["commentFiles"][0]["recordCount"] == 1
    assert persona_source["userProfileFiles"][0]["recordCount"] == 1
    assert persona_source["userPostedNoteFiles"][0]["recordCount"] == 1
    assert result["reconciliation"]["recordCountCorrections"] == [
        {
            "sourceDatasetId": "xhs_persona_tikhub",
            "field": "userPostedNoteFiles",
            "fileName": "xhs_user_posted_notes_2026-06-14.jsonl",
            "before": 999,
            "after": 1,
        }
    ]
    assert result["quality"]["contentCommentSourcePresent"] is True
    assert result["quality"]["personaSourcePresent"] is True

    validation = subprocess.run(
        [sys.executable, str(VALIDATOR), "--raw-manifest", str(collection_dir / "raw_data_manifest.json")],
        cwd=ROOT,
        text=True,
        capture_output=True,
        check=False,
    )
    assert validation.returncode == 0, validation.stdout + validation.stderr


def test_tikhub_xhs_persona_client_retries_userid_param_when_user_id_returns_empty() -> None:
    collector = load_tikhub_collector()

    class ParamFallbackClient(collector.TikHubXHSPersonaClient):
        def __init__(self) -> None:
            super().__init__(api_key="fake")
            self.calls: list[tuple[str, dict]] = []

        def _get(self, endpoint: str, params: dict) -> dict:
            self.calls.append((endpoint, params))
            if "user_id" in params:
                return {"data": {"code": 200, "success": True, "msg": "success", "data": {}}}
            if endpoint.endswith("get_user_info"):
                return {"data": {"code": 200, "success": True, "data": {"userid": params["userid"], "nickname": "真实用户"}}}
            return {
                "data": {
                    "code": 200,
                    "success": True,
                    "data": {
                        "has_more": False,
                        "notes": [{"id": "note_a", "cursor": "cursor_a", "user": {"userid": params["userid"]}}],
                    },
                }
            }

    client = ParamFallbackClient()

    assert client.get_user_info("u1")["userid"] == "u1"
    assert client.get_user_posted_notes("u1")["notes"][0]["id"] == "note_a"
    assert client.calls == [
        ("/api/v1/xiaohongshu/app_v2/get_user_info", {"user_id": "u1"}),
        ("/api/v1/xiaohongshu/app_v2/get_user_info", {"userid": "u1"}),
        ("/api/v1/xiaohongshu/app_v2/get_user_posted_notes", {"user_id": "u1", "cursor": ""}),
        ("/api/v1/xiaohongshu/app_v2/get_user_posted_notes", {"userid": "u1", "cursor": ""}),
    ]


def test_data_collection_manifest_declares_tikhub_persona_runtime() -> None:
    manifest = json.loads((ROOT / "skills/core/data-collection/skill_manifest.json").read_text(encoding="utf-8"))
    scripts = {script["name"]: script for script in manifest["scripts"]}
    assert "collect_xhs_persona_tikhub" in scripts
    assert scripts["collect_xhs_persona_tikhub"]["entry"] == "scripts/collect_xhs_persona_tikhub.py"
    assert "reconcile_xhs_manifests" in scripts
    assert scripts["reconcile_xhs_manifests"]["entry"] == "scripts/reconcile_xhs_manifests.py"

    optional_adapters = manifest["runtimeHints"]["optionalAdapters"]
    tikhub = next(adapter for adapter in optional_adapters if adapter["adapter"] == "tikhub")
    assert "TIKHUB_API_KEY" in tikhub["env"]


def test_tikhub_xhs_persona_default_base_url_uses_official_api() -> None:
    collector = load_tikhub_collector()

    assert collector.BASE_URL == "https://api.tikhub.dev"
    client = collector.TikHubXHSPersonaClient(api_key="fake")
    assert client.base_url == "https://api.tikhub.dev"


def test_tikhub_xhs_persona_client_joins_api_base_url_and_optional_dashboard_base_url() -> None:
    collector = load_tikhub_collector()

    api_client = collector.TikHubXHSPersonaClient(api_key="fake")
    dashboard_client = collector.TikHubXHSPersonaClient(api_key="fake", base_url="https://user.tikhub.io/dashboard/api")

    assert (
        api_client._build_url("/api/v1/xiaohongshu/app_v2/search_notes", {"keyword": "刘海片"})
        == "https://api.tikhub.dev/api/v1/xiaohongshu/app_v2/search_notes?keyword=%E5%88%98%E6%B5%B7%E7%89%87"
    )
    assert (
        dashboard_client._build_url("/api/v1/xiaohongshu/app_v2/search_notes", {"keyword": "刘海片"})
        == "https://user.tikhub.io/dashboard/api/v1/xiaohongshu/app_v2/search_notes?keyword=%E5%88%98%E6%B5%B7%E7%89%87"
    )


def test_tikhub_xhs_persona_client_builds_curl_like_get_request_headers() -> None:
    collector = load_tikhub_collector()
    client = collector.TikHubXHSPersonaClient(api_key="secret-token")

    request = client._build_request(
        "/api/v1/xiaohongshu/app_v2/search_notes",
        {
            "keyword": "刘海片",
            "page": 1,
            "sort_type": "general",
            "time_filter": "一周内",
            "source": "explore_feed",
            "ai_mode": 0,
        },
    )

    assert request.get_method() == "GET"
    assert request.full_url == (
        "https://api.tikhub.dev/api/v1/xiaohongshu/app_v2/search_notes"
        "?keyword=%E5%88%98%E6%B5%B7%E7%89%87&page=1&sort_type=general"
        "&time_filter=%E4%B8%80%E5%91%A8%E5%86%85&source=explore_feed&ai_mode=0"
    )
    assert request.headers["Authorization"] == "Bearer secret-token"
    assert request.headers["User-agent"].startswith("curl/")
    assert request.headers["Accept"] == "*/*"


def test_tikhub_xhs_persona_loads_api_key_from_env_file(monkeypatch, tmp_path: Path) -> None:
    collector = load_tikhub_collector()
    env_file = tmp_path / ".env"
    env_file.write_text(
        "# local runtime secrets\nTIKHUB_API_KEY=\"file-secret-token\"\nOTHER=value\n",
        encoding="utf-8",
    )
    monkeypatch.delenv("TIKHUB_API_KEY", raising=False)

    assert collector.load_tikhub_api_key(env_file) == "file-secret-token"

    monkeypatch.setenv("TIKHUB_API_KEY", "env-secret-token")
    assert collector.load_tikhub_api_key(env_file) == "env-secret-token"
