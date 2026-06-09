#!/usr/bin/env python3
"""Build visual shelf cards from Sky Tree raw outputs.

Display-only: no network calls, no raw mutation, no insights or scoring.
"""

from __future__ import annotations

import argparse
import html
import json
import re
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

FORBIDDEN_TERMS = ["机会", "洞察", "评分", "商业建议", "opportunity", "insight", "score"]

INTERFACE_CONFIG: dict[str, dict[str, Any]] = {
    "sky_tree.market.monthly_top_goods": {
        "displayName": "月热销商品",
        "entityType": "product",
        "expectedFields": ["goods_id", "goods_name", "rank", "sales_revenue", "num_total"],
        "primary": ["rank", "sales_revenue", "num_total", "unit_price"],
        "secondary": ["sales_ratio", "last_month_rank", "num_payers_interval", "num_visitors_interval"],
    },
    "sky_tree.market.monthly_speed_goods": {
        "displayName": "月增速商品",
        "entityType": "product",
        "expectedFields": ["goods_id", "goods_name", "rank", "speed_type"],
        "primary": ["rank", "speed_type", "sales_revenue_month_month", "sales_revenue_yearonyear"],
        "secondary": ["sales_revenue", "last_month_rank", "num_total", "unit_price"],
    },
    "sky_tree.market.weekly_top_goods": {
        "displayName": "周热销商品",
        "entityType": "product",
        "expectedFields": ["goods_id", "goods_name", "rank"],
        "primary": ["rank", "last_week_rank", "num_visitors_interval", "num_payers_interval"],
        "secondary": ["material", "first_sale_date"],
    },
    "sky_tree.market.weekly_speed_goods": {
        "displayName": "周增速商品",
        "entityType": "product",
        "expectedFields": ["goods_id", "goods_name", "rank"],
        "primary": ["rank", "last_week_rank", "num_visitors_interval", "num_payers_interval"],
        "secondary": ["is_top300", "material", "first_sale_date"],
    },
    "sky_tree.market.price_band_summary": {
        "displayName": "价格带概览",
        "entityType": "priceBand",
        "expectedFields": ["min_price", "max_price", "sales_revenue", "category_name"],
        "primary": ["min_price", "max_price", "sales_revenue"],
        "secondary": ["business_date", "category_name"],
    },
    "sky_tree.market.price_band_goods": {
        "displayName": "价格带商品",
        "entityType": "product",
        "expectedFields": ["goods_id", "goods_name", "keywords", "min_price", "max_price"],
        "primary": ["rank", "sales_revenue", "pay_buyers", "visitors"],
        "secondary": ["keywords", "min_price", "max_price", "unit_price"],
    },
    "sky_tree.self.goods_list": {
        "displayName": "自有商品列表",
        "entityType": "ownProduct",
        "expectedFields": ["i_id", "goods_id", "name", "diagnosis_grade"],
        "primary": ["diagnosis_grade", "rw", "product_level_2"],
        "secondary": ["shop_name", "one_level", "two_level", "three_level"],
    },
    "sky_tree.self.goods_metrics_nd": {
        "displayName": "自有商品多日指标",
        "entityType": "ownProductMetric",
        "expectedFields": ["i_id", "goods_id", "name"],
        "primary": ["old_buyer_pay_money", "uv_value", "visitors", "actual_conversion"],
        "secondary": ["order_refund", "pay_sales", "order_pay", "created"],
    },
}


def load_json(path: Path) -> dict[str, Any]:
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise ValueError(f"{path}: root must be an object")
    return data


def load_json_optional(path: Path) -> dict[str, Any] | None:
    return load_json(path) if path.exists() else None


def result_records(raw_obj: dict[str, Any]) -> list[dict[str, Any]]:
    data = raw_obj.get("data") if isinstance(raw_obj.get("data"), dict) else {}
    result = data.get("result")
    if not isinstance(result, list):
        return []
    return [item for item in result if isinstance(item, dict)]


def data_meta(raw_obj: dict[str, Any]) -> dict[str, Any]:
    data = raw_obj.get("data") if isinstance(raw_obj.get("data"), dict) else {}
    return {
        "code": raw_obj.get("code"),
        "msg": raw_obj.get("msg"),
        "pageNum": data.get("pageNum"),
        "pageSize": data.get("pageSize"),
        "totalNum": data.get("totalNum"),
    }


