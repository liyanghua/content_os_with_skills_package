"""B3.7 — empty / null pointers in ready slots are rejected by validators.

A pointer node must not be {sourceField,sourceRef:None,...} or
{sourceField,sourceRefs:[]}. The blueprint validator's pointer audit must
flag both shapes as contract failures.

The test deep-copies the g1 blueprint to a tmp artifact-root, mutates one
pointer at a time, runs the validator and asserts non-zero exit and a
matching contract message. The original tree is not touched.

Two mutations:
  M1 : promote one ptr's sourceRef to null while keeping sourceField
  M2 : drop sourceRefs entries to []  (when a multi-ref pointer exists)

If no multi-ref pointer is present in this fixture M2 is skipped.
"""
from __future__ import annotations

import copy
import json
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
G1 = ROOT / "projects/wig_bangs_validation/opportunity_tasks/g1_insight_validation"
BP_VALIDATOR = (
    ROOT
    / "skills/reasoning/opportunity-execution-blueprint/scripts/validate_execution_blueprint.py"
)


def _stage(tmp_path: Path) -> Path:
    if not G1.is_dir() or not BP_VALIDATOR.is_file():
        pytest.skip("g1 fixture or blueprint validator missing")
    work = tmp_path / "g1_copy"
    shutil.copytree(G1, work)
    return work


def _run(root: Path) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, str(BP_VALIDATOR), "--artifact-root", str(root)],
        capture_output=True,
        text=True,
    )


def _find_pointer(node, path="$"):
    """yield (parent_dict, key_path) for first ptr that has sourceField+sourceRef."""
    if isinstance(node, dict):
        if "sourceField" in node and "sourceRef" in node and isinstance(node.get("sourceRef"), str):
            yield node, path
        for k, v in node.items():
            yield from _find_pointer(v, f"{path}.{k}")
    elif isinstance(node, list):
        for i, v in enumerate(node):
            yield from _find_pointer(v, f"{path}[{i}]")


def _find_multi_pointer(node, path="$"):
    if isinstance(node, dict):
        refs = node.get("sourceRefs")
        if "sourceField" in node and isinstance(refs, list) and refs:
            yield node, path
        for k, v in node.items():
            yield from _find_multi_pointer(v, f"{path}.{k}")
    elif isinstance(node, list):
        for i, v in enumerate(node):
            yield from _find_multi_pointer(v, f"{path}[{i}]")


def test_baseline_validator_passes(tmp_path: Path):
    work = _stage(tmp_path)
    res = _run(work)
    assert res.returncode == 0, (
        f"baseline g1 blueprint should pass validator\nSTDOUT:{res.stdout[-500:]}\n"
        f"STDERR:{res.stderr[-500:]}"
    )


def test_null_source_ref_is_rejected(tmp_path: Path):
    work = _stage(tmp_path)
    bp_path = work / "blueprints/execution_blueprint.json"
    doc = json.loads(bp_path.read_text(encoding="utf-8"))

    target = next(_find_pointer(doc), None)
    if target is None:
        pytest.skip("no single-ref pointer to mutate")
    node, _ = target
    node["sourceRef"] = None
    bp_path.write_text(json.dumps(doc, ensure_ascii=False, indent=2), encoding="utf-8")

    res = _run(work)
    assert res.returncode != 0, "validator must reject sourceRef=null"
    blob = res.stdout + res.stderr
    assert "sourceRef" in blob and "null" in blob.lower(), (
        f"validator must mention null sourceRef, got:\n{blob[-500:]}"
    )


def test_empty_source_refs_list_is_rejected(tmp_path: Path):
    work = _stage(tmp_path)
    bp_path = work / "blueprints/execution_blueprint.json"
    doc = json.loads(bp_path.read_text(encoding="utf-8"))

    target = next(_find_multi_pointer(doc), None)
    if target is None:
        pytest.skip("no multi-ref pointer present in fixture")
    node, _ = target
    node["sourceRefs"] = []
    bp_path.write_text(json.dumps(doc, ensure_ascii=False, indent=2), encoding="utf-8")

    res = _run(work)
    assert res.returncode != 0, "validator must reject empty sourceRefs"
    blob = res.stdout + res.stderr
    assert "sourceRefs" in blob and "empty" in blob.lower(), (
        f"validator must mention empty sourceRefs, got:\n{blob[-500:]}"
    )