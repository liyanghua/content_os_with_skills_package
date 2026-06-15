from __future__ import annotations

import importlib.util
import json
import subprocess
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
COLLECTOR_PATH = ROOT / "skills/core/data-collection/scripts/collect_xhs_content_tikhub.py"
CONTENT_AGG_PATH = ROOT / "skills/core/content-category-aggregation/scripts/build_content_category_candidates.py"
EVIDENCE_PACK_PATH = ROOT / "skills/core/evidence-pack/scripts/build_evidence_pack.py"
VALIDATOR = ROOT / "skills/core/data-collection/scripts/validate_mediacrawler_manifest.py"


def load_module(path: Path, name: str):
    spec = importlib.util.spec_from_file_location(name, path)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class FakeTikHubContentClient:
    def __init__(self) -> None:
        self.comment_calls: list[tuple[str, str]] = []

    def search_notes(self, *, keyword: str, page: int, page_size: int, sort_type: str, time_filter: str) -> dict:
        assert keyword == "入户地垫"
        assert page == 1
        assert sort_type == "general"
        assert time_filter == "一周内"
        return {
            "items": [
                {
                    "note": {
                        "id": "note_entry_1",
                        "title": "入户地垫防滑吸水真实体验",
                        "display_title": "入户地垫防滑吸水真实体验",
                        "desc": "雨天进门鞋底很湿，想要能刮泥又不卡门的地垫。",
                        "type": "normal",
                        "timestamp": 1780272000,
                        "liked_count": 88,
                        "collected_count": 12,
                        "comments_count": 16,
                        "shared_count": 3,
                        "xsec_token": "token_1",
                        "images_list": [{"url": "https://example.com/entry-mat.jpg"}],
                        "user": {
                            "userid": "author_1",
                            "red_id": "red_author_1",
                            "nickname": "家居真实测评",
                            "images": "https://example.com/avatar.jpg",
                        },
                    }
                }
            ],
            "next_page": None,
        }

    def get_note_comments(self, note_id: str, *, cursor: str = "") -> dict:
        self.comment_calls.append((note_id, cursor))
        assert note_id == "note_entry_1"
        return {
            "has_more": False,
            "cursor": "",
            "comment_count": 2,
            "comments": [
                {
                    "id": "comment_1",
                    "content": "我家门缝很低，这种厚度会不会卡门？",
                    "note_id": "note_entry_1",
                    "like_count": 5,
                    "sub_comment_count": 0,
                    "time": 1780283398,
                    "ip_location": "Zhejiang",
                    "user": {
                        "userid": "comment_user_hex_1",
                        "red_id": "red_comment_1",
                        "nickname": "低门缝用户",
                        "images": "https://example.com/comment-avatar.jpg",
                    },
                },
                {
                    "id": "comment_2",
                    "content": "雨天鞋底水太多，主要想要吸水防滑。",
                    "note_id": "note_entry_1",
                    "like_count": 2,
                    "sub_comment_count": 0,
                    "time": 1780283400,
                    "ip_location": "Jiangsu",
                    "user": {
                        "userid": "comment_user_hex_2",
                        "red_id": "red_comment_2",
                        "nickname": "雨天进门",
                    },
                },
            ],
        }