def rel_path(path: Path, base: Path) -> str:
    try:
        return str(path.relative_to(base))
    except ValueError:
        return str(path)


def resolve_raw_files(raw_dir: Path, raw_response_path: str) -> list[Path]:
    raw_name = raw_response_path.replace("shelf/raw/", "")
    if "*" in raw_name:
        return sorted(raw_dir.glob(raw_name))
    candidate = raw_dir / raw_name
    return [candidate] if candidate.exists() else []


def metric_items(record: dict[str, Any], fields: list[str]) -> list[dict[str, Any]]:
    items: list[dict[str, Any]] = []
    for field in fields:
        if field in record and record.get(field) not in (None, ""):
            items.append({"label": field, "value": record.get(field)})
    return items


def price_band(record: dict[str, Any]) -> dict[str, Any] | None:
    if "min_price" not in record and "max_price" not in record:
        return None
    return {"min": record.get("min_price"), "max": record.get("max_price")}


def entity_id(record: dict[str, Any], index: int) -> str:
    for key in ("goods_id", "i_id", "cid"):
        value = record.get(key)
        if value not in (None, ""):
            return str(value)
    return f"record_{index + 1}"


def title_for(record: dict[str, Any], entity_type: str, index: int) -> str:
    if entity_type == "priceBand":
        minimum = record.get("min_price")
        maximum = record.get("max_price")
        max_label = "以上" if str(maximum) in {"", "None", "99999"} else str(maximum)
        return f"价格带 {minimum}-{max_label}"
    return str(record.get("goods_name") or record.get("name") or record.get("category_name") or f"记录 {index + 1}")


def subtitle_for(record: dict[str, Any]) -> str:
    parts = [record.get("shop_name"), record.get("brand_name"), record.get("category_name")]
    return " · ".join(str(item) for item in parts if item not in (None, ""))


def dimensions(record: dict[str, Any], execution: dict[str, Any]) -> dict[str, Any]:
    return {
        "categoryId": record.get("cid") or execution.get("categoryId"),
        "categoryName": record.get("category_name"),
        "period": execution.get("period"),
        "shopName": record.get("shop_name"),
        "brandName": record.get("brand_name"),
        "sellingPoint": record.get("selling_point"),
        "goodsKeywords": record.get("goods_keywords") or record.get("ai_goods_keywords"),
        "image": record.get("goods_img") or record.get("pic"),
        "goodsUrl": record.get("goods_url"),
        "shopUrl": record.get("shop_url"),
    }


def missing_field_warnings(record: dict[str, Any], expected: list[str]) -> list[str]:
    missing = [field for field in expected if field not in record or record.get(field) in (None, "")]
    return [f"missing_field:{field}" for field in missing]


def evidence_index(evidence: dict[str, Any] | None) -> dict[tuple[str, int], list[str]]:
    index: dict[tuple[str, int], list[str]] = defaultdict(list)
    if not evidence:
        return index
    for item in evidence.get("evidenceCandidates", []):
        if not isinstance(item, dict):
            continue
        ref = item.get("sourceRef") if isinstance(item.get("sourceRef"), dict) else {}
        raw_path = str(ref.get("rawPath") or "")
        record_index = ref.get("recordIndex")
        if raw_path and isinstance(record_index, int):
            index[(raw_path, record_index)].append(str(item.get("candidateId") or ""))
    return index


def card_for(
    *,
    task_id: str,
    interface_name: str,
    execution: dict[str, Any],
    config: dict[str, Any],
    record: dict[str, Any],
    raw_ref_path: str,
    record_index: int,
    evidence_refs: list[str],
) -> dict[str, Any]:
    entity_type = str(config["entityType"])
    warnings = missing_field_warnings(record, config.get("expectedFields", []))
    return {
        "cardId": f"{interface_name.replace('.', '_')}__{record_index + 1:04d}__{re.sub(r'[^0-9A-Za-z_]+', '_', raw_ref_path)}",
        "taskId": task_id,
        "domain": "shelf",
        "interfaceName": interface_name,
        "interfaceDisplayName": config["displayName"],
        "rawFile": raw_ref_path,
        "rawRefs": [{"rawPath": raw_ref_path, "recordIndex": record_index}],
        "entityType": entity_type,
        "entityId": entity_id(record, record_index),
        "title": title_for(record, entity_type, record_index),
        "subtitle": subtitle_for(record),
        "rank": record.get("rank"),
        "primaryMetrics": metric_items(record, config.get("primary", [])),
        "secondaryMetrics": metric_items(record, config.get("secondary", [])),
        "dimensions": dimensions(record, execution),
        "priceBand": price_band(record),
        "keyword": record.get("keywords"),
        "warnings": warnings,
        "evidenceCandidateRefs": [ref for ref in evidence_refs if ref],
    }


