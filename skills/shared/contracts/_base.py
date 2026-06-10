"""Minimal shared helpers for contracts."""
from __future__ import annotations
from dataclasses import asdict, fields
from typing import Any


def _from_dict(cls, d: dict) -> Any:
    """Tolerant from_dict: ignore unknown keys, use field defaults for missing."""
    if not isinstance(d, dict):
        return cls()
    known = {f.name for f in fields(cls)}
    return cls(**{k: v for k, v in d.items() if k in known})


def _validate_required(obj: Any, required: list[str]) -> list[str]:
    issues: list[str] = []
    for key in required:
        val = getattr(obj, key, None)
        if val is None or val == "" or val == []:
            issues.append(f"missing_required:{key}")
    return issues


def to_dict(obj: Any) -> dict:
    return asdict(obj)