def write_json(path: Path, payload: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def test_tikhub_xhs_content_collector_writes_notes_comments_and_manifest(tmp_path: Path) -> None:
    collector = load_module(COLLECTOR_PATH, "collect_xhs_content_tikhub")
    artifact_root = tmp_path / "entryway"
    client = FakeTikHubContentClient()

    summary = collector.collect_xhs_content(
        artifact_root=artifact_root,
        keywords=["入户地垫"],
        client=client,
        search_pages=1,
        search_page_size=20,
        comments_max_pages=1,
        max_comment_notes=10,
        sort_type="general",
        time_filter="一周内",
        date_label="2026-06-14",
        task_id="e2e_201829521",
    )

    assert summary["contentNoteCount"] == 1
    assert summary["commentCount"] == 2
    assert summary["commentSuccessNoteCount"] == 1
    assert client.comment_calls == [("note_entry_1", "")]

    collection_dir = artifact_root / "collection"
    assert len((collection_dir / "xhs_content_notes_2026-06-14.jsonl").read_text(encoding="utf-8").splitlines()) == 1
    assert len((collection_dir / "xhs_note_comments_2026-06-14.jsonl").read_text(encoding="utf-8").splitlines()) == 2

    manifest_path = collection_dir / "xhs_content_raw_manifest.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    source = manifest["sources"][0]
    assert source["loader"] == "tikhub_xhs_content_loader"
    assert source["contentFiles"][0]["recordCount"] == 1
    assert source["commentFiles"][0]["recordCount"] == 2
    assert source["status"] == "completed"

    validation = subprocess.run(
        [sys.executable, str(VALIDATOR), "--raw-manifest", str(manifest_path)],
        cwd=ROOT,
        text=True,
        capture_output=True,
        check=False,
    )
    assert validation.returncode == 0, validation.stdout + validation.stderr


def test_tikhub_xhs_content_candidates_feed_direct_demand_evidence_pack(tmp_path: Path) -> None:
    collector = load_module(COLLECTOR_PATH, "collect_xhs_content_tikhub")
    aggregator = load_module(CONTENT_AGG_PATH, "build_content_category_candidates")
    evidence_pack = load_module(EVIDENCE_PACK_PATH, "build_evidence_pack")
    artifact_root = tmp_path / "entryway"
    write_json(
        artifact_root / "strategy/category_profile.json",
        {
            "category": {"categoryId": "201829521", "categoryName": "入户地垫"},
            "contentQueries": ["入户地垫", "防滑地垫"],
        },
    )
    collector.collect_xhs_content(
        artifact_root=artifact_root,
        keywords=["入户地垫"],
        client=FakeTikHubContentClient(),
        search_pages=1,
        comments_max_pages=1,
        date_label="2026-06-14",
        task_id="e2e_201829521",
    )

    manifest, candidates, quality = aggregator.build_from_tikhub_xhs_manifest(
        artifact_root=artifact_root,
        raw_manifest_path=artifact_root / "collection/xhs_content_raw_manifest.json",
        category_profile_path=artifact_root / "strategy/category_profile.json",
    )
    write_json(artifact_root / "category/category_content_manifest.json", manifest)
    write_json(artifact_root / "category/content_evidence_candidates.json", candidates)
    write_json(artifact_root / "category/category_content_quality_report.json", quality)

    by_type = candidates["quality"]["byEvidenceType"]
    assert by_type["contentEvidence"] == 1
    assert by_type["engagementEvidence"] == 1
    assert by_type["commentEvidence"] == 2
    comment = next(item for item in candidates["evidenceCandidates"] if item["evidenceType"] == "commentEvidence")
    assert comment["sourceRef"]["platform"] == "xhs"
    assert comment["sourceRef"]["channel"] == "xhs"
    assert comment["sourceRef"]["commentUserRedId"] == "red_comment_1"
    assert comment["facts"]["contentId"] == "note_entry_1"
    assert comment["facts"]["commentId"] == "comment_1"
    assert "卡门" in comment["facts"]["content"]

    pack, _pack_quality = evidence_pack.build_pack(
        type(
            "Args",
            (),
            {
                "content_candidates": artifact_root / "category/content_evidence_candidates.json",
                "shelf_candidates": None,
                "category_content_manifest": artifact_root / "category/category_content_manifest.json",
                "shelf_manifest": None,
                "persona_segments": None,
                "output_dir": artifact_root / "evidence",
                "task_id": "",
                "evidence_pack_id": "",
            },
        )()
    )

    comment_blocks = [block for block in pack["evidenceBlocks"] if block["type"] == "commentEvidence"]
    assert len(comment_blocks) == 2
    assert all(block["signalRole"] == "verifiedDemand" for block in comment_blocks)
    assert all(block["proofPower"] == "direct" for block in comment_blocks)
    assert pack["quality"]["semanticCoverage"]["directDemandFactCount"] == 2


def test_skill_manifests_declare_xhs_content_collection_runtime() -> None:
    data_manifest = json.loads((ROOT / "skills/core/data-collection/skill_manifest.json").read_text(encoding="utf-8"))
    scripts = {script["name"]: script for script in data_manifest["scripts"]}
    assert scripts["collect_xhs_content_tikhub"]["entry"] == "scripts/collect_xhs_content_tikhub.py"
    tikhub = next(adapter for adapter in data_manifest["runtimeHints"]["optionalAdapters"] if adapter["adapter"] == "tikhub")
    assert "XHS app_v2 content/comment collection" in tikhub["requiredFor"]

    content_manifest = json.loads((ROOT / "skills/core/content-category-aggregation/skill_manifest.json").read_text(encoding="utf-8"))
    outputs = {item["alias"]: item["relativePath"] for item in content_manifest["outputs"]}
    assert outputs["candidates"] == "category/content_evidence_candidates.json"
    build_script = next(script for script in content_manifest["scripts"] if script["name"] == "build")
    assert "--artifact-root" in build_script["args"]