def build_visual_data(shelf_dir: Path, raw_dir: Path, max_cards_per_interface: int) -> dict[str, Any]:
    manifest = load_json(shelf_dir / "raw_shelf_manifest.json")
    evidence = load_json_optional(shelf_dir / "shelf_evidence_candidates.json")
    gap_report = load_json_optional(shelf_dir / "shelf_data_gap_report.json")
    evidence_refs = evidence_index(evidence)

    task_id = str(manifest.get("taskId") or "")
    executions = manifest.get("toolExecutions")
    if not isinstance(executions, list):
        raise ValueError("raw_shelf_manifest.toolExecutions must be a list")

    interface_groups: list[dict[str, Any]] = []
    cards: list[dict[str, Any]] = []
    global_warnings: list[dict[str, Any]] = []
    raw_file_count = 0

    for execution in executions:
        if not isinstance(execution, dict):
            continue
        interface_name = str(execution.get("toolName") or "")
        config = INTERFACE_CONFIG.get(interface_name)
        if not config:
            global_warnings.append({"type": "unrecognized_interface", "interfaceName": interface_name})
            continue

        raw_response_path = str(execution.get("rawResponsePath") or "")
        raw_files = resolve_raw_files(raw_dir, raw_response_path)
        raw_file_count += len(raw_files)
        group_warnings: list[str] = []
        group_cards: list[dict[str, Any]] = []
        meta_samples: list[dict[str, Any]] = []
        total_records = 0

        if not raw_files:
            group_warnings.append("raw_file_missing")

        for raw_file in raw_files:
            raw_ref_path = f"shelf/raw/{raw_file.name}"
            raw_obj = load_json(raw_file)
            meta = data_meta(raw_obj)
            meta["rawPath"] = raw_ref_path
            meta_samples.append(meta)
            if str(meta.get("code")) != "200":
                group_warnings.append(f"non_200_code:{raw_ref_path}:{meta.get('code')}")
            records = result_records(raw_obj)
            if not records:
                group_warnings.append(f"empty_result:{raw_ref_path}")
            total_records += len(records)
            for record_index, record in enumerate(records):
                if len(group_cards) >= max_cards_per_interface:
                    break
                refs = evidence_refs.get((raw_ref_path, record_index), [])
                group_cards.append(card_for(
                    task_id=task_id,
                    interface_name=interface_name,
                    execution=execution,
                    config=config,
                    record=record,
                    raw_ref_path=raw_ref_path,
                    record_index=record_index,
                    evidence_refs=refs,
                ))
            if len(group_cards) >= max_cards_per_interface:
                continue

        cards.extend(group_cards)
        interface_groups.append({
            "interfaceName": interface_name,
            "interfaceDisplayName": config["displayName"],
            "endpoint": execution.get("endpoint"),
            "status": execution.get("status"),
            "period": execution.get("period"),
            "requestParams": execution.get("requestParams") or {},
            "rawFiles": [f"shelf/raw/{path.name}" for path in raw_files],
            "rawFileCount": len(raw_files),
            "recordCount": total_records,
            "manifestRecordCount": execution.get("recordCount"),
            "fileBreakdown": execution.get("fileBreakdown") or [],
            "responseMeta": meta_samples[:5],
            "cardCount": len(group_cards),
            "warnings": sorted(set(group_warnings)),
        })

    source = manifest.get("source") if isinstance(manifest.get("source"), dict) else {}
    category = manifest.get("categoryProfile") if isinstance(manifest.get("categoryProfile"), dict) else {}
    gap_warnings = []
    if gap_report:
        for key in ("toolGaps", "dataGaps", "warnings"):
            value = gap_report.get(key)
            if isinstance(value, list):
                gap_warnings.extend(value)

    return {
        "taskId": task_id,
        "skillName": "collection-visualization",
        "sourceSkillName": manifest.get("skillName"),
        "createdAt": datetime.now(timezone.utc).isoformat(),
        "domain": "shelf",
        "source": {
            "providerType": "sky_tree_market",
            "tenantIdPresent": bool(source.get("tenantId")),
            "userIdPresent": bool(source.get("userId")),
        },
        "categoryProfile": category,
        "summary": {
            "interfaceCount": len(interface_groups),
            "rawFileCount": raw_file_count,
            "cardCount": len(cards),
            "evidenceCandidateCount": len(evidence.get("evidenceCandidates", [])) if evidence else 0,
            "maxCardsPerInterface": max_cards_per_interface,
            "warningCount": sum(len(group.get("warnings", [])) for group in interface_groups) + len(global_warnings) + len(gap_warnings),
        },
        "interfaceGroups": interface_groups,
        "cards": cards,
        "warnings": global_warnings,
        "dataGaps": gap_warnings,
    }


