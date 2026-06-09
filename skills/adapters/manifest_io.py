"""manifest_io.py - shared utilities for skill manifest adapters.

Pure stdlib. No PyYAML dependency.

Responsibilities:
  * Load + structurally validate skill_manifest.json against the L0 schema.
  * Split SKILL.md into (frontmatter_text, body_text); merge them back.
  * Emit a minimal YAML subset sufficient for SKILL.md frontmatter and
    openclaw.yaml output (scalars, flow lists, block maps, list of maps).
  * Substitute placeholders ({artifactRoot}, {tenantId}, ...).
  * Iterate skill manifests across content_os/skills/.

Adapters consume these utilities; they never write back into the manifest.
"""
from __future__ import annotations

import json
import os
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Tuple

# ---------------------------------------------------------------------------
# Schema constants

SCHEMA_VERSIONS_SUPPORTED = {"0.1.0"}

SKILL_GROUPS = {
    "core", "reasoning", "strategy", "execution",
    "memory", "sandbox", "onboarding", "orchestrator", "adapters",
}

STAGES = {
    "L0.protocol",
    "L1.collection", "L1.evidence",
    "L2.reasoning", "L2.aggregation",
    "L3.strategy_overlay",
    "L4.score_gate",
    "L5.execution_blueprint", "L5.handoff", "L5.execution",
    "L6.memory", "L6.sandbox",
    "L7.orchestrator",
}

KNOWN_PLACEHOLDERS = {
    "artifactRoot", "tenantId", "tenantRoot",
    "categoryId", "categoryRoot",
    "repoRoot", "ruleDictPath",
    "tenantManifestPath",
}

PATH_SCOPES = {"run-scoped", "tenant-scoped", "repo-scoped", "external"}

OUTPUT_FORMATS = {"json", "md", "markdown", "html", "yaml", "txt", "jsonl"}


# ---------------------------------------------------------------------------
# Errors

class ManifestError(Exception):
    pass


@dataclass
class Issue:
    level: str  # "error" | "warn"
    skillId: str
    field: str
    message: str

    def render(self) -> str:
        return f"[{self.level}] {self.skillId} :: {self.field} -> {self.message}"


# ---------------------------------------------------------------------------
# Loading

def load_manifest(path: os.PathLike | str) -> Dict[str, Any]:
    p = Path(path)
    if not p.is_file():
        raise ManifestError(f"manifest not found: {p}")
    try:
        with p.open("r", encoding="utf-8") as f:
            return json.load(f)
    except json.JSONDecodeError as e:
        raise ManifestError(f"invalid json in {p}: {e}")


def iter_manifests(skills_root: os.PathLike | str) -> Iterable[Tuple[Path, Dict[str, Any]]]:
    root = Path(skills_root)
    for p in sorted(root.glob("**/skill_manifest.json")):
        yield p, load_manifest(p)


# ---------------------------------------------------------------------------
# Validation

_SEMVER_RE = re.compile(r"^\d+\.\d+\.\d+(?:[-+][\w.-]+)?$")


