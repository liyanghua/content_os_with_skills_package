#!/usr/bin/env python3
"""LLM-as-judge for business_brief.html.

Calls a Qwen3 model via DashScope OpenAI-compatible endpoint and scores the
brief on 5 rubric dimensions (1-5 scale). Pure stdlib (urllib). Independent of
build_run_eval_report; the result is written to
`<artifactRoot>/eval/llm_judge_result.json` so a future merge step can fold it
into RunEvalReport when wanted.

Cache: keyed by sha256 of the extracted plain-text brief plus model id, stored
under `<artifactRoot>/eval/llm_judge_cache/<hash>.json`.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import sys
import time
import urllib.error
import urllib.request
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

DEFAULT_PROVIDER = "openrouter"
PROVIDER_DEFAULTS: dict[str, dict[str, str]] = {
    "openrouter": {
        "endpoint": "https://openrouter.ai/api/v1/chat/completions",
        "model": "qwen/qwen3-max",
        "key_env": "OPENROUTER_API_KEY",
    },
    "dashscope": {
        "endpoint": "https://dashscope.aliyuncs.com/compatible-mode/v1/chat/completions",
        "model": "qwen3-max",
        "key_env": "DASHSCOPE_API_KEY",
    },
}

RUBRIC_DIMENSIONS = [
    "executive_clarity",
    "action_specificity",
    "evidence_grounding",
    "logical_coherence",
    "neutrality",
]

DIMENSION_DESCRIPTIONS = {
    "executive_clarity": "高管可读性：结论是否一句话讲清，无废话和模糊修饰，5 秒内能抓到要点。",
    "action_specificity": "动作具体度：每条 action 是否可立即执行，含明确执行边界、负责主体和产物形态。",
    "evidence_grounding": "证据接地：核心结论是否引用了具体证据/数据，没有悬空主张。",
    "logical_coherence": "逻辑一致性：痛点 → 机会 → 动作的链条是否通顺，无跳跃和自相矛盾。",
    "neutrality": "中性表达：避免营销腔、夸张词、品牌偏见，使用可证伪的客观陈述。",
}

SCORE_SCALE_HINT = (
    "评分尺度：1=严重不达标，2=明显欠缺，3=及格但有改进空间，4=良好，5=接近完美。"
    "整数分；不要给 0 或 6+。"
)


# ---------------------------------------------------------------------------
# brief loading / text extraction
# ---------------------------------------------------------------------------


def _resolve_brief(root: Path) -> Path | None:
    for cand in ("opportunity/business_brief.html", "business_brief.html"):
        p = root / cand
        if p.exists():
            return p
    return None


def _strip_html(html: str) -> str:
    text = re.sub(r"<script[^>]*>.*?</script>", " ", html, flags=re.DOTALL | re.IGNORECASE)
    text = re.sub(r"<style[^>]*>.*?</style>", " ", text, flags=re.DOTALL | re.IGNORECASE)
    text = re.sub(r"<[^>]+>", " ", text)
    text = re.sub(r"&nbsp;", " ", text)
    text = re.sub(r"&amp;", "&", text)
    text = re.sub(r"&lt;", "<", text)
    text = re.sub(r"&gt;", ">", text)
    text = re.sub(r"&quot;", '"', text)
    text = re.sub(r"\s+", " ", text)
    return text.strip()


def _truncate(text: str, max_chars: int) -> str:
    if len(text) <= max_chars:
        return text
    head = text[: int(max_chars * 0.7)]
    tail = text[-int(max_chars * 0.25) :]
    return f"{head}\n...[省略 {len(text) - len(head) - len(tail)} 字]...\n{tail}"


# ---------------------------------------------------------------------------
# rubric & prompt
# ---------------------------------------------------------------------------


def _build_rubric_block() -> str:
    lines = ["你将对一份商业洞察简报（business brief）的质量进行评分。", "", "评分维度："]
    for i, key in enumerate(RUBRIC_DIMENSIONS, 1):
        lines.append(f"{i}. {key} — {DIMENSION_DESCRIPTIONS[key]}")
    lines.append("")
    lines.append(SCORE_SCALE_HINT)
    lines.append("")
    lines.append("输出要求：严格返回 JSON，不要 markdown 围栏，不要解释。结构：")
    lines.append(
        json.dumps(
            {
                "scores": {k: 0 for k in RUBRIC_DIMENSIONS},
                "rationales": {k: "一句话解释" for k in RUBRIC_DIMENSIONS},
                "topIssues": ["最关键的 1-3 个问题，每条 ≤ 30 字"],
                "overallVerdict": "通过 | 待修订 | 不达标",
            },
            ensure_ascii=False,
            indent=2,
        )
    )
    return "\n".join(lines)


def _build_user_prompt(brief_text: str) -> str:
    return (
        "以下是简报的纯文本内容。请按 system 中的 rubric 给出严格 JSON 评分。\n\n"
        "===== BRIEF START =====\n"
        f"{brief_text}\n"
        "===== BRIEF END ====="
    )


# ---------------------------------------------------------------------------
# DashScope HTTP call (OpenAI-compatible)
# ---------------------------------------------------------------------------


@dataclass
class JudgeCallResult:
    raw_response: dict[str, Any]
    parsed: dict[str, Any]
    parseError: str | None = None
    elapsedMs: int = 0


def _post_dashscope(
    endpoint: str,
    api_key: str,
    model: str,
    system_prompt: str,
    user_prompt: str,
    timeout: float = 90.0,
    extra_headers: dict[str, str] | None = None,
) -> tuple[dict[str, Any], int]:
    payload = {
        "model": model,
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ],
        "temperature": 0.0,
        "response_format": {"type": "json_object"},
    }
    body = json.dumps(payload).encode("utf-8")
    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
    }
    if extra_headers:
        headers.update(extra_headers)
    req = urllib.request.Request(endpoint, data=body, method="POST", headers=headers)
    started = time.time()
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            data = json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        body_text = e.read().decode("utf-8", errors="replace")
        raise SystemExit(f"LLM judge HTTP {e.code}: {body_text}") from e
    except urllib.error.URLError as e:
        raise SystemExit(f"LLM judge URL error: {e.reason}") from e
    elapsed_ms = int((time.time() - started) * 1000)
    return data, elapsed_ms


def _extract_message_content(resp: dict[str, Any]) -> str | None:
    choices = resp.get("choices") or []
    if not choices:
        return None
    msg = choices[0].get("message") if isinstance(choices[0], dict) else None
    if isinstance(msg, dict):
        return msg.get("content")
    return None


def _parse_judge_json(content: str | None) -> tuple[dict[str, Any] | None, str | None]:
    if not content:
        return None, "empty content"
    text = content.strip()
    if text.startswith("```"):
        text = re.sub(r"^```[a-zA-Z]*\n?", "", text)
        text = re.sub(r"\n?```\s*$", "", text)
    try:
        return json.loads(text), None
    except json.JSONDecodeError as e:
        m = re.search(r"\{.*\}", text, flags=re.DOTALL)
        if m:
            try:
                return json.loads(m.group(0)), None
            except json.JSONDecodeError:
                pass
        return None, f"json decode failed: {e}"


# ---------------------------------------------------------------------------
# orchestrator
# ---------------------------------------------------------------------------


@dataclass
class JudgeRecord:
    schemaVersion: str = "0.1.0"
    artifactRoot: str = ""
    briefPath: str = ""
    model: str = ""
    endpoint: str = ""
    createdAt: str = ""
    cacheKey: str = ""
    cacheHit: bool = False
    elapsedMs: int = 0
    scores: dict[str, int] = field(default_factory=dict)
    rationales: dict[str, str] = field(default_factory=dict)
    topIssues: list[str] = field(default_factory=list)
    overallVerdict: str = ""
    averageScore: float = 0.0
    parseError: str | None = None
    rawResponse: dict[str, Any] | None = None


def _hash_inputs(brief_text: str, model: str) -> str:
    h = hashlib.sha256()
    h.update(model.encode("utf-8"))
    h.update(b"|")
    h.update(brief_text.encode("utf-8"))
    return h.hexdigest()


def _avg(scores: dict[str, Any]) -> float:
    nums = [v for v in scores.values() if isinstance(v, (int, float))]
    if not nums:
        return 0.0
    return round(sum(nums) / len(nums), 4)


def run_judge(
    artifact_root: Path,
    *,
    model: str,
    api_key: str,
    endpoint: str,
    use_cache: bool,
    max_chars: int,
    extra_headers: dict[str, str] | None = None,
) -> JudgeRecord:
    brief = _resolve_brief(artifact_root)
    if brief is None:
        raise SystemExit(f"no business_brief.html under {artifact_root}")

    html = brief.read_text(encoding="utf-8")
    plain = _strip_html(html)
    plain_truncated = _truncate(plain, max_chars=max_chars)
    cache_key = _hash_inputs(plain_truncated, model)

    cache_dir = artifact_root / "eval" / "llm_judge_cache"
    cache_path = cache_dir / f"{cache_key}.json"

    record = JudgeRecord(
        artifactRoot=str(artifact_root),
        briefPath=str(brief.relative_to(artifact_root)),
        model=model,
        endpoint=endpoint,
        createdAt=datetime.now(timezone.utc).isoformat(timespec="seconds"),
        cacheKey=cache_key,
    )

    if use_cache and cache_path.exists():
        cached = json.loads(cache_path.read_text(encoding="utf-8"))
        record.cacheHit = True
        record.scores = cached.get("scores") or {}
        record.rationales = cached.get("rationales") or {}
        record.topIssues = cached.get("topIssues") or []
        record.overallVerdict = cached.get("overallVerdict") or ""
        record.averageScore = _avg(record.scores)
        record.elapsedMs = 0
        record.rawResponse = cached.get("rawResponse")
        return record

    system_prompt = _build_rubric_block()
    user_prompt = _build_user_prompt(plain_truncated)
    raw, elapsed = _post_dashscope(
        endpoint=endpoint,
        api_key=api_key,
        model=model,
        system_prompt=system_prompt,
        user_prompt=user_prompt,
        extra_headers=extra_headers,
    )
    content = _extract_message_content(raw)
    parsed, err = _parse_judge_json(content)

    record.elapsedMs = elapsed
    record.rawResponse = raw
    if err or not isinstance(parsed, dict):
        record.parseError = err or "non-dict json"
        return record

    scores_raw = parsed.get("scores") or {}
    scores = {k: int(scores_raw.get(k)) for k in RUBRIC_DIMENSIONS if isinstance(scores_raw.get(k), (int, float))}
    record.scores = scores
    record.rationales = {k: str(v) for k, v in (parsed.get("rationales") or {}).items() if isinstance(v, str)}
    record.topIssues = [str(x) for x in (parsed.get("topIssues") or []) if isinstance(x, str)]
    record.overallVerdict = str(parsed.get("overallVerdict") or "")
    record.averageScore = _avg(record.scores)

    if use_cache:
        cache_dir.mkdir(parents=True, exist_ok=True)
        cache_payload = {
            "scores": record.scores,
            "rationales": record.rationales,
            "topIssues": record.topIssues,
            "overallVerdict": record.overallVerdict,
            "rawResponse": record.rawResponse,
            "model": model,
            "cachedAt": record.createdAt,
        }
        cache_path.write_text(
            json.dumps(cache_payload, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
    return record


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="LLM-as-judge for business_brief.html.")
    parser.add_argument("--artifact-root", required=True)
    parser.add_argument(
        "--provider",
        choices=sorted(PROVIDER_DEFAULTS.keys()),
        default=os.environ.get("LLM_JUDGE_PROVIDER", DEFAULT_PROVIDER),
        help="LLM provider; selects default endpoint/model/key env",
    )
    parser.add_argument("--model", default=None, help="override model id (provider-specific)")
    parser.add_argument("--api-key", default=None, help="override API key (else read from provider env)")
    parser.add_argument("--endpoint", default=None, help="override chat completions endpoint")
    parser.add_argument("--no-cache", action="store_true")
    parser.add_argument("--max-chars", type=int, default=12000, help="brief 文本注入上限")
    parser.add_argument("--out", default=None)
    parser.add_argument("--strict", action="store_true", help="解析失败或 verdict=不达标时退出码非零")
    parser.add_argument(
        "--openrouter-referer",
        default=os.environ.get("OPENROUTER_REFERER", "https://content-os.local/eval"),
        help="HTTP-Referer header for OpenRouter (recommended)",
    )
    parser.add_argument(
        "--openrouter-title",
        default=os.environ.get("OPENROUTER_TITLE", "content-os brief judge"),
        help="X-Title header for OpenRouter (recommended)",
    )
    args = parser.parse_args(argv)

    provider_cfg = PROVIDER_DEFAULTS[args.provider]
    model = args.model or os.environ.get("LLM_JUDGE_MODEL") or provider_cfg["model"]
    endpoint = args.endpoint or os.environ.get("LLM_JUDGE_ENDPOINT") or provider_cfg["endpoint"]
    api_key = args.api_key or os.environ.get(provider_cfg["key_env"])
    if not api_key:
        parser.error(f"API key missing: set {provider_cfg['key_env']} or pass --api-key")

    extra_headers: dict[str, str] = {}
    if args.provider == "openrouter":
        if args.openrouter_referer:
            extra_headers["HTTP-Referer"] = args.openrouter_referer
        if args.openrouter_title:
            extra_headers["X-Title"] = args.openrouter_title

    root = Path(args.artifact_root).resolve()
    if not root.is_dir():
        print(f"[run_llm_judge] artifactRoot not found: {root}", file=sys.stderr)
        return 2

    record = run_judge(
        root,
        model=model,
        api_key=api_key,
        endpoint=endpoint,
        use_cache=not args.no_cache,
        max_chars=args.max_chars,
        extra_headers=extra_headers or None,
    )

    out_path = Path(args.out) if args.out else (root / "eval" / "llm_judge_result.json")
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(asdict(record), ensure_ascii=False, indent=2), encoding="utf-8")

    summary_parts = [
        f"cacheHit={record.cacheHit}",
        f"avg={record.averageScore}",
        f"verdict={record.overallVerdict or 'n/a'}",
    ]
    if record.parseError:
        summary_parts.append(f"parseError={record.parseError}")
    print(f"[run_llm_judge] wrote {out_path}  " + "  ".join(summary_parts))

    if args.strict:
        if record.parseError:
            return 1
        if record.overallVerdict and "不达标" in record.overallVerdict:
            return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())