def validate_output(data: dict[str, Any]) -> None:
    if len(data.get("interfaceGroups", [])) != 8:
        raise ValueError(f"expected 8 interface groups, got {len(data.get('interfaceGroups', []))}")
    text = json.dumps({"cards": data.get("cards", []), "interfaceGroups": data.get("interfaceGroups", [])}, ensure_ascii=False)
    hits = [term for term in FORBIDDEN_TERMS if term.lower() in text.lower()]
    if hits:
        raise ValueError(f"forbidden terms found in shelf visual payload: {hits}")


def fmt(value: Any) -> str:
    if value is None:
        return "-"
    return str(value)


def render_report(data: dict[str, Any], cards_path: Path, dashboard_path: Path) -> str:
    summary = data.get("summary", {})
    category = data.get("categoryProfile", {})
    lines = [
        "# Shelf Visual Report",
        "",
        "## Task Summary",
        "",
        f"- taskId: `{data.get('taskId')}`",
        f"- category: `{category.get('categoryName')}` / `{category.get('categoryId')}`",
        f"- interfaceCount: {summary.get('interfaceCount')}",
        f"- rawFileCount: {summary.get('rawFileCount')}",
        f"- cardCount: {summary.get('cardCount')}",
        f"- evidenceCandidateCount: {summary.get('evidenceCandidateCount')}",
        "",
        "## Outputs",
        "",
        f"- `{cards_path}`",
        f"- `{dashboard_path}`",
        "",
        "## Interface Groups",
        "",
    ]
    for group in data.get("interfaceGroups", []):
        warnings = group.get("warnings") or []
        lines.extend([
            f"### {group.get('interfaceDisplayName')}",
            "",
            f"- interfaceName: `{group.get('interfaceName')}`",
            f"- endpoint: `{group.get('endpoint')}`",
            f"- rawFileCount: {group.get('rawFileCount')}",
            f"- recordCount: {group.get('recordCount')}",
            f"- cardCount: {group.get('cardCount')}",
            f"- warnings: {len(warnings)}",
            "",
        ])
        for raw_file in group.get("rawFiles", [])[:8]:
            lines.append(f"  - `{raw_file}`")
        if len(group.get("rawFiles", [])) > 8:
            lines.append(f"  - ... plus {len(group.get('rawFiles', [])) - 8} files")
        lines.append("")
    lines.extend([
        "## Guardrail",
        "",
        "This report is a raw shelf result preview only. It does not include business judgment, recommendations, or normalized EvidencePack output.",
    ])
    return "\n".join(lines) + "\n"


def esc(value: Any) -> str:
    return html.escape("" if value is None else str(value))


def render_metric(metric: dict[str, Any]) -> str:
    return f"<span><b>{esc(metric.get('label'))}</b>{esc(metric.get('value'))}</span>"


