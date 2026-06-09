#!/usr/bin/env python3
"""Write a separate polished version of the opportunity reasoning report.

The polish layer only rewrites text from presentationViewV2. It must not add
new opportunities, actions, gaps, scores, rankings, or evidence.
"""

from __future__ import annotations

import argparse
import hashlib
import html
import json
import os
import sys
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, NamedTuple


PROMPT_VERSION = "opportunity_reasoning_report_polish_v2"


class ProviderConfig(NamedTuple):
    provider: str
    model: str
    base_url: str
    api_key_env: str


def provider_config(provider: str, model: str | None, base_url: str | None, api_key_env: str | None) -> ProviderConfig:
    if provider == "qwen":
        return ProviderConfig(
            provider=provider,
            model=model or os.getenv("QWEN_MODEL") or "qwen3.7-max",
            base_url=(base_url or os.getenv("QWEN_BASE_URL") or "https://dashscope.aliyuncs.com/compatible-mode/v1").rstrip("/"),
            api_key_env=api_key_env or "DASHSCOPE_API_KEY",
        )
    if provider == "deepseek":
        return ProviderConfig(
            provider=provider,
            model=model or os.getenv("DEEPSEEK_MODEL") or "deepseek-v4-pro",
            base_url=(base_url or os.getenv("DEEPSEEK_BASE_URL") or "https://api.deepseek.com").rstrip("/"),
            api_key_env=api_key_env or "DEEPSEEK_API_KEY",
        )
    return ProviderConfig(provider=provider, model="fake-polisher" if provider == "fake" else "none", base_url="", api_key_env="")


def load_json(path: Path) -> dict[str, Any]:
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise ValueError(f"{path}: root must be object")
    return data