def validate_manifest(data: Dict[str, Any], manifest_path: Path) -> List[Issue]:
    issues: List[Issue] = []
    sid = data.get("skillId") or "<unknown>"
    dir_name = manifest_path.parent.name

    def err(field: str, msg: str) -> None:
        issues.append(Issue("error", sid, field, msg))

    def warn(field: str, msg: str) -> None:
        issues.append(Issue("warn", sid, field, msg))

    sv = data.get("schemaVersion")
    if not sv:
        err("schemaVersion", "required")
    elif sv not in SCHEMA_VERSIONS_SUPPORTED:
        err("schemaVersion", f"unsupported {sv!r}; expected one of {sorted(SCHEMA_VERSIONS_SUPPORTED)}")

    if not data.get("skillId"):
        err("skillId", "required")
    elif data["skillId"] != dir_name:
        err("skillId", f"id {data['skillId']!r} != dir {dir_name!r}")

    grp = data.get("skillGroup")
    if not grp:
        err("skillGroup", "required")
    elif grp not in SKILL_GROUPS:
        err("skillGroup", f"unknown group {grp!r}")

    stg = data.get("stage")
    if not stg:
        err("stage", "required")
    elif stg not in STAGES:
        err("stage", f"unknown stage {stg!r}")

    ver = data.get("version")
    if not ver:
        err("version", "required")
    elif not _SEMVER_RE.match(str(ver)):
        warn("version", f"{ver!r} not semver")

    summary = data.get("summary") or ""
    if not summary:
        err("summary", "required")
    elif len(summary) > 120:
        warn("summary", f"summary length {len(summary)} > 120")

    if not data.get("owner"):
        warn("owner", "missing owner")

    skill_dir = manifest_path.parent
    aliases = set()
    for i, inp in enumerate(data.get("inputs") or []):
        prefix = f"inputs[{i}]"
        alias = inp.get("alias")
        if not alias:
            err(prefix + ".alias", "required")
        else:
            aliases.add(alias)
            if inp.get("type") == "path":
                aliases.add(alias + "Path")
        if "required" not in inp:
            warn(prefix + ".required", "missing required flag")
        ps = inp.get("pathScope")
        if ps and ps not in PATH_SCOPES:
            err(prefix + ".pathScope", f"unknown {ps!r}")
        if ps == "tenant-scoped" and not data.get("tenantAware", False):
            err(prefix + ".pathScope", "tenant-scoped requires tenantAware=true")

    for i, out in enumerate(data.get("outputs") or []):
        prefix = f"outputs[{i}]"
        if not out.get("alias"):
            err(prefix + ".alias", "required")
        if not out.get("relativePath"):
            err(prefix + ".relativePath", "required")
        fmt = out.get("format")
        if fmt and fmt not in OUTPUT_FORMATS:
            warn(prefix + ".format", f"unusual format {fmt!r}")

    extra_keys = set(KNOWN_PLACEHOLDERS) | aliases

    for i, s in enumerate(data.get("scripts") or []):
        prefix = f"scripts[{i}]"
        if not s.get("name"):
            err(prefix + ".name", "required")
        entry = s.get("entry")
        if not entry:
            err(prefix + ".entry", "required")
        elif not (skill_dir / entry).is_file():
            err(prefix + ".entry", f"file missing: {entry}")
        args = s.get("args")
        if args is None:
            err(prefix + ".args", "required (use [] if none)")
        elif not isinstance(args, list):
            err(prefix + ".args", f"expected list, got {type(args).__name__}")
        else:
            for a in args:
                for tok in re.findall(r"\{([^}]+)\}", str(a)):
                    if tok not in extra_keys:
                        err(prefix + ".args", f"unknown placeholder {{{tok}}}")

    rh = data.get("runtimeHints") or {}
    if "hermes" not in rh:
        err("runtimeHints.hermes", "required")
    if "openclaw" not in rh:
        err("runtimeHints.openclaw", "required")

    return issues


# ---------------------------------------------------------------------------
# SKILL.md frontmatter

_FRONTMATTER_RE = re.compile(r"^---\s*\n(.*?)\n---\s*\n", re.DOTALL)


def split_skill_md(text: str) -> Tuple[Optional[str], str]:
    m = _FRONTMATTER_RE.match(text)
    if not m:
        return None, text
    return m.group(1), text[m.end():]


def merge_skill_md(frontmatter_text: str, body: str) -> str:
    fm = frontmatter_text.rstrip("\n")
    body = body.lstrip("\n")
    if body:
        return f"---\n{fm}\n---\n\n{body}"
    return f"---\n{fm}\n---\n"


# ---------------------------------------------------------------------------
# Minimal YAML emitter (subset: scalars, flow lists, block maps, list of maps)

_BARE_RE = re.compile(r"^[A-Za-z0-9_./@-][A-Za-z0-9_./@+-]*$")
_QUOTE_TRIGGERS = {":", "#", ">", "|", "&", "*", "!", "%", "@", "`",
                   "'", '"', "{", "}", "[", "]", ","}


def _emit_scalar(v: Any) -> str:
    if isinstance(v, bool):
        return "true" if v else "false"
    if v is None:
        return "null"
    if isinstance(v, (int, float)):
        return repr(v)
    s = str(v)
    if s == "" or any(c in s for c in _QUOTE_TRIGGERS):
        return json.dumps(s, ensure_ascii=False)
    if not _BARE_RE.match(s):
        return json.dumps(s, ensure_ascii=False)
    return s