def render_dashboard(data: dict[str, Any]) -> str:
    summary = data.get("summary", {})
    category = data.get("categoryProfile", {})
    cards_by_interface: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for card in data.get("cards", []):
        cards_by_interface[str(card.get("interfaceName"))].append(card)

    sections = []
    for group in data.get("interfaceGroups", []):
        interface_name = str(group.get("interfaceName"))
        card_html = []
        for card in cards_by_interface.get(interface_name, []):
            primary = "".join(render_metric(item) for item in card.get("primaryMetrics", []))
            secondary = "".join(render_metric(item) for item in card.get("secondaryMetrics", []))
            dims = card.get("dimensions") if isinstance(card.get("dimensions"), dict) else {}
            raw_refs = ", ".join(f"{ref.get('rawPath')}#{ref.get('recordIndex')}" for ref in card.get("rawRefs", []) if isinstance(ref, dict))
            warnings = ", ".join(card.get("warnings", [])) if card.get("warnings") else "无"
            image = dims.get("image")
            image_html = f"<img src=\"{esc(image)}\" alt=\"\" loading=\"lazy\"/>" if image else "<div class=\"image-placeholder\">无图</div>"
            card_html.append(f"""
            <article class="card">
              <div class="thumb">{image_html}</div>
              <div class="card-body">
                <div class="eyebrow">{esc(card.get('interfaceDisplayName'))} · {esc(card.get('entityType'))}</div>
                <h3>{esc(card.get('title'))}</h3>
                <p class="subtitle">{esc(card.get('subtitle'))}</p>
                <div class="metrics primary">{primary}</div>
                <div class="metrics secondary">{secondary}</div>
                <p class="text"><b>卖点/说明</b> {esc(dims.get('sellingPoint'))}</p>
                <p class="raw"><b>rawRefs</b> {esc(raw_refs)}</p>
                <p class="warn"><b>warnings</b> {esc(warnings)}</p>
              </div>
            </article>
            """)
        raw_files = "".join(f"<code>{esc(path)}</code>" for path in group.get("rawFiles", [])[:30])
        warnings = group.get("warnings") or []
        sections.append(f"""
        <section class="interface-section" id="{esc(interface_name)}">
          <div class="section-head">
            <div>
              <p class="eyebrow">{esc(interface_name)}</p>
              <h2>{esc(group.get('interfaceDisplayName'))}</h2>
            </div>
            <div class="section-stats">
              <span>records {esc(group.get('recordCount'))}</span>
              <span>cards {esc(group.get('cardCount'))}</span>
              <span>raw files {esc(group.get('rawFileCount'))}</span>
            </div>
          </div>
          <div class="meta-grid">
            <div><b>endpoint</b><span>{esc(group.get('endpoint'))}</span></div>
            <div><b>period</b><span>{esc(group.get('period'))}</span></div>
            <div><b>status</b><span>{esc(group.get('status'))}</span></div>
            <div><b>warnings</b><span>{esc(', '.join(warnings) if warnings else '无')}</span></div>
          </div>
          <div class="raw-files">{raw_files}</div>
          <div class="cards-grid">{''.join(card_html)}</div>
        </section>
        """)

    return f"""<!doctype html>
<html lang="zh-CN">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>Shelf Visual Dashboard</title>
  <style>
    :root {{ color-scheme: light; --bg:#f6f7fb; --card:#fff; --text:#172033; --muted:#667085; --line:#e6e9f0; --accent:#3957d8; }}
    * {{ box-sizing: border-box; }}
    body {{ margin:0; font-family:-apple-system,BlinkMacSystemFont,"Segoe UI",sans-serif; background:var(--bg); color:var(--text); }}
    header {{ padding:32px; background:linear-gradient(135deg,#172033,#3047a8); color:white; }}
    header h1 {{ margin:0 0 10px; font-size:30px; }}
    header p {{ margin:0; color:#dce4ff; }}
    main {{ padding:24px; max-width:1440px; margin:0 auto; }}
    .summary {{ display:grid; grid-template-columns:repeat(auto-fit,minmax(180px,1fr)); gap:12px; margin-top:-42px; }}
    .summary div,.meta-grid div {{ background:var(--card); border:1px solid var(--line); border-radius:16px; padding:16px; box-shadow:0 8px 24px rgba(24,32,51,.06); }}
    b {{ display:block; font-size:12px; color:var(--muted); margin-bottom:6px; }}
    .interface-section {{ margin-top:28px; background:var(--card); border:1px solid var(--line); border-radius:22px; padding:22px; }}
    .section-head {{ display:flex; justify-content:space-between; gap:16px; align-items:flex-start; border-bottom:1px solid var(--line); padding-bottom:16px; }}
    .section-head h2 {{ margin:4px 0 0; }}
    .eyebrow {{ margin:0; color:var(--accent); font-size:12px; font-weight:700; letter-spacing:.02em; }}
    .section-stats {{ display:flex; gap:8px; flex-wrap:wrap; justify-content:flex-end; }}
    .section-stats span {{ background:#eef2ff; color:#263fa3; border-radius:999px; padding:6px 10px; font-size:12px; }}
    .meta-grid {{ display:grid; grid-template-columns:repeat(auto-fit,minmax(220px,1fr)); gap:12px; margin:16px 0; }}
    .raw-files {{ display:flex; flex-wrap:wrap; gap:8px; margin-bottom:18px; }}
    code {{ background:#f1f3f8; border:1px solid var(--line); padding:4px 7px; border-radius:8px; font-size:12px; }}
    .cards-grid {{ display:grid; grid-template-columns:repeat(auto-fill,minmax(320px,1fr)); gap:14px; }}
    .card {{ display:grid; grid-template-columns:88px 1fr; gap:12px; border:1px solid var(--line); border-radius:18px; padding:12px; background:#fcfdff; }}
    .thumb img,.image-placeholder {{ width:88px; height:88px; object-fit:cover; border-radius:14px; background:#eef1f7; display:flex; align-items:center; justify-content:center; color:var(--muted); font-size:12px; }}
    .card h3 {{ margin:4px 0; font-size:15px; line-height:1.35; }}
    .subtitle,.text,.raw,.warn {{ margin:6px 0; color:var(--muted); font-size:12px; line-height:1.45; }}
    .metrics {{ display:flex; flex-wrap:wrap; gap:6px; margin:8px 0; }}
    .metrics span {{ border:1px solid var(--line); border-radius:10px; padding:6px 8px; font-size:12px; background:white; }}
    .primary span {{ border-color:#cdd6ff; }}
    footer {{ color:var(--muted); padding:24px 0; font-size:12px; }}
  </style>
</head>
<body>
  <header>
    <h1>货架接口可视化检查</h1>
    <p>taskId: {esc(data.get('taskId'))} · category: {esc(category.get('categoryName'))} / {esc(category.get('categoryId'))}</p>
  </header>
  <main>
    <section class="summary">
      <div><b>接口数</b><span>{esc(summary.get('interfaceCount'))}</span></div>
      <div><b>raw 文件数</b><span>{esc(summary.get('rawFileCount'))}</span></div>
      <div><b>卡片数</b><span>{esc(summary.get('cardCount'))}</span></div>
      <div><b>候选证据数</b><span>{esc(summary.get('evidenceCandidateCount'))}</span></div>
      <div><b>warnings</b><span>{esc(summary.get('warningCount'))}</span></div>
    </section>
    {''.join(sections)}
    <footer>该页面只用于接口返回结果检查；不包含业务判断、推荐动作或 EvidencePack 归一化结果。</footer>
  </main>
</body>
</html>
"""


