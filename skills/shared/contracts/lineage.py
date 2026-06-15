"""Shared lineage helpers for generated artifacts."""

from __future__ import annotations

from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from hashlib import sha256
from pathlib import Path
from typing import Any, Iterable


@dataclass(frozen=True)
class UpstreamRef:
    path: str
    sha256: str
    generatedAt: str
    artifactType: str


@dataclass(frozen=True)
class Lineage:
    upstream: list[UpstreamRef]


def file_sha256(path: Path) -> str:
    digest = sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def artifact_type_for(path: Path) -> str:
    name = path.name
    if name.endswith(".json"):
        return name[:-5]
    if "." in name:
        return name.rsplit(".", 1)[0]
    return name


def display_path(path: Path, artifact_root: Path | None = None) -> str:
    resolved = path.resolve()
    if artifact_root is not None:
        try:
            return str(resolved.relative_to(artifact_root.resolve()))
        except ValueError:
            pass
    return str(path)


def upstream_ref(path: Path, artifact_root: Path | None = None) -> UpstreamRef | None:
    if not path.exists() or not path.is_file():
        return None
    stat = path.stat()
    return UpstreamRef(
        path=display_path(path, artifact_root),
        sha256=file_sha256(path),
        generatedAt=datetime.fromtimestamp(stat.st_mtime, tz=timezone.utc).isoformat(),
        artifactType=artifact_type_for(path),
    )


def build_lineage(
    upstream_paths: Iterable[Path | str | None],
    *,
    artifact_root: Path | None = None,
) -> dict[str, Any]:
    refs: list[UpstreamRef] = []
    seen: set[str] = set()
    for item in upstream_paths:
        if item in (None, ""):
            continue
        ref = upstream_ref(Path(item), artifact_root)
        if ref is None or ref.path in seen:
            continue
        seen.add(ref.path)
        refs.append(ref)
    return asdict(Lineage(upstream=refs))


def with_lineage(
    payload: dict[str, Any],
    upstream_paths: Iterable[Path | str | None],
    *,
    artifact_root: Path | None = None,
) -> dict[str, Any]:
    payload["lineage"] = build_lineage(upstream_paths, artifact_root=artifact_root)
    return payload