def _is_scalar_list(v: Any) -> bool:
    return isinstance(v, list) and all(not isinstance(x, (dict, list)) for x in v)


def emit_yaml(value: Any, indent: int = 0) -> str:
    pad = "  " * indent
    if isinstance(value, dict):
        if not value:
            return f"{pad}{{}}"
        out: List[str] = []
        for k, v in value.items():
            key = _emit_scalar(k)
            if isinstance(v, dict):
                if v:
                    out.append(f"{pad}{key}:")
                    out.append(emit_yaml(v, indent + 1))
                else:
                    out.append(f"{pad}{key}: {{}}")
            elif _is_scalar_list(v):
                inner = ", ".join(_emit_scalar(x) for x in v)
                out.append(f"{pad}{key}: [{inner}]")
            elif isinstance(v, list):
                if not v:
                    out.append(f"{pad}{key}: []")
                else:
                    out.append(f"{pad}{key}:")
                    for item in v:
                        if isinstance(item, dict):
                            inner_yaml = emit_yaml(item, indent + 1).lstrip()
                            first, _, rest = inner_yaml.partition("\n")
                            out.append(f"{pad}  - {first}")
                            for line in rest.splitlines():
                                out.append(f"{pad}  {line}")
                        else:
                            out.append(f"{pad}  - {_emit_scalar(item)}")
            else:
                out.append(f"{pad}{key}: {_emit_scalar(v)}")
        return "\n".join(out)
    if _is_scalar_list(value):
        return "[" + ", ".join(_emit_scalar(x) for x in value) + "]"
    return _emit_scalar(value)


def emit_yaml_doc(data: Dict[str, Any]) -> str:
    return emit_yaml(data) + "\n"


# ---------------------------------------------------------------------------
# Placeholder substitution

_PH_RE = re.compile(r"\{([A-Za-z_][A-Za-z0-9_]*)\}")


def substitute_placeholders(template: str, mapping: Dict[str, str]) -> str:
    def repl(m: re.Match) -> str:
        k = m.group(1)
        if k not in mapping:
            raise ManifestError(f"unresolved placeholder {{{k}}}")
        return str(mapping[k])
    return _PH_RE.sub(repl, template)


def collect_placeholders(template: str) -> List[str]:
    return _PH_RE.findall(template)


# ---------------------------------------------------------------------------
# Minimal YAML parser (subset matching what emit_yaml writes).
#
# Supported:
#   key: scalar
#   key: [a, b, c]              (flow list of scalars)
#   key:                        (block scope: dict or list of scalars)
#     subkey: ...               (one level of nesting)
#     subkey: [a, b]
#   list-of-maps via "  - key: value" lines
#
# Not supported (intentional): multi-line strings, block scalars, anchors,
# tags, complex keys, deeply nested lists.

_FLOW_LIST_RE = re.compile(r"^\[(.*)\]$")


def _parse_scalar(s: str) -> Any:
    s = s.strip()
    if s == "":
        return ""
    if s == "null" or s == "~":
        return None
    if s == "true":
        return True
    if s == "false":
        return False
    if (s.startswith('"') and s.endswith('"')) or (s.startswith("'") and s.endswith("'")):
        try:
            return json.loads(s) if s[0] == '"' else s[1:-1]
        except json.JSONDecodeError:
            return s[1:-1]
    try:
        if "." in s:
            return float(s)
        return int(s)
    except ValueError:
        return s


def _parse_flow_list(s: str) -> List[Any]:
    inner = s.strip()
    m = _FLOW_LIST_RE.match(inner)
    if not m:
        raise ManifestError(f"not a flow list: {inner!r}")
    body = m.group(1).strip()
    if body == "":
        return []
    items: List[Any] = []
    buf, depth, in_str, str_ch = "", 0, False, ""
    for ch in body:
        if in_str:
            buf += ch
            if ch == str_ch:
                in_str = False
            continue
        if ch in ("'", '"'):
            in_str = True
            str_ch = ch
            buf += ch
            continue
        if ch in "[{":
            depth += 1
            buf += ch
            continue
        if ch in "]}":
            depth -= 1
            buf += ch
            continue
        if ch == "," and depth == 0:
            items.append(_parse_scalar(buf))
            buf = ""
            continue
        buf += ch
    if buf.strip() != "":
        items.append(_parse_scalar(buf))
    return items