def write_json(path: Path, data: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def write_text(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def digest_report(report: dict[str, Any]) -> str:
    payload = json.dumps(report, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(payload).hexdigest()


def as_list(value: Any) -> list[Any]:
    return value if isinstance(value, list) else []


def polish_text(value: Any, provider: str) -> str:
    text = str(value or "").strip()
    if not text:
        return ""
    if provider == "fake":
        return f"POLISHED｜{text}"
    return text


def polish_list(values: Any, provider: str) -> list[str]:
    return [polish_text(item, provider) for item in as_list(values) if str(item or "").strip()]


def base_polished_presentation(presentation: dict[str, Any], provider: str) -> dict[str, Any]:
    scenario = presentation.get("scenarioCard") if isinstance(presentation.get("scenarioCard"), dict) else {}
    opportunity = presentation.get("opportunityCard") if isinstance(presentation.get("opportunityCard"), dict) else {}
    actions = [item for item in as_list(presentation.get("actionCards")) if isinstance(item, dict)]
    secondary_actions = [item for item in as_list(presentation.get("secondaryActionCards")) if isinstance(item, dict)]
    def action_payload(action: dict[str, Any]) -> dict[str, Any]:
        return {
            "title": polish_text(action.get("title"), provider),
            "status": str(action.get("status") or ""),
            "targetObject": polish_text(action.get("targetObject"), provider),
            "targetAudience": polish_text(action.get("targetAudience"), provider),
            "expressionFocus": polish_text(action.get("expressionFocus"), provider),
            "actionSummary": polish_text(action.get("actionSummary"), provider),
            "concreteSteps": polish_list(action.get("concreteSteps"), provider),
            "sourcePath": polish_text(action.get("sourcePath"), provider),
            "gapSolved": polish_list(action.get("gapSolved"), provider),
            "validationMetric": polish_text(action.get("validationMetric"), provider),
        }
    return {
        "scenarioCard": {
            "title": polish_text(scenario.get("title") or "场景卡", provider),
            "summary": polish_text(scenario.get("summary"), provider),
            "who": polish_text(scenario.get("who"), provider),
            "trigger": polish_text(scenario.get("trigger"), provider),
            "useContext": polish_text(scenario.get("useContext"), provider),
            "constraints": polish_text(scenario.get("constraints"), provider),
            "desiredOutcome": polish_text(scenario.get("desiredOutcome"), provider),
            "proofStandard": polish_text(scenario.get("proofStandard"), provider),
        },
        "opportunityCard": {
            "title": polish_text(opportunity.get("title") or "机会卡", provider),
            "what": polish_text(opportunity.get("what"), provider),
            "howItCame": polish_text(opportunity.get("howItCame"), provider),
            "whyWorthDoing": polish_text(opportunity.get("whyWorthDoing"), provider),
            "reasoningLines": polish_list(opportunity.get("reasoningLines"), provider),
            "keyEvidence": polish_list(opportunity.get("keyEvidence"), provider),
            "gapSummary": polish_list(opportunity.get("gapSummary"), provider),
        },
        "actionCards": [action_payload(action) for action in actions],
        "secondaryActionCards": [action_payload(action) for action in secondary_actions],
    }


def build_prompt_payload(chain: dict[str, Any]) -> dict[str, Any]:
    presentation = chain.get("presentationViewV2") if isinstance(chain.get("presentationViewV2"), dict) else {}
    return {
        "opportunityId": chain.get("opportunityId"),
        "title": chain.get("title"),
        "presentationViewV2": presentation,
        "constraints": [
            "只能改写表达，不能新增事实、商品、动作、指标、机会、GAP、score、ranking 或证据。",
            "保留 actionCards 数量、顺序、标题、状态、目标对象和来源路径。",
            "blocked 动作不能假装可执行，只能写补证据任务和验收方式。",
            "输出必须是 JSON object，不要 markdown，不要解释。",
        ],
    }


def llm_messages(chain: dict[str, Any]) -> list[dict[str, str]]:
    payload = build_prompt_payload(chain)
    return [
        {
            "role": "system",
            "content": (
                "你是面向电商业务负责人的机会洞察报告编辑。"
                "你的任务是在不新增事实的前提下，把确定性 presentationViewV2 改写成更清晰、更凝练、更业务化的报告。"
                "只能使用输入 JSON 中已有的信息。"
            ),
        },
        {
            "role": "user",
            "content": (
                "请输出同结构 JSON，字段包括 title、presentationViewV2.scenarioCard、"
                "presentationViewV2.opportunityCard、presentationViewV2.actionCards、"
                "presentationViewV2.secondaryActionCards。"
                "actionCards 必须保持原数量、顺序、title、status、targetObject、sourcePath 不变。"
                "\n\n输入：\n"
                + json.dumps(payload, ensure_ascii=False, indent=2)
            ),
        },
    ]


def call_openai_compatible_chat(config: ProviderConfig, messages: list[dict[str, str]], timeout_sec: int) -> str:
    api_key = os.getenv(config.api_key_env)
    if not api_key:
        raise RuntimeError(f"missing API key env var: {config.api_key_env}")
    body = {
        "model": config.model,
        "messages": messages,
        "temperature": 0.2,
        "response_format": {"type": "json_object"},
    }
    if config.provider == "deepseek" and config.model.startswith("deepseek-v4"):
        body["thinking"] = {"type": "enabled"}
        body["reasoning_effort"] = "medium"
    request = urllib.request.Request(
        f"{config.base_url}/chat/completions",
        data=json.dumps(body, ensure_ascii=False).encode("utf-8"),
        headers={
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(request, timeout=timeout_sec) as response:
            payload = json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode("utf-8", errors="replace")
        raise RuntimeError(f"{config.provider} API HTTP {exc.code}: {detail[:800]}") from exc
    except urllib.error.URLError as exc:
        raise RuntimeError(f"{config.provider} API network error: {exc.reason}") from exc
    choices = payload.get("choices") if isinstance(payload, dict) else None
    if not choices or not isinstance(choices[0], dict):
        raise RuntimeError(f"{config.provider} API response missing choices")
    message = choices[0].get("message") if isinstance(choices[0].get("message"), dict) else {}
    content = message.get("content")
    if not isinstance(content, str) or not content.strip():
        raise RuntimeError(f"{config.provider} API response missing message content")
    return content


def parse_llm_json(content: str) -> dict[str, Any]:
    text = content.strip()
    if text.startswith("```"):
        lines = text.splitlines()
        if lines and lines[0].startswith("```"):
            lines = lines[1:]
        if lines and lines[-1].startswith("```"):
            lines = lines[:-1]
        text = "\n".join(lines).strip()
    if not text.startswith("{"):
        start = text.find("{")
        end = text.rfind("}")
        if start >= 0 and end > start:
            text = text[start : end + 1]
    data = json.loads(text)
    if not isinstance(data, dict):
        raise ValueError("LLM output must be a JSON object")
    return data


def pick_text(candidate: Any, fallback: Any) -> str:
    text = str(candidate or "").strip()
    return text if text else str(fallback or "").strip()


def pick_list(candidate: Any, fallback: Any, limit: int = 8) -> list[str]:
    values = [str(item).strip() for item in as_list(candidate) if str(item or "").strip()]
    if values:
        return values[:limit]
    return [str(item).strip() for item in as_list(fallback) if str(item or "").strip()][:limit]


def merge_llm_action(source: dict[str, Any], llm: dict[str, Any] | None) -> dict[str, Any]:
    llm = llm if isinstance(llm, dict) else {}
    return {
        "title": str(source.get("title") or ""),
        "status": str(source.get("status") or ""),
        "targetObject": str(source.get("targetObject") or ""),
        "targetAudience": pick_text(llm.get("targetAudience"), source.get("targetAudience")),
        "expressionFocus": pick_text(llm.get("expressionFocus"), source.get("expressionFocus")),
        "actionSummary": pick_text(llm.get("actionSummary"), source.get("actionSummary")),
        "concreteSteps": pick_list(llm.get("concreteSteps"), source.get("concreteSteps")),
        "sourcePath": str(source.get("sourcePath") or ""),
        "gapSolved": pick_list(llm.get("gapSolved"), source.get("gapSolved"), limit=4),
        "validationMetric": pick_text(llm.get("validationMetric"), source.get("validationMetric")),
    }


def merge_llm_presentation(source: dict[str, Any], llm_doc: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    source_pv = source.get("presentationViewV2") if isinstance(source.get("presentationViewV2"), dict) else {}
    llm_pv = llm_doc.get("presentationViewV2") if isinstance(llm_doc.get("presentationViewV2"), dict) else {}
    src_scenario = source_pv.get("scenarioCard") if isinstance(source_pv.get("scenarioCard"), dict) else {}
    src_opp = source_pv.get("opportunityCard") if isinstance(source_pv.get("opportunityCard"), dict) else {}
    llm_scenario = llm_pv.get("scenarioCard") if isinstance(llm_pv.get("scenarioCard"), dict) else {}
    llm_opp = llm_pv.get("opportunityCard") if isinstance(llm_pv.get("opportunityCard"), dict) else {}
    src_actions = [item for item in as_list(source_pv.get("actionCards")) if isinstance(item, dict)]
    src_secondary = [item for item in as_list(source_pv.get("secondaryActionCards")) if isinstance(item, dict)]
    llm_actions = [item for item in as_list(llm_pv.get("actionCards")) if isinstance(item, dict)]
    llm_secondary = [item for item in as_list(llm_pv.get("secondaryActionCards")) if isinstance(item, dict)]
    title = pick_text(llm_doc.get("title"), source.get("title"))
    return title, {
        "scenarioCard": {
            "title": pick_text(llm_scenario.get("title"), src_scenario.get("title") or "场景卡"),
            "summary": pick_text(llm_scenario.get("summary"), src_scenario.get("summary")),
            "who": pick_text(llm_scenario.get("who"), src_scenario.get("who")),
            "trigger": pick_text(llm_scenario.get("trigger"), src_scenario.get("trigger")),
            "useContext": pick_text(llm_scenario.get("useContext"), src_scenario.get("useContext")),
            "constraints": pick_text(llm_scenario.get("constraints"), src_scenario.get("constraints")),
            "desiredOutcome": pick_text(llm_scenario.get("desiredOutcome"), src_scenario.get("desiredOutcome")),
            "proofStandard": pick_text(llm_scenario.get("proofStandard"), src_scenario.get("proofStandard")),
            "personaSummary": pick_text(llm_scenario.get("personaSummary"), src_scenario.get("personaSummary")),
        },
        "opportunityCard": {
            "title": pick_text(llm_opp.get("title"), src_opp.get("title") or "机会卡"),
            "what": pick_text(llm_opp.get("what"), src_opp.get("what")),
            "howItCame": pick_text(llm_opp.get("howItCame"), src_opp.get("howItCame")),
            "whyWorthDoing": pick_text(llm_opp.get("whyWorthDoing"), src_opp.get("whyWorthDoing")),
            "reasoningLines": pick_list(llm_opp.get("reasoningLines"), src_opp.get("reasoningLines")),
            "keyEvidence": pick_list(llm_opp.get("keyEvidence"), src_opp.get("keyEvidence")),
            "gapSummary": pick_list(llm_opp.get("gapSummary"), src_opp.get("gapSummary")),
        },
        "actionCards": [
            merge_llm_action(source_action, llm_actions[idx] if idx < len(llm_actions) else None)
            for idx, source_action in enumerate(src_actions)
        ],
        "secondaryActionCards": [
            merge_llm_action(source_action, llm_secondary[idx] if idx < len(llm_secondary) else None)
            for idx, source_action in enumerate(src_secondary)
        ],
    }


def polish_presentation(
    chain: dict[str, Any],
    provider: str,
    config: ProviderConfig,
    timeout_sec: int,
) -> tuple[str, dict[str, Any]]:
    source_presentation = chain.get("presentationViewV2") if isinstance(chain.get("presentationViewV2"), dict) else {}
    if provider in {"fake", "none"}:
        return polish_text(chain.get("title"), provider), base_polished_presentation(source_presentation, provider)
    source = {
        "title": chain.get("title"),
        "presentationViewV2": base_polished_presentation(source_presentation, "none"),
    }
    content = call_openai_compatible_chat(config, llm_messages(source), timeout_sec)
    llm_doc = parse_llm_json(content)
    return merge_llm_presentation(source, llm_doc)


def build_polished_report(report: dict[str, Any], provider: str, config: ProviderConfig, timeout_sec: int) -> dict[str, Any]:
    chains: list[dict[str, Any]] = []
    for chain in as_list(report.get("opportunityChains")):
        if not isinstance(chain, dict):
            continue
        title, presentation = polish_presentation(chain, provider, config, timeout_sec)
        chains.append(
            {
                "opportunityId": str(chain.get("opportunityId") or ""),
                "title": title,
                "presentationViewV2": presentation,
            }
        )
    return {
        "taskId": report.get("taskId"),
        "skillName": "opportunity-reasoning-report-polished",
        "createdAt": datetime.now(timezone.utc).isoformat(),
        "sourceReportRef": "opportunity/reasoning_card_report.json",
        "inputDigestHash": digest_report(report),
        "polishPromptVersion": PROMPT_VERSION,
        "provider": provider,
        "model": config.model,
        "opportunityCount": len(chains),
        "opportunityChains": chains,
    }


def render_markdown(polished: dict[str, Any]) -> str:
    lines = [f"# 机会推理卡片报告（润色版） — {polished.get('taskId')}", ""]
    for chain in as_list(polished.get("opportunityChains")):
        if not isinstance(chain, dict):
            continue
        pv = chain.get("presentationViewV2") if isinstance(chain.get("presentationViewV2"), dict) else {}
        scenario = pv.get("scenarioCard") if isinstance(pv.get("scenarioCard"), dict) else {}
        opportunity = pv.get("opportunityCard") if isinstance(pv.get("opportunityCard"), dict) else {}
        lines.extend(["## " + str(chain.get("title") or chain.get("opportunityId")), "", "### 场景卡", ""])
        lines.append(str(scenario.get("summary") or ""))
        if scenario.get("personaSummary"):
            lines.append(f"- 人群画像：{scenario.get('personaSummary')}")
        if scenario.get("desiredOutcome"):
            lines.append(f"- 期望结果：{scenario.get('desiredOutcome')}")
        if scenario.get("proofStandard"):
            lines.append(f"- 证明标准：{scenario.get('proofStandard')}")
        lines.append("")
        lines.extend(["### 机会卡", ""])
        lines.append(str(opportunity.get("what") or ""))
        for item in as_list(opportunity.get("reasoningLines")):
            lines.append(f"- {item}")
        lines.extend(["", "### 动作卡", ""])
        for action in as_list(pv.get("actionCards")):
            if not isinstance(action, dict):
                continue
            lines.append(f"- **{action.get('title')}**：{action.get('actionSummary')}")
            for step in as_list(action.get("concreteSteps"))[:6]:
                lines.append(f"  - {step}")
        lines.append("")
        secondary = [item for item in as_list(pv.get("secondaryActionCards")) if isinstance(item, dict)]
        if secondary:
            lines.extend(["### 更多备选动作", ""])
            for action in secondary:
                lines.append(f"- **{action.get('title')}**：{action.get('actionSummary')}")
            lines.append("")
    return "\n".join(lines)


def render_html(polished: dict[str, Any]) -> str:
    def esc(value: Any) -> str:
        return html.escape(str(value or ""), quote=True)

    def list_html(values: Any) -> str:
        items = [str(item) for item in as_list(values) if str(item or "").strip()]
        return "<ul>" + "".join(f"<li>{esc(item)}</li>" for item in items[:8]) + "</ul>" if items else ""

    parts: list[str] = []
    for chain in as_list(polished.get("opportunityChains")):
        if not isinstance(chain, dict):
            continue
        pv = chain.get("presentationViewV2") if isinstance(chain.get("presentationViewV2"), dict) else {}
        scenario = pv.get("scenarioCard") if isinstance(pv.get("scenarioCard"), dict) else {}
        opportunity = pv.get("opportunityCard") if isinstance(pv.get("opportunityCard"), dict) else {}
        actions = [item for item in as_list(pv.get("actionCards")) if isinstance(item, dict)]
        secondary_actions = [item for item in as_list(pv.get("secondaryActionCards")) if isinstance(item, dict)]
        action_html = "".join(
            "<article class=\"card\">"
            f"<h3>{esc(action.get('title'))}</h3>"
            f"<p>{esc(action.get('actionSummary'))}</p>"
            f"<p><strong>针对对象：</strong>{esc(action.get('targetObject'))}</p>"
            f"{list_html(action.get('concreteSteps'))}"
            f"<p><strong>验收：</strong>{esc(action.get('validationMetric'))}</p>"
            "</article>"
            for action in actions
        )
        secondary_html = "".join(
            "<article class=\"secondary-card\">"
            f"<h3>{esc(action.get('title'))}</h3>"
            f"<p>{esc(action.get('actionSummary'))}</p>"
            "</article>"
            for action in secondary_actions
        )
        secondary_section = (
            "<details class=\"secondary-actions\"><summary>更多备选动作</summary>"
            f"<div class=\"grid\">{secondary_html}</div></details>"
            if secondary_html else ""
        )
        parts.append(
            "<article class=\"chain\">"
            f"<h1>{esc(chain.get('title'))}</h1>"
            "<section><h2>场景卡</h2>"
            f"<p>{esc(scenario.get('summary'))}</p>"
            f"<dl><dt>人群画像</dt><dd>{esc(scenario.get('personaSummary'))}</dd>"
            f"<dt>期望结果</dt><dd>{esc(scenario.get('desiredOutcome'))}</dd>"
            f"<dt>证明标准</dt><dd>{esc(scenario.get('proofStandard'))}</dd></dl></section>"
            "<section><h2>机会卡</h2>"
            f"<p>{esc(opportunity.get('what'))}</p>{list_html(opportunity.get('reasoningLines'))}</section>"
            f"<section><h2>动作卡</h2><div class=\"grid\">{action_html}</div>{secondary_section}</section>"
            "<details class=\"technical-trace\"><summary>润色溯源</summary>"
            f"<pre>{esc(json.dumps({'sourceReportRef': polished.get('sourceReportRef'), 'inputDigestHash': polished.get('inputDigestHash'), 'provider': polished.get('provider'), 'model': polished.get('model')}, ensure_ascii=False, indent=2))}</pre>"
            "</details></article>"
        )
    return (
        "<!doctype html><html lang=\"zh-CN\"><head><meta charset=\"utf-8\">"
        "<meta name=\"viewport\" content=\"width=device-width, initial-scale=1\">"
        "<title>机会推理卡片报告（润色版）</title>"
        "<style>body{margin:0;background:#f7f9fb;color:#172026;font-family:-apple-system,BlinkMacSystemFont,'Segoe UI','PingFang SC','Microsoft YaHei',sans-serif;line-height:1.58}main{max-width:1120px;margin:0 auto;padding:28px 20px 64px}.chain{background:#fff;border:1px solid #dbe3ea;border-radius:8px;padding:22px;margin:20px 0}h1{font-size:28px}h2{font-size:20px}dl{display:grid;grid-template-columns:96px 1fr;gap:8px 12px}dt{font-weight:700;color:#384652}dd{margin:0}.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(280px,1fr));gap:14px}.card,.secondary-card{border:1px solid #dbe3ea;border-radius:8px;padding:14px;background:#fff}.secondary-card{background:#fbfcfd}details{margin-top:20px;border:1px dashed #dbe3ea;border-radius:8px;padding:12px}summary{cursor:pointer;color:#61707d}pre{white-space:pre-wrap;overflow:auto}</style>"
        "</head><body><main><h1>机会推理卡片报告（润色版）</h1>"
        f"{''.join(parts)}</main></body></html>"
    )


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Polish opportunity reasoning card report")
    parser.add_argument("--artifact-root", required=True, type=Path)
    parser.add_argument("--provider", default="fake", choices=["fake", "none", "qwen", "deepseek"])
    parser.add_argument("--model", default=None, help="Override model id, e.g. qwen3.7-max or a DeepSeek model enabled for your account")
    parser.add_argument("--base-url", default=None, help="Override OpenAI-compatible base URL")
    parser.add_argument("--api-key-env", default=None, help="Override env var that stores the API key")
    parser.add_argument("--timeout-sec", default=90, type=int)
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    source_path = args.artifact_root / "opportunity/reasoning_card_report.json"
    if not source_path.exists():
        print("ERROR: missing opportunity/reasoning_card_report.json", file=sys.stderr)
        sys.exit(1)
    report = load_json(source_path)
    config = provider_config(args.provider, args.model, args.base_url, args.api_key_env)
    try:
        polished = build_polished_report(report, args.provider, config, args.timeout_sec)
    except (RuntimeError, json.JSONDecodeError, ValueError) as exc:
        print(f"ERROR: polish failed: {exc}", file=sys.stderr)
        sys.exit(1)
    out_dir = args.artifact_root / "opportunity"
    write_json(out_dir / "reasoning_card_report_polished.json", polished)
    write_text(out_dir / "reasoning_card_report_polished.md", render_markdown(polished))
    write_text(out_dir / "reasoning_card_report_polished.html", render_html(polished))
    print(f"OK  wrote {out_dir / 'reasoning_card_report_polished.json'}")
    print(f"OK  wrote {out_dir / 'reasoning_card_report_polished.md'}")
    print(f"OK  wrote {out_dir / 'reasoning_card_report_polished.html'}")


if __name__ == "__main__":
    main()
