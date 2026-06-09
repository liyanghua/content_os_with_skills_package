#!/usr/bin/env python3
"""Build a business-readable taste layer for insight-report outputs.

This adapter is presentation-only. It preserves insight judgements and source
refs, and intentionally does not emit opportunity ranking, scoring, or gate
decisions.
"""

from __future__ import annotations

import argparse
import html
import json
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


def load_json(path: Path) -> dict[str, Any]:
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise ValueError(f"{path}: root must be object")
    return data


def write_text(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def compact_refs(refs: Any, limit: int = 8) -> str:
    if not isinstance(refs, list) or not refs:
        return "无"
    values = [str(ref) for ref in refs if ref]
    if len(values) <= limit:
        return ", ".join(values)
    return ", ".join(values[:limit]) + f" 等 {len(values)} 条"


def signal_refs(thread: dict[str, Any]) -> list[str]:
    refs: list[str] = []
    for key in (
        "linkedDemandSignalIds",
        "linkedTrendSignalIds",
        "linkedVisualPromiseIds",
        "linkedShelfSignalIds",
        "signalRefs",
    ):
        value = thread.get(key)
        if isinstance(value, list):
            refs.extend(str(item) for item in value if item)
    seen: set[str] = set()
    out: list[str] = []
    for ref in refs:
        if ref not in seen:
            seen.add(ref)
            out.append(ref)
    return out


def render_markdown(report: dict[str, Any]) -> str:
    summary = report.get("executiveSummary") or {}
    coverage = report.get("evidenceCoverage") or {}
    threads = [t for t in (report.get("insightThreads") or []) if isinstance(t, dict)]
    gaps = [str(g) for g in (report.get("evidenceGaps") or []) if g]
    risks = [str(r) for r in (report.get("risksAndGuardrails") or []) if r]

    title = str(summary.get("oneLineJudgement") or "Insight Report")
    lines: list[str] = [
        f"# {title}",
        "",
        "## 一句话判断",
        "",
        title,
        "",
        "## 本轮证据覆盖范围",
        "",
        "| 证据层 | 覆盖情况 | 判断边界 |",
        "| --- | --- | --- |",
        f"| 需求信号 | {coverage.get('demandSignalCount', 0)} 条 | 需求证据优先，趋势和视觉不能替代真实需求 |",
        f"| 趋势信号 | {coverage.get('trendSignalCount', 0)} 条 | 趋势只说明变化速度，不直接证明购买动机 |",
        f"| 视觉假设 | {coverage.get('visualPromiseCount', 0)} 条 | 视觉承诺仍需真实体验或评价证据闭环 |",
        f"| 货架承接 | {coverage.get('shelfSignalCount', 0)} 条 | 货架热度不能自动等同于企业可承接 |",
        "",
        "## 关键发现",
        "",
    ]

    for idx, thread in enumerate(threads[:5], start=1):
        evidence = thread.get("supportingEvidenceIds") or []
        sigs = signal_refs(thread)
        lines.extend([
            f"### {idx}. {thread.get('headline') or thread.get('crossStagePattern') or '关键发现'}",
            "",
            f"- 判断：{thread.get('businessMeaning') or thread.get('reason') or '待确认'}",
            f"- 证据：{compact_refs(evidence)}",
            f"- 信号：{compact_refs(sigs)}",
            f"- 边界：{'; '.join((thread.get('whatIsHypothesis') or [])[:2]) or '保留证据边界，不升级为强结论'}",
            "",
        ])

    lines.extend([
        "## 缺口和风险",
        "",
        "| 缺口 / 风险 | 影响 | 建议补证 |",
        "| --- | --- | --- |",
    ])
    for gap in gaps[:6]:
        lines.append(f"| {gap} | 影响后续机会转译和执行确定性 | 补充对应证据后再提高判断强度 |")
    for risk in risks[:6]:
        lines.append(f"| {risk} | 可能造成判断越界 | 在机会卡或动作卡中保留边界提醒 |")

    lines.extend([
        "",
        "## 下一步建议",
        "",
        f"建议路径：{summary.get('recommendedPath') or 'enter_opportunity_translation'}",
        "",
        "原因：当前报告只改善表达层，不改变事实、置信度、证据边界或后续机会转译条件。",
        "",
        "## Source refs",
        "",
        f"- insight_report.json",
        f"- generatedAt: {now_iso()}",
        "",
    ])
    return "\n".join(lines)


def render_html(markdown_text: str, report: dict[str, Any]) -> str:
    summary = report.get("executiveSummary") or {}
    coverage = report.get("evidenceCoverage") or {}
    threads = [t for t in (report.get("insightThreads") or []) if isinstance(t, dict)]
    gaps = [str(g) for g in (report.get("evidenceGaps") or []) if g]
    risks = [str(r) for r in (report.get("risksAndGuardrails") or []) if r]
    title = str(summary.get("oneLineJudgement") or "Insight Report")

    def esc(value: Any) -> str:
        return html.escape(str(value or "—"), quote=True)

    cards = []
    for thread in threads[:5]:
        cards.append(
            "<article class=\"finding\">"
            f"<h3>{esc(thread.get('headline') or thread.get('crossStagePattern'))}</h3>"
            f"<p>{esc(thread.get('businessMeaning') or thread.get('reason'))}</p>"
            f"<p class=\"refs\">证据：{esc(compact_refs(thread.get('supportingEvidenceIds') or []))}</p>"
            f"<p class=\"refs\">信号：{esc(compact_refs(signal_refs(thread)))}</p>"
            "</article>"
        )

    gap_items = "".join(f"<li>{esc(item)}</li>" for item in [*gaps[:6], *risks[:6]]) or "<li>无</li>"
    return (
        "<!doctype html><html lang=\"zh-CN\"><head><meta charset=\"utf-8\">"
        "<meta name=\"viewport\" content=\"width=device-width, initial-scale=1\">"
        f"<title>{esc(title)}</title>"
        "<style>"
        ":root{--ink:#162026;--muted:#65717c;--line:#d9e0e6;--soft:#f7f9fb;--panel:#fff;--accent:#2457c5}"
        "*{box-sizing:border-box}body{margin:0;background:#fff;color:var(--ink);font-family:-apple-system,BlinkMacSystemFont,'Segoe UI',sans-serif;line-height:1.55}"
        "main{max-width:1180px;margin:0 auto;padding:28px 22px 56px}header{border-bottom:1px solid var(--line);padding-bottom:18px;margin-bottom:22px}"
        "h1{font-size:30px;line-height:1.18;margin:0 0 10px}h2{font-size:20px;margin:24px 0 12px}h3{font-size:16px;margin:0 0 8px}"
        ".lead{color:#34414a;max-width:860px}.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(180px,1fr));gap:10px}"
        ".metric,.finding{border:1px solid var(--line);border-radius:8px;background:var(--soft);padding:14px}.metric b{display:block;font-size:22px}"
        ".findings{display:grid;grid-template-columns:repeat(auto-fit,minmax(260px,1fr));gap:12px}.refs,.muted{color:var(--muted);font-size:13px}"
        "ul{padding-left:20px}li{margin:6px 0}.source{border-top:1px solid var(--line);margin-top:28px;padding-top:12px}"
        "</style></head><body><main>"
        f"<header><h1>{esc(title)}</h1><p class=\"lead\">这是一份表达层报告：保留原始洞察判断和证据边界，只调整信息层级和可读性。</p></header>"
        "<section><h2>本轮证据覆盖范围</h2><div class=\"grid\">"
        f"<div class=\"metric\"><b>{esc(coverage.get('demandSignalCount', 0))}</b><span>需求信号</span></div>"
        f"<div class=\"metric\"><b>{esc(coverage.get('trendSignalCount', 0))}</b><span>趋势信号</span></div>"
        f"<div class=\"metric\"><b>{esc(coverage.get('visualPromiseCount', 0))}</b><span>视觉假设</span></div>"
        f"<div class=\"metric\"><b>{esc(coverage.get('shelfSignalCount', 0))}</b><span>货架承接</span></div>"
        "</div></section>"
        f"<section><h2>关键发现</h2><div class=\"findings\">{''.join(cards)}</div></section>"
        f"<section><h2>缺口和风险</h2><ul>{gap_items}</ul></section>"
        f"<section><h2>下一步建议</h2><p>建议路径：{esc(summary.get('recommendedPath') or 'enter_opportunity_translation')}</p>"
        "<p class=\"muted\">不改变事实、置信度、证据边界或后续机会转译条件。</p></section>"
        "<section class=\"source\"><p class=\"muted\">Source refs: insight_report.json</p></section>"
        "</main></body></html>\n"
    )


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Build report-taste-adapter artifacts")
    parser.add_argument("--artifact-root", required=True, type=Path)
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    root = args.artifact_root
    report_path = root / "insight" / "insight_report.json"
    if not report_path.exists():
        print(f"ERROR: missing {report_path}; run insight-report first", file=sys.stderr)
        sys.exit(1)
    report = load_json(report_path)
    md = render_markdown(report)
    html_doc = render_html(md, report)
    md_path = root / "insight" / "insight_report_taste.md"
    html_path = root / "insight" / "insight_report_artifact.html"
    write_text(md_path, md)
    write_text(html_path, html_doc)
    print(f"OK  wrote {md_path}")
    print(f"OK  wrote {html_path}")


if __name__ == "__main__":
    main()
