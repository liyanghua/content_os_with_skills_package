#!/usr/bin/env python3
"""Promote a run_eval_report.json into golden_baselines/<fixtureId>/.

This script is intentionally explicit. It does not decide whether a baseline is
"good"; it only copies the current measurable state into the golden layout
together with a small audit trail (`metadata.json`).
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

REPO_SCRIPT = Path(__file__).resolve()
SHARED_EVAL_DIR = REPO_SCRIPT.parent.parent
DEFAULT_BASELINES_DIR = SHARED_EVAL_DIR / "golden_baselines"

IGNORE_DIGEST_FILES = {
    "eval/run_eval_report.json",
    "eval/baseline_diff.json",
}

DIGEST_SUFFIXES = {".json", ".md", ".html"}


def _read_json(path: Path) -> Any | None:
    if not path.exists() or not path.is_file():
        return None
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return None


def _stable_json_text(data: Any) -> str:
    return json.dumps(data, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def _digest_file(path: Path) -> str | None:
    if path.suffix not in DIGEST_SUFFIXES:
        return None
    if path.suffix == ".json":
        data = _read_json(path)
        if data is None:
            return None
        text = _stable_json_text(_strip_volatile(data))
        return hashlib.sha256(text.encode("utf-8")).hexdigest()
    try:
        return hashlib.sha256(path.read_bytes()).hexdigest()
    except OSError:
        return None


def _strip_volatile(value: Any) -> Any:
    volatile_keys = {"createdAt", "updatedAt", "generatedAt", "timestamp", "runId"}
    if isinstance(value, dict):
        return {k: _strip_volatile(v) for k, v in value.items() if k not in volatile_keys}
    if isinstance(value, list):
        return [_strip_volatile(v) for v in value]
    return value


def _build_artifacts_digest(artifact_root: Path) -> dict[str, Any]:
    files: dict[str, str] = {}
    for path in sorted(artifact_root.rglob("*")):
        if not path.is_file():
            continue
        rel = str(path.relative_to(artifact_root))
        if rel in IGNORE_DIGEST_FILES:
            continue
        digest = _digest_file(path)
        if digest:
            files[rel] = digest
    root_digest = hashlib.sha256(
        _stable_json_text(files).encode("utf-8")
    ).hexdigest()
    return {"artifactCount": len(files), "rootDigest": root_digest, "files": files}


def promote(
    report_path: Path,
    *,
    reason: str,
    reviewer: str,
    baseline_root: Path | None = None,
) -> Path:
    report = _read_json(report_path)
    if not isinstance(report, dict):
        raise SystemExit(f"invalid run eval report: {report_path}")
    fixture_id = report.get("fixtureId")
    artifact_root = report.get("artifactRoot")
    if not isinstance(fixture_id, str) or not fixture_id:
        raise SystemExit("run eval report missing fixtureId")
    if not isinstance(artifact_root, str) or not artifact_root:
        raise SystemExit("run eval report missing artifactRoot")

    out_dir = (baseline_root or DEFAULT_BASELINES_DIR) / fixture_id
    out_dir.mkdir(parents=True, exist_ok=True)
    for layer in ("L0", "L1", "L2"):
        payload = report.get(layer)
        if not isinstance(payload, dict):
            payload = {}
        (out_dir / f"{layer}_metrics.json").write_text(
            json.dumps(payload, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
    digest = _build_artifacts_digest(Path(artifact_root))
    (out_dir / "artifacts_digest.json").write_text(
        json.dumps(digest, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )

    metadata = {
        "fixtureId": fixture_id,
        "artifactRoot": artifact_root,
        "promotedAt": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "reviewer": reviewer,
        "reason": reason,
        "sourceReport": str(report_path.resolve()),
        "gitCommit": _git_commit(),
        "verdicts": report.get("verdicts", []),
        "overallPass": report.get("overallPass"),
    }
    (out_dir / "metadata.json").write_text(
        json.dumps(metadata, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    return out_dir


def _git_commit() -> str | None:
    try:
        proc = subprocess.run(
            ["git", "rev-parse", "HEAD"],
            cwd=str(SHARED_EVAL_DIR),
            capture_output=True,
            text=True,
            timeout=2,
        )
    except (OSError, subprocess.SubprocessError):
        return None
    if proc.returncode != 0:
        return None
    return proc.stdout.strip() or None


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Promote run_eval_report into golden baseline layout.")
    parser.add_argument("--report", required=True, help="path to run_eval_report.json")
    parser.add_argument("--baseline-root", default=None, help="defaults to shared/eval/golden_baselines")
    parser.add_argument(
        "--reason",
        default=os.environ.get("BASELINE_PROMOTE_REASON"),
        help="why this run is now the baseline (required; can also use BASELINE_PROMOTE_REASON env)",
    )
    parser.add_argument(
        "--reviewer",
        default=os.environ.get("BASELINE_PROMOTE_REVIEWER"),
        help="who approved (required; can also use BASELINE_PROMOTE_REVIEWER env)",
    )
    args = parser.parse_args(argv)
    if not args.reason:
        parser.error("--reason is required")
    if not args.reviewer:
        parser.error("--reviewer is required")
    out_dir = promote(
        Path(args.report),
        reason=args.reason,
        reviewer=args.reviewer,
        baseline_root=Path(args.baseline_root) if args.baseline_root else None,
    )
    print(f"[promote_baseline] wrote {out_dir}")
    return 0


if __name__ == "__main__":
    sys.exit(main())