def _indent_of(line: str) -> int:
    return len(line) - len(line.lstrip(" "))


def parse_yaml(text: str) -> Dict[str, Any]:
    """Parse the YAML subset emit_yaml produces. Returns top-level dict."""
    raw_lines = text.splitlines()
    # Strip blank/comment lines.
    lines: List[Tuple[int, str]] = []
    for ln in raw_lines:
        stripped = ln.strip()
        if not stripped or stripped.startswith("#"):
            continue
        lines.append((_indent_of(ln), ln.rstrip()))

    pos = [0]

    def at_end() -> bool:
        return pos[0] >= len(lines)

    def parse_block(min_indent: int) -> Any:
        # Decide map vs list by looking at first non-eaten line at >= min_indent.
        if at_end():
            return {}
        ind, line = lines[pos[0]]
        if ind < min_indent:
            return {}
        body = line[ind:]
        if body.startswith("- "):
            return parse_list(min_indent)
        return parse_map(min_indent)

    def parse_map(min_indent: int) -> Dict[str, Any]:
        out: Dict[str, Any] = {}
        while not at_end():
            ind, line = lines[pos[0]]
            if ind < min_indent:
                break
            if ind > min_indent:
                raise ManifestError(f"unexpected indent: {line!r}")
            body = line[ind:]
            if body.startswith("- "):
                break
            if ":" not in body:
                raise ManifestError(f"missing ':' in map line: {line!r}")
            key, _, rest = body.partition(":")
            key = _parse_scalar(key.strip())
            rest = rest.strip()
            pos[0] += 1
            if rest == "":
                if at_end():
                    out[key] = {}
                else:
                    nind, _ = lines[pos[0]]
                    if nind > min_indent:
                        out[key] = parse_block(nind)
                    else:
                        out[key] = {}
            elif rest == "{}":
                out[key] = {}
            elif rest == "[]":
                out[key] = []
            elif rest.startswith("["):
                out[key] = _parse_flow_list(rest)
            else:
                out[key] = _parse_scalar(rest)
        return out

    def parse_list(min_indent: int) -> List[Any]:
        out: List[Any] = []
        while not at_end():
            ind, line = lines[pos[0]]
            if ind != min_indent:
                break
            body = line[ind:]
            if not body.startswith("- "):
                break
            tail = body[2:]
            pos[0] += 1
            if tail == "":
                if not at_end():
                    nind, _ = lines[pos[0]]
                    if nind > min_indent:
                        out.append(parse_block(nind))
                    else:
                        out.append(None)
                else:
                    out.append(None)
            elif ":" in tail and not tail.startswith(("[", "{", '"', "'")):
                # Inline map entry. Build a virtual map indented one level deeper.
                k, _, v = tail.partition(":")
                k = _parse_scalar(k.strip())
                v = v.strip()
                item: Dict[str, Any] = {}
                if v == "":
                    pass
                elif v.startswith("["):
                    item[k] = _parse_flow_list(v)
                elif v == "{}":
                    item[k] = {}
                else:
                    item[k] = _parse_scalar(v)
                # Continue consuming additional keys at indent = min_indent + 2.
                while not at_end():
                    nind, nline = lines[pos[0]]
                    if nind != min_indent + 2:
                        break
                    nbody = nline[nind:]
                    if nbody.startswith("- "):
                        break
                    if ":" not in nbody:
                        raise ManifestError(f"unexpected list-map line: {nline!r}")
                    nk, _, nrest = nbody.partition(":")
                    nk = _parse_scalar(nk.strip())
                    nrest = nrest.strip()
                    pos[0] += 1
                    if nrest == "":
                        if not at_end():
                            nnind, _ = lines[pos[0]]
                            if nnind > nind:
                                item[nk] = parse_block(nnind)
                            else:
                                item[nk] = {}
                        else:
                            item[nk] = {}
                    elif nrest == "{}":
                        item[nk] = {}
                    elif nrest == "[]":
                        item[nk] = []
                    elif nrest.startswith("["):
                        item[nk] = _parse_flow_list(nrest)
                    else:
                        item[nk] = _parse_scalar(nrest)
                out.append(item)
            else:
                if tail.startswith("["):
                    out.append(_parse_flow_list(tail))
                else:
                    out.append(_parse_scalar(tail))
        return out

    return parse_map(0)