def write_json(path: Path, data: dict[str, Any]) -> None:
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def main() -> None:
    parser = argparse.ArgumentParser(description="Build shelf visual cards from local Sky Tree raw outputs.")
    parser.add_argument("--shelf-dir", type=Path, required=True)
    parser.add_argument("--raw-dir", type=Path, required=True)
    parser.add_argument("--output-dir", type=Path, required=True)
    parser.add_argument("--max-cards-per-interface", type=int, default=20)
    args = parser.parse_args()

    data = build_visual_data(args.shelf_dir, args.raw_dir, args.max_cards_per_interface)
    validate_output(data)

    args.output_dir.mkdir(parents=True, exist_ok=True)
    cards_path = args.output_dir / "shelf_visual_cards.json"
    report_path = args.output_dir / "shelf_visual_report.md"
    dashboard_path = args.output_dir / "shelf_visual_dashboard.html"

    write_json(cards_path, data)
    report_path.write_text(render_report(data, cards_path, dashboard_path), encoding="utf-8")
    dashboard_path.write_text(render_dashboard(data), encoding="utf-8")

    print(f"shelf visual cards: {cards_path}")
    print(f"shelf visual report: {report_path}")
    print(f"shelf visual dashboard: {dashboard_path}")
    print(f"interfaceGroups={len(data['interfaceGroups'])} cards={len(data['cards'])} warnings={data['summary']['warningCount']}")


if __name__ == "__main__":
    main()