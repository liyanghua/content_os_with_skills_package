#!/usr/bin/env python3
"""Build an evidence-grounded insight report and professional card deck."""

from __future__ import annotations

import argparse
import hashlib
import html
import importlib.util
import json
import re
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

FORBIDDEN_SCORE_KEYS = {"opportunityScore", "weightedScore", "ranking", "rankedOpportunityCards", "priority"}
NEXT_STEPS = {"collect_more_evidence", "enter_opportunity_translation", "pause_or_observe"}
DEFAULT_LOCALE = "zh-CN"
THREAD_PATTERN_PRIORITY = {
    "full_chain_thread": 0,
    "demand_shelf_fit": 1,
    "trend_shelf_commercialization": 2,
    "demand_trend_alignment": 3,
    "demand_visual_alignment": 4,
    "visual_shelf_consistency": 5,
    "gap_or_contradiction": 6,
}
BASE_EVALUATION_DIMENSIONS = (
    "demandStrength",
    "trendStrength",
    "contentPotential",
    "visualConsistency",
    "shelfFit",
    "competitionGap",
    "dataQuality",
    "executionFeasibility",
)
CLIENT_EVALUATION_DIMENSIONS = (
    "clientPolicyFit",
    "ownProductFit",
    "enterpriseCapabilityFit",
    "constraintRisk",
)
VISUAL_MEDIA_FIELDS = {
    "coverUrl": "coverImage",
    "mainImageUrl": "mainImage",
    "imageUrl": "supportingImage",
    "videoFirstFrameUrl": "videoFirstFrame",
    "firstFrameUrl": "videoFirstFrame",
    "thumbnailUrl": "coverImage",
    "posterUrl": "coverImage",
}

INPUT_FILES = {
    "evidence": "evidence/evidence_pack.json",
    "resolved": "strategy/resolved_parameter_pack.json",
    "trace": "strategy/analysis_strategy_trace.json",
    "demand": "reasoning/demand_signals.json",
    "trend": "reasoning/trend_signals.json",
    "visual": "reasoning/visual_hypotheses.json",
    "shelf": "reasoning/shelf_fit_report.json",
}
METRIC_MATRIX_REL = "metrics/metric_matrix.json"


def load_json(path: Path) -> dict[str, Any]:
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise ValueError(f"{path}: root must be an object")
    return data


def write_json(path: Path, data: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def repo_root() -> Path:
    return Path(__file__).resolve().parents[4]


def skill_dir() -> Path:
    return Path(__file__).resolve().parents[1]


def metric_matrix_builder_path() -> Path:
    return repo_root() / "skills/core/metric-matrix/scripts/build_metric_matrix.py"


def as_list(value: Any) -> list[Any]:
    return value if isinstance(value, list) else []


def first_non_empty(*values: Any) -> str:
    for value in values:
        text = str(value or "").strip()
        if text:
            return text
    return ""


def truncate_text(value: Any, limit: int) -> str:
    text = " ".join(str(value or "").split())
    if len(text) <= limit:
        return text
    return text[: max(0, limit - 1)] + "…"


def ordered_unique(items: list[str]) -> list[str]:
    seen: set[str] = set()
    result: list[str] = []
    for item in items:
        if not item or item in seen:
            continue
        seen.add(item)
        result.append(item)
    return result


def collect_keys(value: Any) -> set[str]:
    keys: set[str] = set()
    if isinstance(value, dict):
        for key, child in value.items():
            keys.add(str(key))
            keys.update(collect_keys(child))
    elif isinstance(value, list):
        for child in value:
            keys.update(collect_keys(child))
    return keys


def recursive_text(value: Any) -> str:
    if isinstance(value, dict):
        return " ".join(recursive_text(child) for child in value.values())
    if isinstance(value, list):
        return " ".join(recursive_text(child) for child in value)
    if isinstance(value, (str, int, float)):
        return str(value)
    return ""


def load_locale(locale: str) -> tuple[str, dict[str, str]]:
    requested = locale or DEFAULT_LOCALE
    path = skill_dir() / "templates/i18n" / f"{requested}.json"
    if not path.exists():
        requested = DEFAULT_LOCALE
        path = skill_dir() / "templates/i18n" / f"{DEFAULT_LOCALE}.json"
    return requested, {str(k): str(v) for k, v in load_json(path).items()}


def label(labels: dict[str, str], key: str, fallback: str) -> str:
    return labels.get(key) or fallback


def localized_value(value: str, labels: dict[str, str]) -> str:
    return labels.get(value) or value


def escape(value: Any) -> str:
    return html.escape(str(value or ""), quote=True)


def load_metric_matrix(artifact_root: Path, strict: bool) -> tuple[dict[str, Any] | None, list[str]]:
    matrix_path = artifact_root / METRIC_MATRIX_REL
    issues: list[str] = []
    if matrix_path.exists():
        return load_json(matrix_path), issues
    builder_path = metric_matrix_builder_path()
    if not builder_path.exists():
        message = f"metric matrix builder missing: {builder_path}"
        if strict:
            raise RuntimeError(message)
        return None, [message]
    try:
        spec = importlib.util.spec_from_file_location("build_metric_matrix", builder_path)
        if not spec or not spec.loader:
            raise RuntimeError("cannot load metric matrix builder")
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        return module.build_metric_matrix(artifact_root=artifact_root), issues
    except Exception as exc:
        message = f"metric matrix auto-build failed: {exc}"
        if strict:
            raise RuntimeError(message) from exc
        return None, [message]


def signal_text(value: dict[str, Any]) -> str:
    parts: list[str] = []
    for key, child in value.items():
        if key in {"supportingEvidenceIds", "counterEvidenceIds", "qualityEval", "activeGates"}:
            continue
        if isinstance(child, str):
            parts.append(child)
        elif isinstance(child, list):
            parts.extend(str(item) for item in child if isinstance(item, (str, int, float)))
        elif isinstance(child, dict):
            parts.append(signal_text(child))
    return " ".join(parts)


def terms(value: dict[str, Any]) -> set[str]:
    text = signal_text(value).lower()
    tokens = re.findall(r"[a-zA-Z0-9]+|[\u4e00-\u9fff]{2,}", text)
    stop = {
        "用户",
        "证据",
        "缺少",
        "视觉",
        "需求",
        "趋势",
        "货架",
        "已经",
        "正在",
        "需要",
        "strong",
        "medium",
        "unknown",
    }
    result: set[str] = set()
    for token in tokens:
        if token in stop:
            continue
        result.add(token)
        if len(token) >= 4 and re.search(r"[\u4e00-\u9fff]", token):
            # 提取常见关键词模式（通用占位符，不硬编码具体品类）
            for word in ("功能", "特性", "卖点", "优势", "主图", "评价", "价格"):
                if word in token:
                    result.add(word)
    return result


def evidence_refs(value: dict[str, Any]) -> list[str]:
    refs: list[str] = []
    for key in ("supportingEvidenceIds", "lifecycleEvidenceIds", "saturationEvidenceIds"):
        refs.extend(str(item) for item in as_list(value.get(key)) if str(item).strip())
    comp = value.get("competitiveDifferentiation") if isinstance(value.get("competitiveDifferentiation"), dict) else {}
    refs.extend(str(item) for item in as_list(comp.get("supportingCompetitorEvidenceIds")) if str(item).strip())
    return ordered_unique(refs)


def counter_evidence_refs(value: dict[str, Any]) -> list[str]:
    refs = [str(item) for item in as_list(value.get("counterEvidenceIds")) if str(item).strip()]
    return ordered_unique(refs)


def evidence_index(evidence_pack: dict[str, Any]) -> dict[str, dict[str, Any]]:
    blocks = as_list(evidence_pack.get("evidenceBlocks"))
    return {str(block.get("evidenceId")): block for block in blocks if isinstance(block, dict) and block.get("evidenceId")}


def evidence_snippet(block: dict[str, Any]) -> str:
    facts = block.get("facts") if isinstance(block.get("facts"), dict) else {}
    return first_non_empty(
        block.get("rawExcerpt"),
        facts.get("content"),
        facts.get("title"),
        facts.get("goodsName"),
        facts.get("sellingPoint"),
        facts.get("desc"),
        facts.get("keyword"),
    )


STAGE_TO_ACTION_HINTS: dict[str, list[str]] = {
    "demand": ["title-optimizer", "content-script"],
    "trend": ["new-product-validation"],
    "visual": ["main-image-spec", "video-storyboard"],
    "shelf": ["detail-page-builder", "title-optimizer"],
}


def classify_counter_evidence(block: dict[str, Any]) -> str:
    sub = str(block.get("subType") or "")
    typ = str(block.get("type") or "")
    if "shelf" in sub.lower() or "shelf" in typ.lower():
        return "shelf_gap"
    if "negative" in sub.lower() or "review" in sub.lower():
        return "negative_review"
    if "visual" in sub.lower() or "promise" in sub.lower():
        return "visual_promise_gap"
    if "risk" in typ.lower():
        return "failure_mode"
    return "counter_fact"


def hint_text_for_counter(stage: str, counter_type: str, claim: str, snippet: str) -> str:
    base = (claim or snippet or "").strip()
    if not base:
        return ""
    truncated = base[:60] + ("…" if len(base) > 60 else "")
    stage_label = {
        "demand": "需求侧",
        "trend": "趋势侧",
        "visual": "视觉侧",
        "shelf": "货架侧",
    }.get(stage, stage)
    type_label = {
        "shelf_gap": "存在自有货架转化弱项",
        "negative_review": "存在买家秀负面反馈",
        "visual_promise_gap": "视觉承诺与证明之间存在缺口",
        "failure_mode": "已知失败模式",
        "counter_fact": "存在反向证据",
    }.get(counter_type, "存在反向证据")
    return f"{stage_label}{type_label}：{truncated}"


def optimization_hints_from_counter(
    card: dict[str, Any],
    evidence_idx: dict[str, dict[str, Any]] | None = None,
) -> list[dict[str, Any]]:
    evidence_idx = evidence_idx or {}
    hints: list[dict[str, Any]] = []
    chain = card.get("evidenceChain") if isinstance(card.get("evidenceChain"), dict) else {}
    seen: set[tuple[str, str]] = set()
    for stage_key in ("demand", "trend", "visual", "shelf"):
        stage = chain.get(stage_key) if isinstance(chain.get(stage_key), dict) else {}
        counter_ids = [str(eid) for eid in as_list(stage.get("counterEvidenceIds")) if str(eid).strip()]
        if not counter_ids:
            continue
        grouped: dict[str, list[str]] = {}
        for eid in counter_ids:
            block = evidence_idx.get(eid) if isinstance(evidence_idx, dict) else None
            counter_type = classify_counter_evidence(block) if isinstance(block, dict) else "counter_fact"
            grouped.setdefault(counter_type, []).append(eid)
        for counter_type, ids in grouped.items():
            sample_block = evidence_idx.get(ids[0]) if isinstance(evidence_idx, dict) else {}
            sample_block = sample_block if isinstance(sample_block, dict) else {}
            text = hint_text_for_counter(
                stage_key,
                counter_type,
                str(sample_block.get("claim") or ""),
                evidence_snippet(sample_block),
            )
            if not text:
                continue
            key = (stage_key, counter_type)
            if key in seen:
                continue
            seen.add(key)
            hints.append({
                "stage": stage_key,
                "type": counter_type,
                "evidenceIds": ids,
                "text": text,
                "actionHint": STAGE_TO_ACTION_HINTS.get(stage_key, []),
            })
    return hints


def seed_theme_anchors(taxonomy: dict[str, Any]) -> list[dict[str, Any]]:
    """Return configured seed themes, falling back to legacy themeAnchors."""
    source = taxonomy.get("seedThemes")
    if not isinstance(source, list):
        source = taxonomy.get("themeAnchors")
    return [anchor for anchor in as_list(source) if isinstance(anchor, dict)]


def emergent_theme_policy(taxonomy: dict[str, Any]) -> dict[str, Any]:
    raw = taxonomy.get("emergentThemePolicy") if isinstance(taxonomy.get("emergentThemePolicy"), dict) else {}
    return {
        "enabled": raw.get("enabled", True) is not False,
        "source": str(raw.get("source") or "insight_threads"),
        "minEvidenceRefs": int(raw.get("minEvidenceRefs") or 1),
        "minLinkedStageCount": int(raw.get("minLinkedStageCount") or 2),
        "maxThemes": int(raw.get("maxThemes") or 5),
    }


def _own_goods_text_blobs(metric_matrix: dict[str, Any], resolved_pack: dict[str, Any], artifact_root: Path | None = None) -> list[dict[str, Any]]:
    """Collect own SKU text blobs (goodsId + goodsName + sellingPoint + goodsKeywords).

    Sources, in order:
    1. metric_matrix.marketCompetition.ownMarketPerformance.topRevenueGoods / topGrowthGoods
    2. metric_matrix.ownProductPerformance.detail (if present)
    3. shelf/raw/own_goods.json (fallback via enterpriseProfile.ownedDataRefs.ownGoodsRef)
    """
    blobs: list[dict[str, Any]] = []
    seen_ids: set[str] = set()

    market = metric_matrix.get("marketCompetition") if isinstance(metric_matrix.get("marketCompetition"), dict) else {}
    own_market = market.get("ownMarketPerformance") if isinstance(market.get("ownMarketPerformance"), dict) else {}
    for bucket in ("topRevenueGoods", "topGrowthGoods"):
        for goods in as_list(own_market.get(bucket)):
            if not isinstance(goods, dict):
                continue
            gid = str(goods.get("goodsId") or "").strip()
            if gid and gid in seen_ids:
                continue
            blobs.append({
                "goodsId": gid,
                "goodsName": str(goods.get("goodsName") or "").strip(),
                "sellingPoint": str(goods.get("sellingPoint") or "").strip(),
                "goodsKeywords": [str(item) for item in as_list(goods.get("goodsKeywords"))],
            })
            if gid:
                seen_ids.add(gid)

    own_perf = metric_matrix.get("ownProductPerformance") if isinstance(metric_matrix.get("ownProductPerformance"), dict) else {}
    for goods in as_list(own_perf.get("detail")):
        if not isinstance(goods, dict):
            continue
        gid = str(goods.get("goodsId") or "").strip()
        if gid and gid in seen_ids:
            continue
        blobs.append({
            "goodsId": gid,
            "goodsName": str(goods.get("goodsName") or "").strip(),
            "sellingPoint": str(goods.get("sellingPoint") or "").strip(),
            "goodsKeywords": [str(item) for item in as_list(goods.get("goodsKeywords"))],
        })
        if gid:
            seen_ids.add(gid)

    if blobs:
        return blobs

    refs = resolved_pack.get("ownedDataRefs") if isinstance(resolved_pack.get("ownedDataRefs"), dict) else {}
    own_goods_ref = str(refs.get("ownGoodsRef") or "").strip()
    if own_goods_ref and artifact_root is not None:
        candidate = artifact_root / own_goods_ref
        if not candidate.exists():
            candidate = Path(own_goods_ref)
        if candidate.exists():
            try:
                payload = json.loads(candidate.read_text(encoding="utf-8"))
            except (OSError, ValueError):
                payload = {}
            for goods in as_list(payload.get("goods") if isinstance(payload, dict) else payload):
                if not isinstance(goods, dict):
                    continue
                gid = str(goods.get("goodsId") or "").strip()
                if gid and gid in seen_ids:
                    continue
                blobs.append({
                    "goodsId": gid,
                    "goodsName": str(goods.get("goodsName") or "").strip(),
                    "sellingPoint": str(goods.get("sellingPoint") or "").strip(),
                    "goodsKeywords": [str(item) for item in as_list(goods.get("goodsKeywords"))],
                })
                if gid:
                    seen_ids.add(gid)
    return blobs


def own_goods_covered_terms(
    metric_matrix: dict[str, Any] | None,
    resolved_pack: dict[str, Any] | None,
    taxonomy: dict[str, Any] | None,
    artifact_root: Path | None = None,
) -> dict[str, Any]:
    """Compute own-SKU coverage of theme anchor terms.

    Returns:
        {
          "byThemeKey": {
             themeKey: {
               "coveredTerms": [...],         # anchor terms found in own SKU titles/sellingPoints
               "uncoveredTerms": [...],       # anchor terms NOT found
               "coveredOwnGoodsIds": [...],   # SKU ids that contain at least one term
               "coverageRatio": float,        # |covered| / |all anchor terms|
               "verdict": "fully_covered"|"partially_covered"|"uncovered"
             }, ...
          },
          "ownTitleTokens": [...],            # union of all anchor terms hit in any own SKU
          "ownSellingPointTokens": [...],
          "ownGoodsCount": int,
        }
    Empty dict-shaped structure when no own data is available; downstream code
    must treat empty byThemeKey as "no coverage data" (== uncovered baseline).
    """
    metric_matrix = metric_matrix or {}
    resolved_pack = resolved_pack or {}
    taxonomy = taxonomy or {}
    blobs = _own_goods_text_blobs(metric_matrix, resolved_pack, artifact_root)
    by_theme: dict[str, dict[str, Any]] = {}
    title_tokens: list[str] = []
    sp_tokens: list[str] = []
    if not blobs:
        return {
            "byThemeKey": {},
            "ownTitleTokens": [],
            "ownSellingPointTokens": [],
            "ownGoodsCount": 0,
        }
    for anchor in seed_theme_anchors(taxonomy):
        theme_key = str(anchor.get("themeKey") or anchor.get("label") or "").strip()
        if not theme_key:
            continue
        terms = [str(term or "").strip() for term in as_list(anchor.get("terms")) if str(term or "").strip()]
        if not terms:
            continue
        covered_terms: list[str] = []
        uncovered_terms: list[str] = []
        covered_goods_ids: list[str] = []
        for term in terms:
            hit_goods: list[str] = []
            for blob in blobs:
                title = blob.get("goodsName") or ""
                sp = blob.get("sellingPoint") or ""
                kw = " ".join(blob.get("goodsKeywords") or [])
                if term and (term in title or term in sp or term in kw):
                    gid = blob.get("goodsId") or ""
                    if gid and gid not in hit_goods:
                        hit_goods.append(gid)
                    if term in title and term not in title_tokens:
                        title_tokens.append(term)
                    if term in sp and term not in sp_tokens:
                        sp_tokens.append(term)
            if hit_goods:
                covered_terms.append(term)
                for gid in hit_goods:
                    if gid not in covered_goods_ids:
                        covered_goods_ids.append(gid)
            else:
                uncovered_terms.append(term)
        ratio = (len(covered_terms) / len(terms)) if terms else 0.0
        if ratio >= 0.8:
            verdict = "fully_covered"
        elif ratio >= 0.2:
            verdict = "partially_covered"
        else:
            verdict = "uncovered"
        by_theme[theme_key] = {
            "coveredTerms": covered_terms,
            "uncoveredTerms": uncovered_terms,
            "coveredOwnGoodsIds": covered_goods_ids,
            "coverageRatio": round(ratio, 4),
            "verdict": verdict,
        }
    return {
        "byThemeKey": by_theme,
        "ownTitleTokens": ordered_unique(title_tokens),
        "ownSellingPointTokens": ordered_unique(sp_tokens),
        "ownGoodsCount": len(blobs),
    }


def linked_signal_refs_from_thread(thread: dict[str, Any]) -> dict[str, list[str]]:
    return {
        "demand": [str(item) for item in as_list(thread.get("linkedDemandSignalIds")) if str(item).strip()],
        "trend": [str(item) for item in as_list(thread.get("linkedTrendSignalIds")) if str(item).strip()],
        "visual": [str(item) for item in as_list(thread.get("linkedVisualPromiseIds")) if str(item).strip()],
        "shelf": [str(item) for item in as_list(thread.get("linkedShelfSignalIds")) if str(item).strip()],
    }


def linked_stage_count(thread: dict[str, Any]) -> int:
    refs = linked_signal_refs_from_thread(thread)
    return sum(1 for values in refs.values() if values)


def theme_match_for_thread(thread: dict[str, Any], taxonomy: dict[str, Any]) -> dict[str, Any]:
    text = recursive_text(thread)
    headline = str(thread.get("headline") or "")
    pattern = str(thread.get("crossStagePattern") or "")
    structural_terms = {"货架承接", "货架商品化", "视觉承诺", "商品化承接", "差异化"}
    structural_patterns = {"demand_shelf_fit", "trend_shelf_commercialization", "visual_shelf_consistency"}
    demand_product_patterns = {"full_chain_thread", "demand_trend_alignment", "demand_visual_alignment"}
    best_anchor: dict[str, Any] | None = None
    best_terms: list[str] = []
    best_score = 0
    for anchor in seed_theme_anchors(taxonomy):
        terms_in_anchor = [str(term or "").strip() for term in as_list(anchor.get("terms")) if str(term or "").strip()]
        if not terms_in_anchor:
            continue
        headline_hits = [term for term in terms_in_anchor if term in headline]
        text_hits = [term for term in terms_in_anchor if term in text]
        score = len(headline_hits) * 10 + len(text_hits)
        is_structural_anchor = bool(set(terms_in_anchor) & structural_terms)
        if is_structural_anchor and pattern in structural_patterns:
            score += 30
        elif is_structural_anchor and pattern in demand_product_patterns:
            score -= 30
        elif not is_structural_anchor and pattern in demand_product_patterns and text_hits:
            score += 20
        if score > best_score:
            best_score = score
            best_anchor = anchor
            best_terms = ordered_unique(headline_hits + text_hits)
    if best_anchor:
        return {
            "origin": "seed",
            "themeKey": str(best_anchor.get("themeKey") or best_anchor.get("label") or "seed_theme"),
            "label": str(best_anchor.get("label") or best_anchor.get("themeKey") or "品类先验主题"),
            "matchedTerms": best_terms[:8],
        }

    policy = emergent_theme_policy(taxonomy)
    evidence_count = len(as_list(thread.get("supportingEvidenceIds")))
    eligible_pattern = pattern in {"full_chain_thread", "demand_shelf_fit", "demand_trend_alignment"}
    if (
        policy["enabled"]
        and policy["source"] == "insight_threads"
        and evidence_count >= policy["minEvidenceRefs"]
        and (linked_stage_count(thread) >= policy["minLinkedStageCount"] or eligible_pattern)
        and as_list(thread.get("linkedDemandSignalIds"))
    ):
        label_text = emergent_label_from_thread(thread, taxonomy)
        digest = hashlib.md5(label_text.encode("utf-8")).hexdigest()[:8]
        return {
            "origin": "emergent",
            "themeKey": f"emergent_{digest}",
            "label": label_text,
            "matchedTerms": emergent_terms_from_thread(thread, taxonomy),
        }

    return {
        "origin": "general",
        "themeKey": "general_opportunity",
        "label": "通用机会",
        "matchedTerms": [],
    }


def emergent_label_from_thread(thread: dict[str, Any], taxonomy: dict[str, Any]) -> str:
    headline = first_non_empty(thread.get("headline"), thread.get("businessMeaning"), "本轮涌现主题")
    text = re.split(r"(形成|具备|适合|方向|机会|场景|验证)", headline, maxsplit=1)[0]
    text = re.sub(r"[，,。；;：:]+", " ", text).strip()
    stop_terms = taxonomy_stop_terms(taxonomy) | {"假发", "刘海", "补发", "自然", "独立"}
    for stop in stop_terms:
        text = text.replace(stop, "")
    text = re.sub(r"\s+", "", text)
    return truncate_text(text or headline, 18)


def emergent_terms_from_thread(thread: dict[str, Any], taxonomy: dict[str, Any]) -> list[str]:
    """Return short, focused terms for an emergent theme.

    The old behavior packed the truncated long label as the first term and
    then collected every Chinese run of 2+ chars from the thread, producing
    keyTerms like ['想购买到轻薄的片但找不到合适的品牌…', 'thread', '001', ...].
    We now reuse `emergent_terms_from_threads` with the single-thread group so
    callers downstream (thesis title, brief link fission) get clean tokens.
    """
    return emergent_terms_from_threads([thread], taxonomy)


def media_urls_from_block(block: dict[str, Any]) -> list[dict[str, str]]:
    facts = block.get("facts") if isinstance(block.get("facts"), dict) else {}
    evidence_id = str(block.get("evidenceId") or "")
    assets: list[dict[str, str]] = []
    for field, asset_type in VISUAL_MEDIA_FIELDS.items():
        url = str(facts.get(field) or block.get(field) or "").strip()
        if not url:
            continue
        assets.append(
            {
                "assetType": asset_type,
                "url": url,
                "sourceEvidenceId": evidence_id,
                "displayRole": "representative" if not assets else "supporting",
                "caption": first_non_empty(facts.get("title"), facts.get("goodsName"), facts.get("desc"), "视觉证据图"),
                "traceStatus": "found",
            }
        )
    return assets


def stage_for_evidence_id(evidence_id: str, source_facts: dict[str, Any]) -> str:
    for stage, fact in source_facts.items():
        if isinstance(fact, dict) and evidence_id in as_list(fact.get("evidenceIds")):
            return stage
    return "evidence"


def reference_reason_for_stage(stage: str) -> str:
    return {
        "demand": "用于确认真实用户需求和购买意图",
        "trend": "用于确认增长方向和扩散速度",
        "visual": "用于确认视觉承诺和展示方式",
        "shelf": "用于确认货架承接、竞品和差异化",
    }.get(stage, "用于支撑核心洞察")


def build_reference_facts_by_stage_top5(
    data: dict[str, dict[str, Any]], source_facts: dict[str, Any], key_evidence: list[str]
) -> list[dict[str, Any]]:
    index = evidence_index(data.get("evidence", {}))
    groups: list[dict[str, Any]] = []
    stage_titles = {"demand": "需求事实", "trend": "趋势事实", "visual": "视觉事实", "shelf": "货架事实"}
    for stage in ("demand", "trend", "visual", "shelf"):
        stage_fact = source_facts.get(stage) if isinstance(source_facts.get(stage), dict) else {}
        stage_ids = [str(item) for item in as_list(stage_fact.get("evidenceIds")) if str(item).strip()]
        fallback_ids = [evidence_id for evidence_id in key_evidence if stage_for_evidence_id(evidence_id, source_facts) == stage]
        references: list[dict[str, str]] = []
        for evidence_id in ordered_unique(stage_ids + fallback_ids):
            block = index.get(evidence_id)
            if not block:
                continue
            snippet = evidence_snippet(block)
            if not snippet:
                continue
            references.append(
                {
                    "factId": f"ref_{stage}_{len(references) + 1:03d}",
                    "sourceStage": stage,
                    "factText": truncate_text(snippet, 140),
                    "sourceLabel": stage_titles[stage],
                    "reasonUsed": reference_reason_for_stage(stage),
                    "traceEvidenceId": evidence_id,
                }
            )
            if len(references) >= 5:
                break
        groups.append({"sourceStage": stage, "sourceLabel": stage_titles[stage], "facts": references})
    return groups


def collect_visual_assets(data: dict[str, dict[str, Any]], limit: int = 4) -> list[dict[str, str]]:
    index = evidence_index(data.get("evidence", {}))
    assets: list[dict[str, str]] = []
    seen_urls: set[str] = set()
    for promise in as_list(data.get("visual", {}).get("visualPromises")):
        if not isinstance(promise, dict):
            continue
        for asset in as_list(promise.get("visualEvidenceAssets")):
            if not isinstance(asset, dict):
                continue
            url = str(asset.get("url") or "").strip()
            evidence_id = str(asset.get("sourceEvidenceId") or "").strip()
            block = index.get(evidence_id)
            raw_urls = {item["url"] for item in media_urls_from_block(block)} if block else set()
            if not url or url in seen_urls or (raw_urls and url not in raw_urls):
                continue
            seen_urls.add(url)
            assets.append(
                {
                    "assetType": str(asset.get("assetType") or "supportingImage"),
                    "url": url,
                    "sourceEvidenceId": evidence_id,
                    "displayRole": str(asset.get("displayRole") or ("representative" if len(assets) == 0 else "supporting")),
                    "caption": str(asset.get("caption") or first_non_empty(promise.get("promise"), "视觉证据图")),
                    "traceStatus": "found",
                }
            )
            if len(assets) >= limit:
                return assets
        for evidence_id in evidence_refs(promise):
            block = index.get(evidence_id)
            if not block:
                continue
            for asset in media_urls_from_block(block):
                if asset["url"] in seen_urls:
                    continue
                seen_urls.add(asset["url"])
                asset["displayRole"] = "representative" if len(assets) == 0 else "supporting"
                assets.append(asset)
                if len(assets) >= limit:
                    return assets
    return assets


def taxonomy_anchors(taxonomy: dict[str, Any]) -> list[dict[str, Any]]:
    return seed_theme_anchors(taxonomy)


def taxonomy_stop_terms(taxonomy: dict[str, Any]) -> set[str]:
    return {str(item).strip() for item in as_list(taxonomy.get("genericStopTerms")) if str(item).strip()}


def theme_terms_from_text(taxonomy: dict[str, Any], *values: Any) -> list[str]:
    text = recursive_text(list(values))
    terms_out: list[str] = []
    stop_terms = taxonomy_stop_terms(taxonomy)
    for anchor in taxonomy_anchors(taxonomy):
        for term in as_list(anchor.get("terms")):
            term = str(term or "").strip()
            if term and term not in stop_terms and term in text:
                terms_out.append(term)
    return ordered_unique(terms_out)[:8]


def emergent_terms_from_threads(threads: list[dict[str, Any]], taxonomy: dict[str, Any]) -> list[str]:
    """D-3.2: emergent themes do NOT have clean keyword anchors by definition.
    
    Instead of attempting to extract noun-phrases via character-level slicing
    (which produced garbage like '的刘海假' / '可服务真'), we return an empty
    list. Downstream callers (`core_terms_for_thesis`,
    `build_business_opportunity_thesis`) detect this and switch to an
    emergent-specific thesis template that does not require core terms.
    """
    return []


def theme_signature(thread: dict[str, Any], taxonomy: dict[str, Any]) -> str:
    return str(theme_match_for_thread(thread, taxonomy).get("themeKey") or "general_opportunity")


def thread_priority(thread: dict[str, Any]) -> tuple[int, str]:
    return (THREAD_PATTERN_PRIORITY.get(str(thread.get("crossStagePattern") or ""), 20), str(thread.get("threadId") or ""))


def theme_title_from_threads(threads: list[dict[str, Any]]) -> str:
    for thread in sorted(threads, key=thread_priority):
        headline = str(thread.get("headline") or "").strip()
        if headline:
            return truncate_text(headline, 48)
    return "候选机会验证主题"


def theme_title_for_candidate(
    threads: list[dict[str, Any]],
    taxonomy: dict[str, Any],
    match: dict[str, Any] | None = None,
) -> str:
    title = theme_title_from_threads(threads)
    if not title.startswith("目标方向"):
        return title
    terms = ordered_unique(
        as_list((match or {}).get("matchedTerms"))
        + theme_terms_from_text(taxonomy, threads)
    )
    raw_text = recursive_text(threads)
    if not terms:
        terms = [term for term in ("高颅顶", "遮白发", "遮发缝", "裸感", "无边", "轻薄", "自然") if term in raw_text]
    selected = [term for term in ("高颅顶", "遮白发", "裸感", "无边", "轻薄", "自然") if term in terms]
    if not selected:
        selected = [str(term) for term in terms if str(term).strip()]
    if selected:
        return f"{''.join(selected[:2])}方向具备跨阶段共振"
    return title


def theme_meaning_from_threads(threads: list[dict[str, Any]]) -> str:
    for thread in sorted(threads, key=thread_priority):
        meaning = str(thread.get("businessMeaning") or "").strip()
        if meaning:
            return meaning
    return "该主题具备进入低成本验证的证据链。"


def metric_refs_for_candidates(metric_matrix: dict[str, Any] | None) -> list[str]:
    return ["metrics/metric_matrix.json"] if metric_matrix else []


_THEME_LINK_FIELDS = {
    "demand": "linkedDemandSignalIds",
    "trend": "linkedTrendSignalIds",
    "visual": "linkedVisualPromiseIds",
    "shelf": "linkedShelfSignalIds",
}


_SIGNAL_ID_RE = re.compile(r"\b(ds|ts|vp|sf)_\d{3,}\b")


def _detail_fact_text(fact: dict[str, Any]) -> str:
    parts: list[str] = []
    label = fact.get("label")
    if isinstance(label, str):
        parts.append(label)
    value = fact.get("value")
    if isinstance(value, str):
        parts.append(value)
    elif isinstance(value, list):
        parts.extend(str(item) for item in value if isinstance(item, (str, int, float)))
    return " ".join(parts)


def _detail_fact_isolation_filter(
    detail_facts: list[dict[str, Any]],
    own_signal_ids: set[str],
) -> list[dict[str, Any]]:
    """Drop detailFacts whose text only references other cards' signal ids.

    A fact is kept when:
      - it cites no signal-id-shaped tokens (general context line); or
      - it cites at least one id that is part of own_signal_ids.
    A fact is dropped only when every cited id falls outside own_signal_ids
    AND the own set itself is non-empty (we cannot meaningfully isolate when
    a card has no own signal references for this stage).
    """
    if not detail_facts:
        return detail_facts
    if not own_signal_ids:
        return detail_facts
    kept: list[dict[str, Any]] = []
    for fact in detail_facts:
        if not isinstance(fact, dict):
            kept.append(fact)
            continue
        text = _detail_fact_text(fact)
        cited_ids = set(_SIGNAL_ID_RE.findall(text))
        cited_full = {match.group(0) for match in _SIGNAL_ID_RE.finditer(text)}
        if not cited_full:
            kept.append(fact)
            continue
        if cited_full & own_signal_ids:
            kept.append(fact)
    return kept


def signal_evidence_index(data: dict[str, dict[str, Any]]) -> dict[tuple[str, str], list[str]]:
    """Build (stage, signalId) -> [evidenceId] from reasoning outputs."""
    idx: dict[tuple[str, str], list[str]] = {}
    for s in as_list(data.get("demand", {}).get("demandSignals")):
        if isinstance(s, dict) and s.get("signalId"):
            idx[("demand", str(s["signalId"]))] = [str(e) for e in as_list(s.get("supportingEvidenceIds")) if str(e).strip()]
    for s in as_list(data.get("trend", {}).get("trendSignals")):
        if isinstance(s, dict) and s.get("signalId"):
            idx[("trend", str(s["signalId"]))] = [str(e) for e in as_list(s.get("supportingEvidenceIds")) if str(e).strip()]
    for p in as_list(data.get("visual", {}).get("visualPromises")):
        if isinstance(p, dict) and p.get("promiseId"):
            idx[("visual", str(p["promiseId"]))] = [str(e) for e in as_list(p.get("supportingEvidenceIds")) if str(e).strip()]
    for s in as_list(data.get("shelf", {}).get("shelfFitSignals")):
        if isinstance(s, dict) and s.get("signalId"):
            idx[("shelf", str(s["signalId"]))] = [str(e) for e in as_list(s.get("supportingEvidenceIds")) if str(e).strip()]
    return idx


def assign_signal_ownership(themes: list[dict[str, Any]], threads_by_id: dict[str, dict[str, Any]]) -> dict[tuple[str, str], str]:
    """For identity-clustered themes, decide which themeKey owns each (stage, signalId).

    Returns {(stage, signal_id): owning_themeKey}. Signals not in the map have no
    exclusive owner (cross-card legacy behavior).
    """
    identity_themes = [t for t in themes if str(t.get("themeOrigin") or "") == "identity"]
    if len(identity_themes) < 2:
        return {}
    refs_per_theme: dict[str, dict[str, set[str]]] = {}
    for theme in identity_themes:
        key = str(theme.get("themeKey") or "")
        refs: dict[str, set[str]] = {"demand": set(), "trend": set(), "visual": set(), "shelf": set()}
        for tid in as_list(theme.get("linkedInsightThreadIds")):
            thread = threads_by_id.get(str(tid)) or {}
            for stage, values in linked_signal_refs_from_thread(thread).items():
                refs[stage].update(values)
        refs_per_theme[key] = refs
    ownership: dict[tuple[str, str], str] = {}
    for stage in ("demand", "trend", "visual", "shelf"):
        signal_to_themes: dict[str, list[str]] = {}
        for key, refs in refs_per_theme.items():
            for sid in refs.get(stage, set()):
                signal_to_themes.setdefault(sid, []).append(key)
        for sid, keys in signal_to_themes.items():
            if len(keys) == 1:
                ownership[(stage, sid)] = keys[0]
                continue
            def score(theme_key: str) -> tuple[int, int, str]:
                refs = refs_per_theme.get(theme_key, {})
                has_demand = 1 if refs.get("demand") else 0
                stage_count = sum(1 for s in ("demand", "trend", "visual", "shelf") if refs.get(s))
                return (has_demand, stage_count, theme_key)
            keys_sorted = sorted(keys, key=score, reverse=True)
            ownership[(stage, sid)] = keys_sorted[0]
    return ownership


def project_evidence_chain_for_theme(
    theme: dict[str, Any],
    threads_by_id: dict[str, dict[str, Any]],
    source_facts: dict[str, Any],
    multi_theme: bool = False,
    signal_ownership: dict[tuple[str, str], str] | None = None,
    signal_evidence_idx: dict[tuple[str, str], list[str]] | None = None,
) -> dict[str, Any]:
    """Per-card evidenceChain projection for preserve_taxonomy_split.

    Each candidate card gets its own evidenceChain[stage] whose signalIds /
    evidenceIds are restricted to ids that this theme's own threads cite.
    detailFacts and keyFacts stay verbatim from the global stage fact (they
    describe the stage context, not card-specific data). When a theme's
    threads cite no ids for a stage, the projected node carries empty
    signalIds / evidenceIds with status="unrepresented" so downstream skills
    can detect cross-card isolation gaps.

    When multi_theme=True, detailFacts are additionally soft-projected: any
    fact whose value/label only cites other cards' ds_/ts_/vp_/sf_ ids is
    dropped so recursive_text-driven downstream copy stops cross-card
    bleed-through. Single-theme callers leave detailFacts untouched.
    """
    out: dict[str, Any] = {}
    own_thread_ids = [str(tid) for tid in as_list(theme.get("linkedInsightThreadIds")) if str(tid)]
    theme_key = str(theme.get("themeKey") or "")
    for stage in ("demand", "trend", "visual", "shelf"):
        global_fact = source_facts.get(stage) if isinstance(source_facts, dict) else None
        if not isinstance(global_fact, dict):
            out[stage] = {}
            continue
        link_field = _THEME_LINK_FIELDS[stage]
        own_signal_ids: list[str] = []
        own_evidence_ids: list[str] = []
        for tid in own_thread_ids:
            thread = threads_by_id.get(tid) or {}
            for sid in as_list(thread.get(link_field)):
                sid_s = str(sid)
                if sid_s and sid_s not in own_signal_ids:
                    own_signal_ids.append(sid_s)
            for eid in as_list(thread.get("supportingEvidenceIds")):
                eid_s = str(eid)
                if eid_s and eid_s not in own_evidence_ids:
                    own_evidence_ids.append(eid_s)
        global_signal_ids = {str(sid) for sid in as_list(global_fact.get("signalIds")) if str(sid)}
        global_evidence_ids = {str(eid) for eid in as_list(global_fact.get("evidenceIds")) if str(eid)}
        own_signal_ids = [sid for sid in own_signal_ids if sid in global_signal_ids]
        own_evidence_ids = [eid for eid in own_evidence_ids if eid in global_evidence_ids]
        # E-3: for identity-clustered cards, only keep signals this theme exclusively owns
        # Soft mode: signals shared across themes still appear in each card; we only
        # tag shared status downstream so cards differentiate via demand-side identity
        # rather than by stripping evidence. Hard exclusion led to empty cards on
        # datasets with single trend/shelf signals.
        shared_stage_signal_count = 0
        if signal_ownership and theme_key:
            shared_stage_signal_count = sum(
                1
                for sid in own_signal_ids
                if signal_ownership.get((stage, sid), theme_key) != theme_key
            )
        # E-3: collapse evidenceIds to those reachable from listed signals only
        if signal_evidence_idx is not None:
            evidence_from_owned: list[str] = []
            seen: set[str] = set()
            for sid in own_signal_ids:
                for eid in signal_evidence_idx.get((stage, sid), []):
                    if eid in global_evidence_ids and eid not in seen:
                        seen.add(eid)
                        evidence_from_owned.append(eid)
            own_evidence_ids = evidence_from_owned
        projected = dict(global_fact)
        projected["signalIds"] = own_signal_ids
        if shared_stage_signal_count:
            projected["sharedSignalCount"] = shared_stage_signal_count
        projected["evidenceIds"] = own_evidence_ids
        if not own_signal_ids and not own_evidence_ids:
            projected["status"] = "unrepresented"
        if multi_theme:
            global_facts_list = global_fact.get("detailFacts")
            if isinstance(global_facts_list, list):
                projected["detailFacts"] = _detail_fact_isolation_filter(
                    list(global_facts_list),
                    set(own_signal_ids),
                )
        out[stage] = projected
    return out


def build_candidate_themes(report: dict[str, Any], data: dict[str, dict[str, Any]], metric_matrix: dict[str, Any] | None, resolved: dict[str, Any], artifact_root: Path | None = None) -> list[dict[str, Any]]:
    threads = [thread for thread in as_list(report.get("insightThreads")) if isinstance(thread, dict)]
    taxonomy = resolved.get("opportunityThemeTaxonomy") if isinstance(resolved.get("opportunityThemeTaxonomy"), dict) else {}
    policy = resolved.get("themeClusteringPolicy") if isinstance(resolved.get("themeClusteringPolicy"), dict) else {}
    fallback_mode = str(policy.get("fallbackMode") or taxonomy.get("defaultThemeFallback") or "merge_to_primary")
    metric_matrix = metric_matrix or {}
    coverage_data = own_goods_covered_terms(metric_matrix, resolved, taxonomy, artifact_root=artifact_root)
    if not threads:
        core = report.get("coreSynthesis", {}).get("coreSummary", {})
        refs = as_list(core.get("supportingEvidenceIds"))[:12]
        return [
            {
                "themeId": "theme_001",
                "themeKey": "primary",
                "title": truncate_text(first_non_empty(core.get("oneLineInsight"), "候选机会验证主题"), 48),
                "businessMeaning": first_non_empty(core.get("businessMeaning"), "当前洞察需要进入候选机会验证。"),
                "linkedInsightThreadIds": [],
                "sourceEvidenceRefs": refs,
                "sourceMetricRefs": metric_refs_for_candidates(metric_matrix),
                "keyTerms": theme_terms_from_text(taxonomy, report),
                "crossStagePatterns": [],
                "themeProvenance": {
                    "origin": "emergent",
                    "themeKey": "primary",
                    "label": truncate_text(first_non_empty(core.get("oneLineInsight"), "候选机会验证主题"), 36),
                    "matchedTerms": theme_terms_from_text(taxonomy, report),
                    "sourceThreadIds": [],
                    "sourceEvidenceRefs": refs,
                    "linkedSignalRefs": {"demand": [], "trend": [], "visual": [], "shelf": []},
                    "provenanceNote": "未发现可用 insight thread，按核心洞察生成本轮涌现主题。",
                },
            }
        ]
    if not taxonomy_anchors(taxonomy) or fallback_mode == "merge_to_primary_without_taxonomy":
        refs = ordered_unique(
            [
                str(ref)
                for thread in threads
                for ref in as_list(thread.get("supportingEvidenceIds"))
                if str(ref).strip()
            ]
        )
        return [
            {
                "themeId": "theme_001",
                "themeKey": "primary",
                "title": theme_title_for_candidate(threads, taxonomy),
                "businessMeaning": theme_meaning_from_threads(threads),
                "linkedInsightThreadIds": ordered_unique([str(thread.get("threadId") or "") for thread in threads if thread.get("threadId")]),
                "sourceEvidenceRefs": refs[:12],
                "sourceMetricRefs": metric_refs_for_candidates(metric_matrix),
                "keyTerms": [],
                "crossStagePatterns": ordered_unique([str(thread.get("crossStagePattern") or "") for thread in threads if thread.get("crossStagePattern")]),
                "themeProvenance": build_theme_provenance(
                    origin="emergent",
                    theme_key="primary",
                    label=theme_title_for_candidate(threads, taxonomy),
                    matched_terms=[],
                    group=threads,
                    refs=refs[:12],
                    coverage_data=coverage_data,
                ),
            }
        ]
    grouped: dict[str, list[dict[str, Any]]] = {}
    match_by_signature: dict[str, dict[str, Any]] = {}
    cluster_mode = str(policy.get("mode") or "")
    use_identity_clustering = cluster_mode == "cluster_by_thread_identity"
    for thread in sorted(threads, key=thread_priority):
        if use_identity_clustering:
            ident = thread.get("threadIdentity") if isinstance(thread.get("threadIdentity"), dict) else {}
            fingerprint = str(ident.get("fingerprint") or "")
            if not fingerprint or fingerprint.endswith("|_unknown") and fingerprint.count("_unknown") >= 3:
                # 指纹缺失，回退到 taxonomy 匹配
                match = theme_match_for_thread(thread, taxonomy)
                signature = str(match.get("themeKey") or "general_opportunity")
            else:
                signature = f"identity::{fingerprint}"
                match = {
                    "origin": "identity",
                    "themeKey": signature,
                    "label": _identity_group_label(ident),
                    "matchedTerms": _identity_group_terms(ident),
                }
        else:
            match = theme_match_for_thread(thread, taxonomy)
            signature = str(match.get("themeKey") or "general_opportunity")
        grouped.setdefault(signature, []).append(thread)
        match_by_signature.setdefault(signature, match)
    if not use_identity_clustering:
        merge_overlapping_emergent_groups(grouped, match_by_signature, coverage_data=coverage_data)
    # `preserve_taxonomy_split` keeps every taxonomy theme as its own card; the
    # default `merge_to_primary` collapses general_opportunity into the strongest
    # named theme so g1 single-card baselines stay byte-stable.
    if not use_identity_clustering and fallback_mode != "preserve_taxonomy_split":
        if len(grouped) > 1 and "general_opportunity" in grouped:
            target = next((key for key in grouped if key != "general_opportunity"), "")
            if target:
                grouped[target].extend(grouped.pop("general_opportunity"))
    themes: list[dict[str, Any]] = []
    for index, (signature, group) in enumerate(grouped.items(), start=1):
        refs = ordered_unique(
            [
                str(ref)
                for thread in group
                for ref in as_list(thread.get("supportingEvidenceIds"))
                if str(ref).strip()
            ]
        )
        match = match_by_signature.get(signature, {})
        is_identity_group = str(match.get("origin") or "") == "identity"
        if is_identity_group:
            primary_ident = group[0].get("threadIdentity") if isinstance(group[0].get("threadIdentity"), dict) else {}
            humanized_title = _identity_group_humanized_title(primary_ident or {})
        else:
            primary_ident = {}
            humanized_title = ""
        # D-3.2: emergent themes have no matchedTerms; fall back to extracting
        # short tokens from thread headlines so downstream thesis/brief have
        # usable keyTerms instead of stuffing the whole headline as one term.
        seed_matched = as_list(match.get("matchedTerms"))
        taxonomy_text_terms = theme_terms_from_text(taxonomy, group)
        if str(match.get("origin") or "emergent") == "emergent" and not seed_matched and not taxonomy_text_terms:
            emergent_terms = emergent_terms_from_threads(group, taxonomy)
        else:
            emergent_terms = []
        key_terms = ordered_unique(seed_matched + taxonomy_text_terms + emergent_terms)[:8]
        themes.append(
            {
                "themeId": f"theme_{index:03d}",
                "themeKey": signature,
                "themeOrigin": str(match.get("origin") or "emergent"),
                "identityFingerprint": signature.replace("identity::", "") if signature.startswith("identity::") else "",
                "title": humanized_title or theme_title_for_candidate(group, taxonomy, match),
                "businessMeaning": theme_meaning_from_threads(group),
                "linkedInsightThreadIds": ordered_unique([str(thread.get("threadId") or "") for thread in group if thread.get("threadId")]),
                "sourceEvidenceRefs": refs[:12],
                "sourceMetricRefs": metric_refs_for_candidates(metric_matrix),
                "keyTerms": key_terms,
                "crossStagePatterns": ordered_unique([str(thread.get("crossStagePattern") or "") for thread in group if thread.get("crossStagePattern")]),
                "themeProvenance": build_theme_provenance(
                    origin=str(match.get("origin") or "emergent"),
                    theme_key=signature,
                    label=str(match.get("label") or theme_title_for_candidate(group, taxonomy, match)),
                    matched_terms=key_terms,
                    group=group,
                    refs=refs[:12],
                    coverage_data=coverage_data,
                ),
            }
        )
    return themes


def thread_signal_set(group: list[dict[str, Any]]) -> set[str]:
    signals: set[str] = set()
    for thread in group:
        for refs in linked_signal_refs_from_thread(thread).values():
            signals.update(refs)
    return signals


def thread_evidence_set(group: list[dict[str, Any]]) -> set[str]:
    return {
        str(ref)
        for thread in group
        for ref in as_list(thread.get("supportingEvidenceIds"))
        if str(ref).strip()
    }


def merge_overlapping_emergent_groups(
    grouped: dict[str, list[dict[str, Any]]],
    match_by_signature: dict[str, dict[str, Any]],
    coverage_data: dict[str, Any] | None = None,
) -> None:
    coverage_data = coverage_data or {}
    by_theme = coverage_data.get("byThemeKey") if isinstance(coverage_data.get("byThemeKey"), dict) else {}
    seed_keys = [
        key
        for key, match in match_by_signature.items()
        if match.get("origin") == "seed" and key in grouped
    ]
    # P7-D-2: filter out fully_covered seeds so emergent themes can stay independent
    eligible_seed_keys = []
    for key in seed_keys:
        cov = by_theme.get(key) if isinstance(by_theme.get(key), dict) else {}
        verdict = cov.get("verdict") if cov else ""
        if verdict != "fully_covered":
            eligible_seed_keys.append(key)
    if not eligible_seed_keys:
        return
    for key in list(grouped):
        match = match_by_signature.get(key, {})
        if match.get("origin") != "emergent":
            continue
        signals = thread_signal_set(grouped[key])
        evidence = thread_evidence_set(grouped[key])
        target = ""
        best_overlap = 0
        for seed_key in eligible_seed_keys:
            seed_cluster = grouped[seed_key]
            if not seed_cluster:
                continue
            # Legacy behavior: compare against seed_cluster[0] only (not full union)
            # to preserve byte-stability. enumerate path uses separate jaccard logic.
            seed_signals = thread_signal_set([seed_cluster[0]])
            seed_evidence = thread_evidence_set([seed_cluster[0]])
            overlap = len(signals & seed_signals) * 10 + len(evidence & seed_evidence)
            if overlap > best_overlap:
                best_overlap = overlap
                target = seed_key
        if target and best_overlap > 0:
            grouped[target].extend(grouped.pop(key))
            match_by_signature.pop(key, None)


def build_theme_provenance(
    *,
    origin: str,
    theme_key: str,
    label: str,
    matched_terms: list[str],
    group: list[dict[str, Any]],
    refs: list[str],
    coverage_data: dict[str, Any] | None = None,
) -> dict[str, Any]:
    linked: dict[str, list[str]] = {"demand": [], "trend": [], "visual": [], "shelf": []}
    for thread in group:
        thread_refs = linked_signal_refs_from_thread(thread)
        for stage, values in thread_refs.items():
            linked[stage].extend(values)
    linked = {stage: ordered_unique(values) for stage, values in linked.items()}
    normalized_origin = origin if origin in {"seed", "emergent", "mixed", "identity"} else "emergent"
    if normalized_origin == "seed":
        note = "这是品类先验主题，本次因洞察线程和证据命中而生成候选机会。"
    elif normalized_origin == "mixed":
        note = "这是品类先验与本轮涌现信号共同支撑的候选机会。"
    elif normalized_origin == "identity":
        note = "这是按机会卡核心定义（场景×人群×痛点）切分的独立主题。"
    else:
        note = "这是本轮洞察线程中新发现且有证据支撑的涌现主题。"
    
    coverage_data = coverage_data or {}
    by_theme = coverage_data.get("byThemeKey") if isinstance(coverage_data.get("byThemeKey"), dict) else {}
    theme_cov = by_theme.get(theme_key) if isinstance(by_theme.get(theme_key), dict) else {}
    
    coverage_status: dict[str, Any] = {}
    if theme_cov:
        coverage_status = {
            "ownCoveredTerms": theme_cov.get("coveredTerms") or [],
            "uncoveredTerms": theme_cov.get("uncoveredTerms") or [],
            "coveredOwnGoodsIds": theme_cov.get("coveredOwnGoodsIds") or [],
            "coverageRatio": theme_cov.get("coverageRatio") or 0.0,
            "verdict": theme_cov.get("verdict") or "uncovered",
        }
    elif by_theme and normalized_origin in {"emergent", "mixed"}:
        # P7-D-2: emergent/mixed 主题不在 themeAnchors 中，但只要本轮存在 own
        # 商品覆盖度计算（by_theme 非空），就显式标 uncovered，避免下游 brief
        # 拿不到 verdict 字段。
        coverage_status = {
            "ownCoveredTerms": [],
            "uncoveredTerms": list(matched_terms),
            "coveredOwnGoodsIds": [],
            "coverageRatio": 0.0,
            "verdict": "uncovered",
        }
    
    result = {
        "origin": normalized_origin,
        "themeKey": theme_key,
        "label": label,
        "matchedTerms": matched_terms,
        "sourceThreadIds": ordered_unique([str(thread.get("threadId") or "") for thread in group if thread.get("threadId")]),
        "sourceEvidenceRefs": refs,
        "linkedSignalRefs": linked,
        "provenanceNote": note,
    }
    
    if coverage_status:
        result["coverageStatus"] = coverage_status
    
    return result


def initial_action_paths_for_theme(theme: dict[str, Any], metric_matrix: dict[str, Any] | None, resolved: dict[str, Any]) -> list[str]:
    metric_matrix = metric_matrix or {}
    own_summary = metric_matrix.get("ownProductPerformance", {}).get("summary", {}) if isinstance(metric_matrix.get("ownProductPerformance"), dict) else {}
    try:
        own_goods_count = int(float(own_summary.get("ownGoodsCount") or 0))
    except (TypeError, ValueError):
        own_goods_count = 0
    overlay = resolved.get("clientOverlayStatus") if isinstance(resolved.get("clientOverlayStatus"), dict) else {}
    policy = resolved.get("clientOpportunityPolicy") if isinstance(resolved.get("clientOpportunityPolicy"), dict) else {}
    order: list[str] = []
    if own_goods_count > 0 or overlay.get("enterpriseDataAvailable"):
        order.append("modify_existing_product")
    order.extend(["content_validation", "shelf_repair", "new_product_validation"])
    for rule in as_list(policy.get("policyRules")):
        if isinstance(rule, dict) and rule.get("recommendedActionType"):
            order.append(str(rule.get("recommendedActionType")))
    if not order:
        order.append("observe")
    return ordered_unique(order)


def detail_fact_value(fact: dict[str, Any], label_text: str) -> str:
    for item in as_list(fact.get("detailFacts")):
        if isinstance(item, dict) and item.get("label") == label_text:
            return str(item.get("value") or "").strip()
    return ""


def product_scope_from_facts(evidence_chain: dict[str, Any], theme: dict[str, Any], multi_theme: bool = False) -> str:
    text = recursive_text(evidence_chain)
    descriptor_parts: list[str] = []
    if "自然" in text:
        descriptor_parts.append("自然")
    if "轻薄" in text or "精致" in text:
        descriptor_parts.append("轻薄")
    descriptor = "".join(ordered_unique(descriptor_parts))
    if "刘海" in text and ("补发" in text or "假发" in text):
        base = f"{descriptor or '自然'}刘海补发片"
    else:
        label_text = str(theme.get("themeProvenance", {}).get("label") or theme.get("title") or "候选机会")
        base = f"{label_text}机会"
    if multi_theme:
        label = str((theme.get("themeProvenance") or {}).get("label") or "").strip()
        if label and label not in base:
            # D-3.2: truncate long emergent labels in product scope suffix
            if len(label) > 12:
                label = label[:12] + "…"
            return f"{base}·{label}"
    return base


def core_terms_for_thesis(theme: dict[str, Any], evidence_chain: dict[str, Any], multi_theme: bool = False) -> str:
    terms_in = [str(item) for item in as_list(theme.get("keyTerms")) if str(item).strip()]
    matched = [str(item) for item in as_list((theme.get("themeProvenance") or {}).get("matchedTerms")) if str(item).strip()]
    provenance = theme.get("themeProvenance") if isinstance(theme.get("themeProvenance"), dict) else {}
    coverage = provenance.get("coverageStatus") if isinstance(provenance.get("coverageStatus"), dict) else {}
    
    # D-3.1: prioritize uncoveredTerms when coverageStatus exists
    uncovered = [str(t) for t in as_list(coverage.get("uncoveredTerms")) if str(t).strip()]
    
    if multi_theme:
        # multi-theme: prefer uncovered > matched > keyTerms
        prioritized = ordered_unique(uncovered + matched + terms_in)[:2]
        if len(prioritized) >= 2:
            return " + ".join(prioritized)
        if prioritized:
            return prioritized[0]
    
    text = recursive_text([theme, evidence_chain])
    # single-theme: prefer uncovered, then preferred domain terms
    preferred = [term for term in ("高颅顶", "遮白发", "裸感", "无边", "轻薄", "自然") if term in uncovered or term in terms_in or term in text]
    # put uncovered first
    selected = ordered_unique(uncovered + preferred + terms_in)[:2]
    if len(selected) >= 2:
        return " + ".join(selected)
    if selected:
        return selected[0]
    
    # D-3.2: emergent theme fallback: extract high-freq terms from thread headlines
    label = str(provenance.get("label") or "").strip()
    if provenance.get("origin") == "emergent" and len(label) > 20:
        # label is too long (e.g. full headline sentence), extract shorter tokens
        import re
        tokens = re.findall(r'[\u4e00-\u9fff]{2,6}', label)  # 2-6 char Chinese words
        freq_tokens = [t for t in tokens if label.count(t) >= 1 and t not in ("假发", "刘海", "补发", "女片", "头顶")]
        if freq_tokens:
            return freq_tokens[0]
    
    return label if len(label) <= 12 else label[:12] + "…"


_THEME_PAIN_BY_KEY: dict[str, str] = {
    "demand_pain_chain": "发量焦虑用户",
    "shelf_consistency_chain": "对货架承接质量敏感的用户",
    "demand_visual_alignment": "依赖视觉证明决策的用户",
    "visual_consistency_chain": "依赖视觉证明决策的用户",
    "demand_trend_alignment": "趋势上升期的目标用户",
    "demand_shelf_fit": "想要直达货架承接的用户",
}


def target_pain_for_thesis(
    evidence_chain: dict[str, Any],
    theme: dict[str, Any] | None = None,
    multi_theme: bool = False,
) -> str:
    if multi_theme and isinstance(theme, dict):
        key = str((theme.get("themeProvenance") or {}).get("themeKey") or "").strip()
        if key in _THEME_PAIN_BY_KEY:
            return _THEME_PAIN_BY_KEY[key]
    demand = evidence_chain.get("demand") if isinstance(evidence_chain.get("demand"), dict) else {}
    text = recursive_text([demand, evidence_chain])
    if "发量焦虑" in text or ("发量" in text and "焦虑" in text):
        return "发量焦虑用户"
    if ("头顶扁塌" in text or "高颅顶" in text or "遮白发" in text or "遮发缝" in text) and (
        "补发" in text or "刘海" in text or "假发" in text
    ):
        return "发量焦虑用户"
    customer = detail_fact_value(demand, "用户人群")
    if customer:
        return customer.replace("用户", "").strip() + "用户"
    if any(term in text for term in ("焦虑", "痛点", "顾虑", "困扰", "需求")):
        return "目标用户核心痛点"
    return "目标用户核心痛点"


_THEME_ACTION_BY_PATTERN: dict[str, str] = {
    "visual_shelf_consistency": "对齐主图和详情页与货架视觉承诺",
    "demand_visual_alignment": "用真人近景内容承接需求场景",
    "demand_shelf_fit": "把需求锚点直接挂到货架承接位",
    "demand_trend_alignment": "在趋势上升期做内容裂变验证",
    "full_chain_thread": "用端到端样本做转化验证",
}


def verifiable_action_for_thesis(
    evidence_chain: dict[str, Any],
    risk_summary: dict[str, Any],
    theme: dict[str, Any] | None = None,
    multi_theme: bool = False,
) -> str:
    if multi_theme and isinstance(theme, dict):
        patterns = [str(p) for p in as_list(theme.get("crossStagePatterns")) if str(p).strip()]
        for p in patterns:
            if p in _THEME_ACTION_BY_PATTERN:
                return _THEME_ACTION_BY_PATTERN[p]
    text = recursive_text([evidence_chain.get("visual"), evidence_chain.get("shelf"), risk_summary])
    if any(term in text for term in ("近景", "证明", "评价", "主图")):
        return "补齐真人近景证明素材"
    paths = as_list(evidence_chain.get("initialActionPaths")) if isinstance(evidence_chain, dict) else []
    if paths:
        return "用标题、主图和详情页做低成本验证"
    return "设计低成本验证动作"


def supply_gap_for_thesis(evidence_chain: dict[str, Any], risk_summary: dict[str, Any]) -> str:
    shelf = evidence_chain.get("shelf") if isinstance(evidence_chain.get("shelf"), dict) else {}
    candidates = [
        detail_fact_value(shelf, "货架缺口"),
        detail_fact_value(shelf, "企业缺口"),
        "、".join(str(item) for item in as_list(risk_summary.get("gaps")) if str(item).strip()),
        "、".join(str(item) for item in as_list(risk_summary.get("risks")) if str(item).strip()),
    ]
    return first_non_empty(*candidates, "需要继续确认竞品承接、证明素材和我方差异化空间。")


def own_feasibility_for_thesis(metric_matrix: dict[str, Any] | None) -> str:
    matrix = metric_matrix or {}
    own = matrix.get("ownProductPerformance", {}) if isinstance(matrix.get("ownProductPerformance"), dict) else {}
    summary = own.get("summary", {}) if isinstance(own.get("summary"), dict) else {}
    try:
        count = int(float(summary.get("ownGoodsCount") or 0))
    except (TypeError, ValueError):
        count = 0
    if count > 0:
        amount = summary.get("realAmount")
        suffix = f"，观察期成交金额 ¥{amount}" if amount not in (None, "") else ""
        return f"已有 {count} 个自有商品或经营指标可用于改品验证{suffix}。"
    return "暂未发现可直接承接的自有商品，需先做内容或小样验证。"


def trend_signal_for_thesis(evidence_chain: dict[str, Any]) -> str:
    trend = evidence_chain.get("trend") if isinstance(evidence_chain.get("trend"), dict) else {}
    return first_non_empty(
        detail_fact_value(trend, "扩散依据"),
        trend.get("summary"),
        detail_fact_value(trend, "趋势名称"),
        "趋势/增长信号仍需补充。",
    )


def demand_for_thesis(evidence_chain: dict[str, Any]) -> str:
    demand = evidence_chain.get("demand") if isinstance(evidence_chain.get("demand"), dict) else {}
    return first_non_empty(
        detail_fact_value(demand, "痛点/任务"),
        detail_fact_value(demand, "期待结果"),
        demand.get("summary"),
        "真实需求仍需补充。",
    )


def build_business_opportunity_thesis(
    *,
    theme: dict[str, Any],
    evidence_chain: dict[str, Any],
    metric_matrix: dict[str, Any] | None,
    risk_summary: dict[str, Any],
    multi_theme: bool = False,
) -> dict[str, str]:
    provenance = theme.get("themeProvenance") if isinstance(theme.get("themeProvenance"), dict) else {}
    has_theme_slice = any(
        as_list(fact.get("signalIds")) or as_list(fact.get("evidenceIds"))
        for fact in evidence_chain.values()
        if isinstance(fact, dict)
    )
    if not has_theme_slice:
        label_text = str(provenance.get("label") or theme.get("title") or "候选机会")
        product_scope = f"{label_text}验证机会"
        core_terms = label_text
        target_pain = "该场景用户"
        action_text = "补齐该场景专属需求和转化证据"
        title = f"{product_scope}：用{core_terms}承接{target_pain}，并{action_text}"
        return {
            "title": title,
            "validatedDemand": first_non_empty(theme.get("businessMeaning"), "该主题仍需补充专属需求证据。"),
            "trendOrGrowthSignal": "该主题来自本轮洞察线程，仍需补充专属趋势或成交增长验证。",
            "supplyGap": "缺少该主题独立的货架承接、竞品对比和我方 SKU 证明。",
            "ownFeasibility": own_feasibility_for_thesis(metric_matrix),
            "verifiableAction": action_text,
            "proofGap": "缺少该主题专属需求、货架和转化证据。",
        }

    product_scope = product_scope_from_facts(evidence_chain, theme, multi_theme=multi_theme)
    core_terms = core_terms_for_thesis(theme, evidence_chain, multi_theme=multi_theme)
    target_pain = target_pain_for_thesis(evidence_chain, theme=theme, multi_theme=multi_theme)
    action_text = verifiable_action_for_thesis(evidence_chain, risk_summary, theme=theme, multi_theme=multi_theme)

    # D-3.1: when own goods already fully cover this theme's seed terms,
    # rewrite the title from "用 X 承接 Y" (do what we already do) to
    # "在已覆盖 X 基础上，补 uncovered/optimization" (do what we don't yet).
    # D-3.2: emergent themes with no keyTerms use a different template.
    coverage = provenance.get("coverageStatus") if isinstance(provenance.get("coverageStatus"), dict) else {}
    verdict = str(coverage.get("verdict") or "")
    own_covered = [str(t) for t in as_list(coverage.get("ownCoveredTerms")) if str(t).strip()]
    uncovered = [str(t) for t in as_list(coverage.get("uncoveredTerms")) if str(t).strip()]
    key_terms = [str(t) for t in as_list(theme.get("keyTerms")) if str(t).strip()]
    origin = str(provenance.get("origin") or "")
    
    # emergent theme with no clean keyTerms: use label-based template
    if origin == "emergent" and not key_terms:
        label = str(provenance.get("label") or "")
        if len(label) > 12:
            label = label[:12] + "…"
        title = f"{product_scope}：补齐{label}的专属需求证据，并{action_text}"
    elif verdict == "fully_covered" and own_covered:
        covered_phrase = "+".join(own_covered[:2])
        if uncovered:
            optimization = f"补{uncovered[0]}并{action_text}"
        else:
            optimization = f"用反向证据指引{action_text}"
        title = f"{product_scope}：在已覆盖{covered_phrase}基础上，{optimization}"
    elif verdict == "partially_covered" and uncovered:
        title = f"{product_scope}：补{uncovered[0]}承接{target_pain}，并{action_text}"
    else:
        title = f"{product_scope}：用{core_terms}承接{target_pain}，并{action_text}"
    return {
        "title": title,
        "validatedDemand": demand_for_thesis(evidence_chain),
        "trendOrGrowthSignal": trend_signal_for_thesis(evidence_chain),
        "supplyGap": supply_gap_for_thesis(evidence_chain, risk_summary),
        "ownFeasibility": own_feasibility_for_thesis(metric_matrix),
        "verifiableAction": action_text,
        "proofGap": first_non_empty(
            "、".join(str(item) for item in as_list(risk_summary.get("gaps")) if str(item).strip()),
            supply_gap_for_thesis(evidence_chain, risk_summary),
        ),
    }


def build_candidate_opportunity_cards_doc(
    *,
    artifact_root: Path,
    report: dict[str, Any],
    data: dict[str, dict[str, Any]],
    metric_matrix: dict[str, Any] | None,
    resolved: dict[str, Any],
) -> dict[str, Any]:
    themes = build_candidate_themes(report, data, metric_matrix, resolved, artifact_root=artifact_root)
    synthesis = report.get("coreSynthesis") if isinstance(report.get("coreSynthesis"), dict) else {}
    logic = synthesis.get("supportingLogic") if isinstance(synthesis.get("supportingLogic"), dict) else {}
    source_facts = logic.get("sourceFacts") if isinstance(logic.get("sourceFacts"), dict) else {}
    metric_summary = report.get("metricSummary") if isinstance(report.get("metricSummary"), dict) else {}
    risk_summary = synthesis.get("riskAndGapSummary") if isinstance(synthesis.get("riskAndGapSummary"), dict) else {}
    metric_matrix = metric_matrix or {}
    overlay_status = resolved.get("clientOverlayStatus") if isinstance(resolved.get("clientOverlayStatus"), dict) else {}
    enterprise_status = resolved.get("enterpriseDataStatus") if isinstance(resolved.get("enterpriseDataStatus"), dict) else {}
    evidence_idx = evidence_index(data.get("evidence", {}) if isinstance(data.get("evidence"), dict) else {})
    # When the operator opts into preserve_taxonomy_split, evidenceChain[stage]
    # gets projected onto each theme's own thread set so per-card signalIds /
    # evidenceIds do not duplicate across cards. Default merge_to_primary path
    # keeps the legacy global copy (g1 byte-stable).
    policy = resolved.get("themeClusteringPolicy") if isinstance(resolved.get("themeClusteringPolicy"), dict) else {}
    taxonomy_for_fb = resolved.get("opportunityThemeTaxonomy") if isinstance(resolved.get("opportunityThemeTaxonomy"), dict) else {}
    fallback_mode_local = str(policy.get("fallbackMode") or taxonomy_for_fb.get("defaultThemeFallback") or "merge_to_primary")
    multi_theme_local = (fallback_mode_local == "preserve_taxonomy_split") or len(themes) > 1
    threads_by_id = {
        str(thr.get("threadId")): thr
        for thr in as_list(report.get("insightThreads"))
        if isinstance(thr, dict) and thr.get("threadId")
    }
    signal_ownership = assign_signal_ownership(themes, threads_by_id)
    signal_evidence_idx = signal_evidence_index(data) if signal_ownership else None
    cards: list[dict[str, Any]] = []
    issues: list[str] = []
    for index, theme in enumerate(themes, start=1):
        opportunity_id = f"opportunity_{index:03d}"
        if multi_theme_local:
            evidence_chain = project_evidence_chain_for_theme(
                theme, threads_by_id, source_facts, multi_theme=(len(themes) > 1),
                signal_ownership=signal_ownership,
                signal_evidence_idx=signal_evidence_idx,
            )
        else:
            evidence_chain = {stage: source_facts.get(stage, {}) for stage in ("demand", "trend", "visual", "shelf")}
        # E-3: when ownership is enforced, recompute card-level sourceEvidenceRefs from owned chain
        if signal_ownership:
            owned_evidence_union: list[str] = []
            seen_ev: set[str] = set()
            for stage in ("demand", "trend", "visual", "shelf"):
                for eid in as_list(evidence_chain.get(stage, {}).get("evidenceIds")):
                    eid_s = str(eid)
                    if eid_s and eid_s not in seen_ev:
                        seen_ev.add(eid_s)
                        owned_evidence_union.append(eid_s)
            refs = owned_evidence_union[:12]
        else:
            refs = ordered_unique([str(ref) for ref in as_list(theme.get("sourceEvidenceRefs")) if str(ref).strip()])
        legacy_title = str(theme.get("title") or "候选机会验证主题")
        thesis = build_business_opportunity_thesis(
            theme=theme,
            evidence_chain=evidence_chain,
            metric_matrix=metric_matrix,
            risk_summary=risk_summary,
            multi_theme=(len(themes) > 1),
        )
        provenance = theme.get("themeProvenance") if isinstance(theme.get("themeProvenance"), dict) else {}
        provisional_card_for_hints = {"evidenceChain": evidence_chain}
        optimization_hints = optimization_hints_from_counter(provisional_card_for_hints, evidence_idx)
        cards.append(
            {
                "opportunityId": opportunity_id,
                "themeId": str(theme.get("themeId") or f"theme_{index:03d}"),
                "title": thesis["title"],
                "legacyTitle": legacy_title,
                "oneLineOpportunity": thesis["title"],
                "businessMeaning": str(theme.get("businessMeaning") or ""),
                "businessOpportunityThesis": thesis,
                "themeProvenance": provenance,
                "linkedInsightThreadIds": as_list(theme.get("linkedInsightThreadIds")),
                "sourceEvidenceRefs": refs,
                "sourceMetricRefs": as_list(theme.get("sourceMetricRefs")) or metric_refs_for_candidates(metric_matrix),
                "keyTerms": as_list(theme.get("keyTerms")),
                "crossStagePatterns": as_list(theme.get("crossStagePatterns")),
                "evidenceChain": evidence_chain,
                "optimizationHints": optimization_hints,
                "metricSupport": {
                    "contentEngagement": metric_matrix.get("contentEngagement", {}),
                    "marketCompetition": metric_matrix.get("marketCompetition", {}),
                    "ownProductPerformance": metric_matrix.get("ownProductPerformance", {}),
                    "metricSummary": metric_summary,
                },
                "clientOverlayStatus": overlay_status,
                "enterpriseDataStatus": enterprise_status,
                "initialActionPaths": initial_action_paths_for_theme(theme, metric_matrix, resolved),
                "riskAndGapSummary": risk_summary,
                "visualEvidenceAssets": as_list(synthesis.get("visualEvidenceAssets"))[:3],
                "traceRefs": {
                    "sourceInsightThreadIds": as_list(theme.get("linkedInsightThreadIds")),
                    "sourceEvidenceRefs": refs,
                    "sourceMetricRefs": as_list(theme.get("sourceMetricRefs")) or metric_refs_for_candidates(metric_matrix),
                    "originalThreadHeadline": legacy_title,
                    "themeProvenance": provenance,
                },
            }
        )
        if not as_list(theme.get("linkedInsightThreadIds")):
            issues.append(f"{opportunity_id}: candidate must cite insight thread")
        if not refs:
            issues.append(f"{opportunity_id}: candidate must cite evidence")
    quality = {"overallPass": not issues, "score": 100 if not issues else max(0, 100 - len(issues) * 20), "issues": issues, "warnings": []}
    return {
        "taskId": report.get("taskId") or artifact_root.name,
        "skillName": "candidate-opportunity-card",
        "createdAt": now_iso(),
        "inputRefs": {
            "artifactRoot": str(artifact_root),
            "insightReportRef": "insight/insight_report.json",
            "metricMatrixRef": METRIC_MATRIX_REL if metric_matrix else None,
            "resolvedParameterPackRef": "strategy/resolved_parameter_pack.json",
        },
        "candidateOpportunityCards": cards,
        "qualityEval": quality,
    }


def level_from_hint(value: float) -> str:
    if value >= 0.74:
        return "strong"
    if value >= 0.58:
        return "medium"
    if value > 0:
        return "weak"
    return "unknown"


def dimension_fact(
    *,
    level: str,
    numeric_hint: float,
    business_reason: str,
    supporting_fact_refs: list[str] | None = None,
    supporting_evidence_ids: list[str] | None = None,
    gaps: list[str] | None = None,
    quality_status: str = "supported",
) -> dict[str, Any]:
    return {
        "level": level,
        "numericHint": round(clamp(numeric_hint), 4),
        "businessReason": business_reason,
        "supportingFactRefs": supporting_fact_refs or [],
        "supportingEvidenceIds": supporting_evidence_ids or [],
        "gaps": gaps or [],
        "qualityStatus": quality_status,
    }


def clamp(value: float, low: float = 0.0, high: float = 1.0) -> float:
    return max(low, min(high, value))


def source_fact_refs_for_stage(card: dict[str, Any], stage: str) -> tuple[list[str], list[str], list[str]]:
    fact = card.get("evidenceChain", {}).get(stage, {}) if isinstance(card.get("evidenceChain"), dict) else {}
    if not isinstance(fact, dict):
        return [], [], []
    evidence_ids = [str(item) for item in as_list(fact.get("evidenceIds")) if str(item).strip()]
    signal_ids = [str(item) for item in as_list(fact.get("signalIds")) if str(item).strip()]
    gaps = [str(item) for item in as_list(fact.get("keyFacts")) if "待补" in str(item) or "缺少" in str(item)]
    return signal_ids, evidence_ids, gaps


def data_quality_hint(report: dict[str, Any], metric_matrix: dict[str, Any] | None) -> tuple[float, list[str]]:
    report_ok = report.get("qualityEval", {}).get("overallPass") is True
    metric_ok = bool(metric_matrix and metric_matrix.get("qualityEval", {}).get("overallPass") is True)
    warnings = as_list((metric_matrix or {}).get("dataQuality", {}).get("warnings")) if metric_matrix else ["指标矩阵缺失"]
    if report_ok and metric_ok and not warnings:
        return 0.86, []
    if report_ok and metric_ok:
        return 0.68, [str(item) for item in warnings]
    return 0.45, [str(item) for item in warnings] or ["报告或指标质量需要复核"]


def own_product_fit_fact(card: dict[str, Any]) -> dict[str, Any]:
    own_summary = card.get("metricSupport", {}).get("ownProductPerformance", {}).get("summary", {}) if isinstance(card.get("metricSupport"), dict) else {}
    try:
        own_goods_count = int(float(own_summary.get("ownGoodsCount") or 0))
    except (TypeError, ValueError):
        own_goods_count = 0
    if own_goods_count > 0:
        return dimension_fact(
            level="medium",
            numeric_hint=0.68,
            business_reason="已发现自有商品和经营指标，可进入企业适配判断。",
            supporting_fact_refs=["metric_matrix.ownProductPerformance"],
            supporting_evidence_ids=[],
            gaps=["仍需确认具体 SKU、主图、评价与价格带承接。"],
        )
    return dimension_fact(
        level="unknown",
        numeric_hint=0.5,
        business_reason="未发现可用自有商品指标，暂不判断企业承接能力。",
        supporting_fact_refs=[],
        supporting_evidence_ids=[],
        gaps=["缺少自有商品目录或经营指标。"],
        quality_status="unknown",
    )


def client_policy_fit_fact(resolved: dict[str, Any]) -> dict[str, Any]:
    policy = resolved.get("clientOpportunityPolicy") if isinstance(resolved.get("clientOpportunityPolicy"), dict) else {}
    rules = as_list(policy.get("policyRules"))
    if rules:
        return dimension_fact(
            level="medium",
            numeric_hint=0.66,
            business_reason="已发现客户策略规则，可用于客户适配排序和后续动作方案。",
            supporting_fact_refs=[str(rule.get("ruleId") or f"rule_{idx}") for idx, rule in enumerate(rules, start=1) if isinstance(rule, dict)],
            supporting_evidence_ids=[],
            gaps=[],
        )
    return dimension_fact(
        level="unavailable",
        numeric_hint=0.5,
        business_reason="未提供客户策略，保持通用品类判断。",
        supporting_fact_refs=[],
        supporting_evidence_ids=[],
        gaps=[],
        quality_status="unavailable",
    )


def build_dimension_facts_for_card(card: dict[str, Any], report: dict[str, Any], metric_matrix: dict[str, Any] | None, resolved: dict[str, Any]) -> tuple[dict[str, Any], dict[str, Any], list[dict[str, Any]]]:
    source_refs = [str(item) for item in as_list(card.get("sourceEvidenceRefs")) if str(item).strip()]
    ref_bonus = min(len(source_refs), 10) * 0.01
    demand_signals, demand_evidence, demand_gaps = source_fact_refs_for_stage(card, "demand")
    trend_signals, trend_evidence, trend_gaps = source_fact_refs_for_stage(card, "trend")
    visual_signals, visual_evidence, visual_gaps = source_fact_refs_for_stage(card, "visual")
    shelf_signals, shelf_evidence, shelf_gaps = source_fact_refs_for_stage(card, "shelf")
    metric_matrix = metric_matrix or {}
    content_summary = metric_matrix.get("contentEngagement", {}).get("summary", {}) if isinstance(metric_matrix.get("contentEngagement"), dict) else {}
    try:
        interactions = float(content_summary.get("interactionCount") or 0)
    except (TypeError, ValueError):
        interactions = 0.0
    core = report.get("coreSynthesis", {}).get("coreSummary", {})
    evidence_strength = str(core.get("evidenceStrength") or "")
    demand_hint = (0.78 if evidence_strength == "validated" and demand_evidence else 0.62 if demand_evidence else 0.35) + ref_bonus
    trend_hint = (0.66 if trend_evidence else 0.4) + ref_bonus
    content_hint = 0.48 + min(interactions, 1000) / 2500
    visual_hint = (0.66 if visual_evidence else 0.42) + ref_bonus / 2
    shelf_hint = (0.66 if shelf_evidence else 0.38) + ref_bonus
    competition_hint = 0.64 if shelf_evidence else 0.45
    data_hint, data_gaps = data_quality_hint(report, metric_matrix)
    action_paths = as_list(card.get("initialActionPaths"))
    execution_hint = 0.55 + min(len(action_paths), 5) * 0.04
    base = {
        "demandStrength": dimension_fact(
            level=level_from_hint(demand_hint),
            numeric_hint=demand_hint,
            business_reason="存在明确用户痛点和购买意图证据。" if demand_evidence else "需求证据不足，不能仅凭视觉或货架信号判断需求成立。",
            supporting_fact_refs=demand_signals,
            supporting_evidence_ids=demand_evidence,
            gaps=demand_gaps or ([] if demand_evidence else ["缺少真实需求证据。"]),
            quality_status="supported" if demand_evidence else "needs_evidence",
        ),
        "trendStrength": dimension_fact(
            level=level_from_hint(trend_hint),
            numeric_hint=trend_hint,
            business_reason="趋势与增长事实指向该机会方向。" if trend_evidence else "趋势证据不足。",
            supporting_fact_refs=trend_signals,
            supporting_evidence_ids=trend_evidence,
            gaps=trend_gaps or ([] if trend_evidence else ["缺少该机会的趋势或增长证据。"]),
            quality_status="supported" if trend_evidence else "needs_evidence",
        ),
        "contentPotential": dimension_fact(
            level=level_from_hint(content_hint),
            numeric_hint=content_hint,
            business_reason="内容互动指标可支持低成本内容验证。",
            supporting_fact_refs=["metric_matrix.contentEngagement"] if metric_matrix else [],
            supporting_evidence_ids=visual_evidence or source_refs[:6],
            gaps=[] if interactions and content_hint >= 0.58 else ["内容互动强度仍需继续验证。"] if interactions else ["缺少内容互动指标。"],
            quality_status="supported" if interactions else "needs_evidence",
        ),
        "visualConsistency": dimension_fact(
            level=level_from_hint(visual_hint),
            numeric_hint=visual_hint,
            business_reason="视觉证据能证明展示方式和视觉承诺，但不能单独证明真实需求。",
            supporting_fact_refs=visual_signals,
            supporting_evidence_ids=visual_evidence,
            gaps=visual_gaps or ([] if visual_evidence else ["缺少该机会的视觉承诺或证明素材证据。"]),
            quality_status="supported" if visual_evidence else "needs_evidence",
        ),
        "shelfFit": dimension_fact(
            level=level_from_hint(shelf_hint),
            numeric_hint=shelf_hint,
            business_reason="货架事实显示该方向存在商品化承接。" if shelf_evidence else "货架承接证据不足。",
            supporting_fact_refs=shelf_signals,
            supporting_evidence_ids=shelf_evidence,
            gaps=shelf_gaps or ([] if shelf_evidence else ["缺少该机会的货架承接、竞品或自有商品证据。"]),
            quality_status="supported" if shelf_evidence else "needs_evidence",
        ),
        "competitionGap": dimension_fact(
            level=level_from_hint(competition_hint),
            numeric_hint=competition_hint,
            business_reason="真实竞品与差异化信息需要纳入后续验证。",
            supporting_fact_refs=shelf_signals,
            supporting_evidence_ids=shelf_evidence,
            gaps=["需要继续确认差异化角度和同质化风险。"] if shelf_evidence else ["缺少真实竞品对比证据。"],
            quality_status="supported" if shelf_evidence else "needs_evidence",
        ),
        "dataQuality": dimension_fact(
            level=level_from_hint(data_hint),
            numeric_hint=data_hint,
            business_reason="综合报告质量与指标矩阵质量决定该机会是否适合进入评分。",
            supporting_fact_refs=["insight_report.qualityEval", "metric_matrix.qualityEval"],
            supporting_evidence_ids=[],
            gaps=data_gaps,
            quality_status="supported" if data_hint >= 0.58 else "needs_review",
        ),
        "executionFeasibility": dimension_fact(
            level=level_from_hint(execution_hint),
            numeric_hint=execution_hint,
            business_reason="候选机会已有初步验证路径，可进入 score-gate 排序。",
            supporting_fact_refs=[f"actionPath:{path}" for path in action_paths],
            supporting_evidence_ids=source_refs[:6],
            gaps=[] if action_paths else ["缺少初步验证路径。"],
            quality_status="supported" if action_paths else "needs_review",
        ),
    }
    client = {
        "clientPolicyFit": client_policy_fit_fact(resolved),
        "ownProductFit": own_product_fit_fact(card),
        "enterpriseCapabilityFit": dimension_fact(
            level="unknown",
            numeric_hint=0.5,
            business_reason="本轮未读取企业能力画像，执行能力仅能按验证假设处理。",
            supporting_fact_refs=[],
            supporting_evidence_ids=[],
            gaps=["缺少 enterprise capability/constraint/evidence 输入。"],
            quality_status="unknown",
        ),
        "constraintRisk": dimension_fact(
            level="medium",
            numeric_hint=0.5,
            business_reason="未发现明确强约束，但正式执行前仍需复核合规、供应链和素材约束。",
            supporting_fact_refs=[],
            supporting_evidence_ids=[],
            gaps=["缺少企业约束画像。"],
            quality_status="unknown",
        ),
    }
    gate_facts: list[dict[str, Any]] = []
    gaps_text = recursive_text({"base": base, "risk": card.get("riskAndGapSummary")})
    if any(word in gaps_text for word in ("证明", "待补", "缺少", "仍需")):
        gate_facts.append({"gate": "promiseProofGap", "triggerCandidate": True, "businessReason": "主图、评价、需求或货架证明仍存在缺口。", "sourceFactRefs": ["riskAndGapSummary"]})
    if not demand_evidence:
        gate_facts.append({"gate": "noDemandEvidence", "triggerCandidate": True, "businessReason": "候选机会缺少真实需求证据。", "sourceFactRefs": []})
    if evidence_strength == "visual_only":
        gate_facts.append({"gate": "visualOnlyClaim", "triggerCandidate": True, "businessReason": "当前主要来自视觉承诺，不能升级为真实需求。", "sourceFactRefs": visual_signals})
    return base, client, gate_facts


def build_opportunity_evaluation_matrix_doc(
    *,
    artifact_root: Path,
    candidate_doc: dict[str, Any],
    report: dict[str, Any],
    metric_matrix: dict[str, Any] | None,
    resolved: dict[str, Any],
) -> dict[str, Any]:
    overlay = resolved.get("clientOverlayStatus") if isinstance(resolved.get("clientOverlayStatus"), dict) else {}
    evaluations: list[dict[str, Any]] = []
    issues: list[str] = []
    for card in as_list(candidate_doc.get("candidateOpportunityCards")):
        if not isinstance(card, dict):
            continue
        base, client, gate_facts = build_dimension_facts_for_card(card, report, metric_matrix, resolved)
        opportunity_id = str(card.get("opportunityId") or "")
        evaluations.append(
            {
                "opportunityId": opportunity_id,
                "baseDimensionFacts": base,
                "clientOverlayDimensionFacts": client,
                "candidateTriggeredGateFacts": gate_facts,
                "evaluationBoundary": "维度事实用于评分输入，不代表最终排序或立项决策。",
            }
        )
        for dimension, fact in base.items():
            if not fact.get("businessReason"):
                issues.append(f"{opportunity_id}: {dimension} missing businessReason")
            if fact.get("level") == "strong" and not fact.get("supportingEvidenceIds") and dimension != "dataQuality":
                issues.append(f"{opportunity_id}: strong {dimension} must cite evidence")
            if fact.get("level") == "weak" and not fact.get("gaps"):
                issues.append(f"{opportunity_id}: weak {dimension} must record gaps")
        if base["demandStrength"]["supportingEvidenceIds"] == base["visualConsistency"]["supportingEvidenceIds"] and not base["demandStrength"]["supportingFactRefs"]:
            issues.append(f"{opportunity_id}: visual evidence cannot be the only demandStrength support")
    quality = {"overallPass": not issues, "score": 100 if not issues else max(0, 100 - len(issues) * 20), "issues": issues, "warnings": []}
    return {
        "taskId": report.get("taskId") or artifact_root.name,
        "skillName": "opportunity-evaluation-matrix",
        "createdAt": now_iso(),
        "inputRefs": {
            "artifactRoot": str(artifact_root),
            "candidateOpportunityCardsRef": "insight/candidate_opportunity_cards.json",
            "insightReportRef": "insight/insight_report.json",
            "metricMatrixRef": METRIC_MATRIX_REL if metric_matrix else None,
            "resolvedParameterPackRef": "strategy/resolved_parameter_pack.json",
        },
        "evaluationProfile": {
            "dimensionVersion": "0.1.0",
            "genericTrackAvailable": True,
            "clientOverlayAvailable": bool(overlay.get("clientOverlayAvailable") or overlay.get("policyAvailable") or overlay.get("enterpriseDataAvailable")),
        },
        "opportunityEvaluations": evaluations,
        "qualityEval": quality,
    }


def path_label(path: str) -> str:
    return {
        "modify_existing_product": "改品优化",
        "new_product_validation": "新品 / 新 SKU 验证",
        "content_validation": "内容验证",
        "client_specific_content_validation": "客户内容验证",
        "link_fission_test": "链接裂变测试",
        "shelf_repair": "货架修复",
        "observe": "观察",
    }.get(path, path or "观察")


def render_candidate_metric_support(card: dict[str, Any]) -> str:
    metric_support = card.get("metricSupport") if isinstance(card.get("metricSupport"), dict) else {}
    content = metric_support.get("contentEngagement", {}) if isinstance(metric_support.get("contentEngagement"), dict) else {}
    content_summary = content.get("summary", {}) if isinstance(content.get("summary"), dict) else {}
    market = metric_support.get("marketCompetition", {}) if isinstance(metric_support.get("marketCompetition"), dict) else {}
    own_product = metric_support.get("ownProductPerformance", {}) if isinstance(metric_support.get("ownProductPerformance"), dict) else {}
    own_summary = own_product.get("summary", {}) if isinstance(own_product.get("summary"), dict) else {}
    competitor = market.get("trueCompetitors", {}) if isinstance(market.get("trueCompetitors"), dict) else {}
    own_market = market.get("ownMarketPerformance", {}) if isinstance(market.get("ownMarketPerformance"), dict) else {}
    return f"""
      <div class="metric-panels">
        <div><b>内容互动</b><strong>{escape(content_summary.get('interactionCount', 0))}</strong><span>内容数 {escape(content_summary.get('contentCount', 0))}</span></div>
        <div><b>市场与真实竞品</b><strong>{len(as_list(competitor.get('topRevenueGoods')))}</strong><span>自有市场商品 {len(as_list(own_market.get('topRevenueGoods')))}</span></div>
        <div><b>自有商品</b><strong>{escape(own_summary.get('ownGoodsCount', 0))}</strong><span>成交金额 {escape(own_summary.get('realAmount', 0))}</span></div>
      </div>
    """


def render_candidate_evidence_chain(card: dict[str, Any]) -> str:
    chain = card.get("evidenceChain") if isinstance(card.get("evidenceChain"), dict) else {}
    titles = {"demand": "需求事实", "trend": "趋势事实", "visual": "视觉事实", "shelf": "货架事实"}
    blocks: list[str] = []
    for stage in ("demand", "trend", "visual", "shelf"):
        fact = chain.get(stage) if isinstance(chain.get(stage), dict) else {}
        detail_items = []
        for detail_item in as_list(fact.get("detailFacts"))[:4]:
            if not isinstance(detail_item, dict):
                continue
            if detail_item.get("label") in {"信号", "证据"}:
                continue
            detail_items.append(f"<dt>{escape(detail_item.get('label'))}</dt><dd>{escape(detail_item.get('value'))}</dd>")
        details = f"<dl>{''.join(detail_items)}</dl>" if detail_items else ""
        blocks.append(
            f"""
            <div class="fact">
              <b>{escape(titles[stage])}</b>
              <p>{escape(fact.get('summary') or '待补')}</p>
              {details}
            </div>
            """
        )
    return f"<div class=\"fact-chain\">{''.join(blocks)}</div>"


def render_candidate_media(card: dict[str, Any]) -> str:
    assets = [asset for asset in as_list(card.get("visualEvidenceAssets")) if isinstance(asset, dict) and asset.get("url")]
    if not assets:
        return ""
    figures = []
    for asset in assets[:3]:
        caption = first_non_empty(asset.get("caption"), "视觉证据图")
        figures.append(
            f"""
            <figure>
              <img src="{escape(asset.get('url'))}" alt="{escape(caption)}" loading="lazy" />
              <figcaption>{escape(caption)}</figcaption>
            </figure>
            """
        )
    return f"<div class=\"media-grid\">{''.join(figures)}</div>"


def render_candidate_card(card: dict[str, Any]) -> str:
    action_paths = [path_label(str(path)) for path in as_list(card.get("initialActionPaths"))]
    risk = card.get("riskAndGapSummary") if isinstance(card.get("riskAndGapSummary"), dict) else {}
    risks = as_list(risk.get("risks"))[:6]
    gaps = as_list(risk.get("gaps"))[:6]
    boundary = as_list(risk.get("nonUpgradeableClaims"))[:4]
    action_html = "".join(f"<li>{escape(item)}</li>" for item in action_paths) or "<li>观察</li>"
    risk_html = "".join(f"<li>{escape(item)}</li>" for item in ordered_unique([str(item) for item in risks + gaps + boundary if str(item).strip()])) or "<li>暂无明确风险，仍需按验证流程推进。</li>"
    return f"""
      <article class="candidate-card">
        <section class="panel overview">
          <h2>候选机会总览</h2>
          <h3>{escape(card.get('title'))}</h3>
          <p>{escape(card.get('businessMeaning'))}</p>
          <div class="chips">{''.join(f'<span>{escape(term)}</span>' for term in as_list(card.get('keyTerms'))[:6])}</div>
        </section>
        <section class="panel metrics">
          <h2>关键指标支撑</h2>
          {render_candidate_metric_support(card)}
        </section>
        <section class="panel wide">
          <h2>证据与事实链</h2>
          {render_candidate_media(card)}
          {render_candidate_evidence_chain(card)}
        </section>
        <section class="panel">
          <h2>初步验证路径</h2>
          <ul>{action_html}</ul>
        </section>
        <section class="panel">
          <h2>风险与缺口</h2>
          <ul>{risk_html}</ul>
        </section>
      </article>
    """


def render_candidate_opportunity_cards_html(candidate_doc: dict[str, Any]) -> str:
    cards_html = "\n".join(
        render_candidate_card(card)
        for card in as_list(candidate_doc.get("candidateOpportunityCards"))
        if isinstance(card, dict)
    )
    return f"""<!doctype html>
<html lang="zh-CN">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>候选机会卡</title>
  <style>
    :root {{ --bg:#f6f3ef; --panel:#fffdf9; --ink:#20201d; --muted:#6f6b63; --line:rgba(40,36,30,.14); --accent:#b23a48; --blue:#2f5f78; --green:#23745b; }}
    * {{ box-sizing:border-box; }}
    body {{ margin:0; background:var(--bg); color:var(--ink); font-family:-apple-system,BlinkMacSystemFont,"PingFang SC","Microsoft YaHei",sans-serif; line-height:1.6; }}
    main {{ width:min(1180px, calc(100% - 28px)); margin:0 auto; padding:24px 0 56px; }}
    header {{ border:1px solid var(--line); background:var(--panel); border-radius:8px; padding:18px; margin-bottom:18px; }}
    h1 {{ margin:0 0 8px; font-size:32px; letter-spacing:0; }}
    header p {{ margin:0; color:var(--muted); }}
    .candidate-card {{ display:grid; grid-template-columns:repeat(2,minmax(0,1fr)); gap:16px; margin-bottom:18px; }}
    .panel {{ background:var(--panel); border:1px solid var(--line); border-radius:8px; padding:18px; box-shadow:0 18px 42px rgba(60,45,35,.08); min-width:0; }}
    .panel.wide {{ grid-column:1 / -1; }}
    h2 {{ margin:0 0 10px; font-size:26px; line-height:1.16; letter-spacing:0; }}
    h3 {{ margin:0 0 8px; font-size:19px; line-height:1.3; letter-spacing:0; }}
    p {{ margin:0; color:var(--muted); }}
    ul {{ margin:0; padding-left:20px; }}
    li {{ margin:5px 0; }}
    .chips {{ display:flex; flex-wrap:wrap; gap:6px; margin-top:12px; }}
    .chips span {{ border:1px solid var(--line); border-radius:999px; padding:5px 8px; background:#fff; color:var(--blue); font-size:12px; font-weight:700; }}
    .metric-panels {{ display:grid; grid-template-columns:repeat(3,minmax(0,1fr)); gap:10px; }}
    .metric-panels div {{ background:#fff; border:1px solid var(--line); border-radius:8px; padding:10px; }}
    .metric-panels b, .metric-panels span {{ display:block; color:var(--muted); font-size:12px; }}
    .metric-panels strong {{ display:block; margin:4px 0; font-size:22px; color:var(--green); }}
    .media-grid {{ display:grid; grid-template-columns:repeat(3,minmax(0,1fr)); gap:8px; margin-bottom:12px; }}
    .media-grid figure {{ margin:0; border:1px solid var(--line); border-radius:8px; overflow:hidden; background:#fff; }}
    .media-grid img {{ width:100%; height:164px; object-fit:cover; display:block; }}
    .media-grid figcaption {{ padding:7px 8px; color:var(--muted); font-size:12px; line-height:1.35; }}
    .fact-chain {{ display:grid; grid-template-columns:repeat(2,minmax(0,1fr)); gap:10px; }}
    .fact {{ background:#fff; border:1px solid var(--line); border-radius:8px; padding:12px; }}
    .fact b {{ color:var(--blue); }}
    .fact p {{ margin:6px 0; font-size:13px; line-height:1.45; }}
    .fact dl {{ display:grid; grid-template-columns:80px minmax(0,1fr); gap:6px 8px; margin:8px 0 0; font-size:13px; }}
    .fact dt {{ color:var(--muted); font-weight:700; }}
    .fact dd {{ margin:0; overflow-wrap:anywhere; }}
    @media (max-width:820px) {{ main {{ width:min(100% - 18px, 480px); padding-top:12px; }} .candidate-card {{ grid-template-columns:1fr; }} .panel.wide {{ grid-column:auto; }} .metric-panels, .media-grid, .fact-chain {{ grid-template-columns:1fr; }} }}
  </style>
</head>
<body>
  <main>
    <header>
      <h1>候选机会卡</h1>
      <p>基于综合洞察、指标事实和四源证据链生成；不代表最终评分、排序或立项决策。</p>
    </header>
    {cards_html}
  </main>
</body>
</html>
"""


def merge_existing_extra_threads(artifact_root: Path, threads: list[dict[str, Any]]) -> list[dict[str, Any]]:
    existing_path = artifact_root / "insight/insight_report.json"
    if not existing_path.exists():
        return threads
    try:
        existing = load_json(existing_path)
    except Exception:
        return threads
    seen = {str(thread.get("threadId") or "") for thread in threads if isinstance(thread, dict)}
    merged = list(threads)
    for thread in as_list(existing.get("insightThreads")):
        if not isinstance(thread, dict):
            continue
        thread_id = str(thread.get("threadId") or "")
        if thread_id and thread_id not in seen:
            merged.append(thread)
            seen.add(thread_id)
    return merged


def shelf_own_market_performance(shelf: dict[str, Any]) -> dict[str, Any]:
    value = shelf.get("ownMarketPerformance")
    return value if isinstance(value, dict) else {}


def shelf_competitor_comparison(shelf: dict[str, Any]) -> dict[str, Any]:
    value = shelf.get("competitorComparison")
    return value if isinstance(value, dict) else {}


def shelf_market_known_label(shelf: dict[str, Any]) -> str:
    own_market = shelf_own_market_performance(shelf)
    if own_market.get("hasOwnMarketProof") is True:
        return "自有品牌市场承接已出现"
    comparison = shelf_competitor_comparison(shelf)
    brands = [str(item) for item in as_list(comparison.get("competitorBrands")) if str(item).strip()]
    if brands:
        return f"真实竞品承接：{shelf.get('competitorShelfFit', 'unknown')}（{ '、'.join(brands[:4]) }）"
    return f"竞品承接：{shelf.get('competitorShelfFit', 'unknown')}"


def shelf_market_risks(shelf: dict[str, Any]) -> list[str]:
    risks: list[str] = []
    own_market = shelf_own_market_performance(shelf)
    comparison = shelf_competitor_comparison(shelf)
    if own_market.get("hasOwnMarketProof") is True:
        risks.append("自有市场表现不能替代真实竞品差异化判断")
    if comparison.get("differentiationRequired") is True:
        risks.append("需要围绕真实竞品保留差异化证明")
    return risks


def intersects(left: dict[str, Any], right: dict[str, Any]) -> bool:
    if set(evidence_refs(left)).intersection(evidence_refs(right)):
        return True
    return bool(terms(left).intersection(terms(right)))


def quality_ok(output: dict[str, Any]) -> bool:
    quality = output.get("qualityEval") if isinstance(output.get("qualityEval"), dict) else {}
    return quality.get("overallPass") is True


def preflight_inputs(artifact_root: Path, strict: bool) -> tuple[dict[str, Any], dict[str, dict[str, Any]], dict[str, Any] | None]:
    issues: list[str] = []
    required_next_skill: str | None = None
    data: dict[str, dict[str, Any]] = {}
    next_skill_by_stage = {
        "evidence": "evidence-pack",
        "resolved": "parameter-pack-management",
        "demand": "demand-analysis",
        "trend": "trend-insight",
        "visual": "visual-demand-probe",
        "shelf": "shelf-fit-analysis",
    }
    labels_by_stage = {
        "trend": "trend output",
        "demand": "demand output",
        "visual": "visual output",
        "shelf": "shelf output",
    }
    for key, rel_path in INPUT_FILES.items():
        path = artifact_root / rel_path
        if not path.exists():
            if key == "trace":
                issues.append(f"missing analysis strategy trace: {path}")
            else:
                label_text = labels_by_stage.get(key, key)
                issues.append(f"missing {label_text}: {path}")
                required_next_skill = required_next_skill or next_skill_by_stage.get(key)
            continue
        data[key] = load_json(path)

    for key in ("demand", "trend", "visual", "shelf"):
        if key in data and not quality_ok(data[key]):
            issues.append(f"{key} source qualityEval.overallPass is not true")

    status = "passed"
    if issues:
        status = "failed" if strict or any(key not in data for key in ("evidence", "resolved", "demand", "trend", "visual", "shelf")) else "warning"
    preflight = {"status": status, "issues": issues, "requiredNextSkill": required_next_skill}
    return preflight, data, data.get("resolved")


def candidate(candidate_id: str, pattern: str, signal_refs: list[str], evidence_ids: list[str], reason: str, promoted: bool = True) -> dict[str, Any]:
    return {
        "candidateId": candidate_id,
        "crossStagePattern": pattern,
        "signalRefs": ordered_unique(signal_refs),
        "supportingEvidenceIds": ordered_unique(evidence_ids),
        "reason": reason,
        "promoted": promoted,
    }


def _norm_token(value: Any) -> str:
    s = str(value or "").strip()
    if not s or s.lower() in {"unknown", "null", "none", "_other"}:
        return ""
    return s


def derive_thread_identity(
    *,
    demand: dict[str, Any] | None = None,
    visual: dict[str, Any] | None = None,
    shelf: dict[str, Any] | None = None,
    category_id: str = "",
    category_name: str = "",
) -> dict[str, Any]:
    """Build category × scenario_key × customer_key × pain_key fingerprint for a thread.

    demand 是首选源（含 customer/scenario/painOrJob 三段 identity）；缺 demand 时用
    visual.audience_key + visual.visualScene_key 回退；shelf.gapType 作为 pain 回退；
    都缺时填 "_unknown"。fingerprint 字符串用于 thread 聚类。
    """
    d_id = demand.get("identity") if demand and isinstance(demand.get("identity"), dict) else {}
    v_id = visual.get("identity") if visual and isinstance(visual.get("identity"), dict) else {}
    s_id = shelf.get("identity") if shelf and isinstance(shelf.get("identity"), dict) else {}

    customer_key = _norm_token(d_id.get("customer_key")) or _norm_token(v_id.get("audience_key")) or "_unknown"
    scenario_key = _norm_token(d_id.get("scenario_key")) or _norm_token(v_id.get("visualScene_key")) or "_unknown"
    pain_key = (
        _norm_token(d_id.get("painOrJob_key"))
        or _norm_token(s_id.get("gapType"))
        or _norm_token(v_id.get("promiseType"))
        or "_unknown"
    )
    cat = _norm_token(category_id) or _norm_token(category_name) or "_unknown"
    fingerprint = "|".join([cat, scenario_key, customer_key, pain_key])
    return {
        "category": cat,
        "scenario_key": scenario_key,
        "customer_key": customer_key,
        "pain_key": pain_key,
        "fingerprint": fingerprint,
    }


def _humanize_token(value: str, label: str) -> str:
    s = (value or "").strip()
    if not s or s == "_unknown":
        return ""
    placeholder_visual_keys = {"general", "_other"}
    if s.lower() in placeholder_visual_keys:
        return ""
    return s


def _identity_group_humanized_title(ident: dict[str, Any]) -> str:
    """Generate a human-readable card title from threadIdentity fingerprint."""
    customer = _humanize_token(str(ident.get("customer_key") or ""), "customer")
    scenario = _humanize_token(str(ident.get("scenario_key") or ""), "scenario")
    pain = _humanize_token(str(ident.get("pain_key") or ""), "pain")
    if customer and scenario and pain:
        return truncate_text(f"{customer}·{scenario}·{pain}", 48)
    if customer and pain:
        return truncate_text(f"{customer}·{pain}", 48)
    if scenario and pain:
        return truncate_text(f"{scenario}·{pain}", 48)
    if pain:
        return truncate_text(f"待识别需求·{pain}", 48)
    if scenario:
        return truncate_text(f"{scenario}·待补充痛点", 48)
    if customer:
        return truncate_text(f"{customer}·待补充痛点", 48)
    return "待识别机会定义"


def _identity_group_label(ident: dict[str, Any]) -> str:
    title = _identity_group_humanized_title(ident)
    return truncate_text(title, 36)


def _identity_group_terms(ident: dict[str, Any]) -> list[str]:
    terms = []
    for key in ("customer_key", "scenario_key", "pain_key"):
        v = _humanize_token(str(ident.get(key) or ""), key)
        if v:
            terms.append(v)
    return ordered_unique(terms)[:8]


def thread_from_candidate(
    thread_id: str,
    pattern: str,
    *,
    demand: dict[str, Any] | None = None,
    trend: dict[str, Any] | None = None,
    visual: dict[str, Any] | None = None,
    shelf: dict[str, Any] | None = None,
    headline: str,
    business_meaning: str,
    known: list[str],
    hypothesis: list[str],
    missing: list[str],
    risks: list[str],
    next_step: str,
    confidence: str = "medium",
    category_id: str = "",
    category_name: str = "",
) -> dict[str, Any]:
    linked_demand = [str(demand.get("signalId"))] if demand and demand.get("signalId") else []
    linked_trend = [str(trend.get("signalId"))] if trend and trend.get("signalId") else []
    linked_visual = [str(visual.get("promiseId"))] if visual and visual.get("promiseId") else []
    linked_shelf = [str(shelf.get("signalId"))] if shelf and shelf.get("signalId") else []
    evidence_ids = evidence_refs(demand or {}) + evidence_refs(trend or {}) + evidence_refs(visual or {}) + evidence_refs(shelf or {})
    thread_identity = derive_thread_identity(
        demand=demand,
        visual=visual,
        shelf=shelf,
        category_id=category_id,
        category_name=category_name,
    )
    return {
        "threadId": thread_id,
        "headline": truncate_text(headline, 42),
        "businessMeaning": truncate_text(business_meaning, 180),
        "crossStagePattern": pattern,
        "threadIdentity": thread_identity,
        "linkedDemandSignalIds": linked_demand,
        "linkedTrendSignalIds": linked_trend,
        "linkedVisualPromiseIds": linked_visual,
        "linkedShelfSignalIds": linked_shelf,
        "supportingEvidenceIds": ordered_unique(evidence_ids),
        "confidence": confidence,
        "whatIsKnown": known,
        "whatIsHypothesis": hypothesis,
        "whatIsMissing": missing,
        "risksAndGuardrails": risks,
        "recommendedNextStep": next_step,
    }


def build_cross_insights(data: dict[str, dict[str, Any]], resolved: dict[str, Any] | None) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """Dispatch to legacy template or enumerate mode based on crossInsightDiscoveryPolicy."""
    resolved = resolved or {}
    policy = resolved.get("crossInsightDiscoveryPolicy") if isinstance(resolved.get("crossInsightDiscoveryPolicy"), dict) else {}
    mode = str(policy.get("mode") or "legacy_template")
    if mode == "enumerate":
        return build_cross_insights_enumerate(data, resolved)
    return build_cross_insights_legacy(data)


def _category_id_name(data: dict[str, dict[str, Any]]) -> tuple[str, str]:
    profile = data.get("evidence", {}).get("categoryProfile") if isinstance(data.get("evidence"), dict) else None
    if not isinstance(profile, dict):
        return "", ""
    return str(profile.get("categoryId") or ""), str(profile.get("categoryName") or "")


def build_cross_insights_enumerate(data: dict[str, dict[str, Any]], resolved: dict[str, Any]) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """Enumerate cross-stage pairings via cartesian product + intersect strength scoring."""
    policy = resolved.get("crossInsightDiscoveryPolicy") if isinstance(resolved.get("crossInsightDiscoveryPolicy"), dict) else {}
    enum_config = policy.get("enumerate") if isinstance(policy.get("enumerate"), dict) else {}
    category_id, category_name = _category_id_name(data)
    
    min_strength = float(enum_config.get("minIntersectStrength") or 0.2)
    term_weight = float(enum_config.get("termWeight") or 1)
    evidence_weight = float(enum_config.get("evidenceWeight") or 3)
    pattern_bonus_map = enum_config.get("patternBonus") if isinstance(enum_config.get("patternBonus"), dict) else {}
    merge_threshold = float(enum_config.get("mergeJaccardThreshold") or 0.65)
    max_threads = int(enum_config.get("maxThreads") or 24)
    min_threads = int(enum_config.get("minThreads") or 6)
    thread_prefix = str(enum_config.get("threadIdPrefix") or "enumerate")
    
    demands = as_list(data.get("demand", {}).get("demandSignals"))
    trends = as_list(data.get("trend", {}).get("trendSignals"))
    visuals = as_list(data.get("visual", {}).get("visualPromises"))
    shelves = as_list(data.get("shelf", {}).get("shelfFitSignals"))
    
    # Cartesian product with None placeholders
    combos: list[tuple[Any, Any, Any, Any]] = []
    for d in demands + [None]:
        for t in trends + [None]:
            for v in visuals + [None]:
                for s in shelves + [None]:
                    if all(x is None for x in (d, t, v, s)):
                        continue
                    combos.append((d, t, v, s))
    
    # Score each combo
    scored: list[tuple[float, str, Any, Any, Any, Any]] = []
    for d, t, v, s in combos:
        signals = [x for x in (d, t, v, s) if x is not None]
        if not signals:
            continue
        
        # Shared evidence count (≥2 signals share an evidenceId)
        all_evidence_ids: list[str] = []
        for sig in signals:
            all_evidence_ids.extend(evidence_refs(sig))
        from collections import Counter
        evidence_counts = Counter(all_evidence_ids)
        shared_evidence = sum(1 for count in evidence_counts.values() if count >= 2)
        
        # Shared terms count (≥2 signals share a term)
        all_terms: list[str] = []
        for sig in signals:
            all_terms.extend(list(terms(sig)))
        term_counts = Counter(all_terms)
        shared_terms = sum(1 for count in term_counts.values() if count >= 2)
        
        # Infer pattern
        dim_count = sum(1 for x in (d, t, v, s) if x is not None)
        if dim_count == 4:
            comp = s.get("competitiveDifferentiation") if isinstance(s.get("competitiveDifferentiation"), dict) else {}
            has_diff = bool(as_list(comp.get("differentiationAngles")))
            pattern = "full_chain_thread" if has_diff else "gap_or_contradiction"
        elif dim_count == 3:
            if d and t and s:
                pattern = "demand_shelf_fit"
            elif d and t and v:
                pattern = "demand_visual_alignment"
            elif t and v and s:
                pattern = "visual_shelf_consistency"
            elif d and v and s:
                pattern = "demand_visual_alignment"
            elif t and s:
                pattern = "trend_shelf_commercialization"
            else:
                pattern = "gap_or_contradiction"
        elif dim_count == 2:
            if d and t:
                pattern = "demand_trend_alignment"
            elif d and v:
                pattern = "demand_visual_alignment"
            elif d and s:
                pattern = "demand_shelf_fit"
            elif t and s:
                pattern = "trend_shelf_commercialization"
            elif v and s:
                pattern = "visual_shelf_consistency"
            else:
                pattern = "gap_or_contradiction"
        else:
            pattern = "gap_or_contradiction"
        
        bonus = float(pattern_bonus_map.get(pattern) or 0)
        strength = evidence_weight * shared_evidence + term_weight * shared_terms + bonus
        
        if strength >= min_strength:
            scored.append((strength, pattern, d, t, v, s))
    
    # Sort by strength descending
    scored.sort(key=lambda x: -x[0])
    
    # Generate threads via thread_from_candidate
    threads: list[dict[str, Any]] = []
    for idx, (strength, pattern, d, t, v, s) in enumerate(scored, start=1):
        thread_id = f"{thread_prefix}_{idx:03d}"
        
        # Build headline/business_meaning
        parts = []
        if d:
            parts.append(first_non_empty(d.get("painOrJob"), "需求"))
        if t:
            parts.append(first_non_empty(t.get("trendName"), "趋势"))
        if v:
            parts.append(first_non_empty(v.get("promise"), "视觉承诺"))
        if s:
            parts.append("货架承接")
        headline = " × ".join(parts) if parts else "候选洞察线程"
        
        business_meaning = first_non_empty(
            d.get("whyThisIsDemand") if d else "",
            t.get("businessMeaning") if t else "",
            v.get("businessMeaning") if v else "",
            s.get("businessMeaning") if s else "",
            "多阶段信号交叉验证",
        )
        
        known = []
        if d:
            known.append(first_non_empty(d.get("whyThisIsDemand"), d.get("painOrJob")))
        if t:
            known.append(first_non_empty(t.get("whyThisIsTrend"), t.get("businessMeaning")))
        if s:
            known.append(shelf_market_known_label(s))
        
        hypothesis = []
        if v and not d:
            hypothesis.append(first_non_empty(v.get("whyThisIsNotDemand"), "视觉承诺仍是假设"))
        
        missing = []
        for sig in (d, t, v, s):
            if sig:
                missing.extend(as_list(sig.get("missingEvidence")))
                if "proofGapIds" in sig:
                    missing.extend(as_list(sig.get("proofGapIds")))
        
        risks = []
        if v and not d:
            risks.append("视觉承诺不能替代需求证明")
        if s:
            risks.extend(shelf_market_risks(s))
        
        # next_step logic
        if pattern in {"full_chain_thread", "demand_trend_alignment", "demand_shelf_fit"} and d:
            next_step = "enter_opportunity_translation"
        else:
            next_step = "collect_more_evidence"
        
        confidence = "medium" if pattern in {"full_chain_thread", "demand_trend_alignment", "demand_shelf_fit"} else "low"
        
        thread = thread_from_candidate(
            thread_id,
            pattern,
            demand=d,
            trend=t,
            visual=v,
            shelf=s,
            headline=headline,
            business_meaning=business_meaning,
            known=known,
            hypothesis=hypothesis,
            missing=ordered_unique(missing)[:12],
            risks=ordered_unique(risks),
            next_step=next_step,
            confidence=confidence,
            category_id=category_id,
            category_name=category_name,
        )
        threads.append(thread)
    
    # Jaccard merge
    def thread_signature(thread: dict[str, Any]) -> set[str]:
        sig: set[str] = set()
        for key in ("linkedDemandSignalIds", "linkedTrendSignalIds", "linkedVisualPromiseIds", "linkedShelfSignalIds"):
            sig.update(str(x) for x in as_list(thread.get(key)) if str(x))
        sig.update(str(x) for x in as_list(thread.get("supportingEvidenceIds")) if str(x))
        return sig
    
    merged: list[dict[str, Any]] = []
    used: set[int] = set()
    for i, thread in enumerate(threads):
        if i in used:
            continue
        cluster = [thread]
        cluster_sig = thread_signature(thread)
        for j in range(i + 1, len(threads)):
            if j in used:
                continue
            sig_j = thread_signature(threads[j])
            if not cluster_sig or not sig_j:
                continue
            jaccard = len(cluster_sig & sig_j) / len(cluster_sig | sig_j)
            if jaccard >= merge_threshold:
                cluster.append(threads[j])
                used.add(j)
                # Update cluster signature to union
                cluster_sig = cluster_sig | sig_j
        
        if len(cluster) == 1:
            merged.append(thread)
        else:
            # Merge cluster: union linkedXSignalIds, keep first headline/pattern
            base = dict(cluster[0])
            for key in ("linkedDemandSignalIds", "linkedTrendSignalIds", "linkedVisualPromiseIds", "linkedShelfSignalIds", "supportingEvidenceIds"):
                union = []
                for t in cluster:
                    union.extend(as_list(t.get(key)))
                base[key] = ordered_unique(union)
            merged.append(base)
    
    # Cap maxThreads,保底 minThreads
    if len(merged) > max_threads:
        merged = merged[:max_threads]
    elif len(merged) < min_threads and threads:
        # 保底：从原始 threads 补齐到 minThreads
        additional_count = min_threads - len(merged)
        for t in threads:
            if t not in merged and additional_count > 0:
                merged.append(t)
                additional_count -= 1
    
    # Generate candidates (legacy compat)
    candidates: list[dict[str, Any]] = []
    for idx, thread in enumerate(merged, start=1):
        signal_refs = []
        signal_refs.extend(as_list(thread.get("linkedDemandSignalIds")))
        signal_refs.extend(as_list(thread.get("linkedTrendSignalIds")))
        signal_refs.extend(as_list(thread.get("linkedVisualPromiseIds")))
        signal_refs.extend(as_list(thread.get("linkedShelfSignalIds")))
        candidates.append(candidate(
            f"ci_enum_{idx:03d}",
            str(thread.get("crossStagePattern") or "gap_or_contradiction"),
            signal_refs,
            as_list(thread.get("supportingEvidenceIds")),
            str(thread.get("businessMeaning") or "枚举交叉洞察"),
        ))
    
    return candidates, merged


def build_cross_insights_legacy(data: dict[str, dict[str, Any]]) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    demands = as_list(data.get("demand", {}).get("demandSignals"))
    trends = as_list(data.get("trend", {}).get("trendSignals"))
    visuals = as_list(data.get("visual", {}).get("visualPromises"))
    shelves = as_list(data.get("shelf", {}).get("shelfFitSignals"))
    category_id, category_name = _category_id_name(data)
    candidates: list[dict[str, Any]] = []
    threads: list[dict[str, Any]] = []

    best_demand = demands[0] if demands else None
    best_trend = trends[0] if trends else None
    best_visual = visuals[0] if visuals else None
    best_shelf = shelves[0] if shelves else None

    if best_demand and best_trend and intersects(best_demand, best_trend):
        candidates.append(candidate("ci_001", "demand_trend_alignment", [best_demand.get("signalId", ""), best_trend.get("signalId", "")], evidence_refs(best_demand) + evidence_refs(best_trend), "需求信号与增长趋势共享核心方向"))
        threads.append(
            thread_from_candidate(
                "thread_001",
                "demand_trend_alignment",
                demand=best_demand,
                trend=best_trend,
                headline=f"{first_non_empty(best_demand.get('painOrJob'), '需求')} 与 {first_non_empty(best_trend.get('trendName'), '趋势')} 形成共振",
                business_meaning=first_non_empty(best_trend.get("businessMeaning"), best_demand.get("whyThisIsDemand")),
                known=[first_non_empty(best_demand.get("whyThisIsDemand"), best_demand.get("painOrJob")), first_non_empty(best_trend.get("whyThisIsTrend"), best_trend.get("businessMeaning"))],
                hypothesis=[first_non_empty(best_trend.get("whyThisIsNotDemand"), "趋势本身不是用户显式需求")],
                missing=as_list(best_demand.get("missingEvidence")) + as_list(best_trend.get("missingEvidence")),
                risks=["趋势信号不能替代真实需求证据"],
                next_step="enter_opportunity_translation",
            )
        )

    if best_demand and best_visual and intersects(best_demand, best_visual):
        candidates.append(candidate("ci_002", "demand_visual_alignment", [best_demand.get("signalId", ""), best_visual.get("promiseId", "")], evidence_refs(best_demand) + evidence_refs(best_visual), "视觉承诺与需求痛点共享表达"))
        threads.append(
            thread_from_candidate(
                "thread_002",
                "demand_visual_alignment",
                demand=best_demand,
                visual=best_visual,
                headline=f"视觉承诺可服务真实需求，但仍需需求证据闭环",
                business_meaning=first_non_empty(best_visual.get("businessMeaning"), best_demand.get("desiredOutcome")),
                known=[first_non_empty(best_demand.get("whyThisIsDemand"), best_demand.get("painOrJob"))],
                hypothesis=[first_non_empty(best_visual.get("whyThisIsNotDemand"), "视觉承诺仍是假设")],
                missing=as_list(best_visual.get("missingEvidence")) + as_list(best_visual.get("proofGapIds")),
                risks=["视觉内容不能升级为 verified demand"],
                next_step="collect_more_evidence" if not best_demand else "enter_opportunity_translation",
            )
        )

    if best_demand and best_shelf and intersects(best_demand, best_shelf):
        comp = best_shelf.get("competitiveDifferentiation") if isinstance(best_shelf.get("competitiveDifferentiation"), dict) else {}
        risks = ["企业承接仍为 unknown" if best_shelf.get("ownShelfFit") == "unknown" else "自有承接需复核"]
        risks.extend(shelf_market_risks(best_shelf))
        if comp.get("parityRisk") == "high":
            risks.append("竞品已覆盖且存在同质化风险")
        candidates.append(candidate("ci_003", "demand_shelf_fit", [best_demand.get("signalId", ""), best_shelf.get("signalId", "")], evidence_refs(best_demand) + evidence_refs(best_shelf), "需求方向与货架承接方向相互命中"))
        threads.append(
            thread_from_candidate(
                "thread_003",
                "demand_shelf_fit",
                demand=best_demand,
                shelf=best_shelf,
                headline="需求方向已有货架承接，但自有能力不能假设成立",
                business_meaning=first_non_empty(best_shelf.get("businessMeaning"), best_demand.get("painOrJob")),
                known=[shelf_market_known_label(best_shelf)],
                hypothesis=["自有货架承接需要企业 SKU、主图、评价证明"],
                missing=as_list(best_shelf.get("enterpriseGap")) + as_list(best_shelf.get("shelfGaps")),
                risks=risks,
                next_step="collect_more_evidence",
            )
        )

    if best_trend and best_shelf and intersects(best_trend, best_shelf):
        candidates.append(candidate("ci_004", "trend_shelf_commercialization", [best_trend.get("signalId", ""), best_shelf.get("signalId", "")], evidence_refs(best_trend) + evidence_refs(best_shelf), "趋势方向已经出现商品化承接"))
        threads.append(
            thread_from_candidate(
                "thread_004",
                "trend_shelf_commercialization",
                trend=best_trend,
                shelf=best_shelf,
                headline="增长方向已经出现货架商品化承接",
                business_meaning=first_non_empty(best_shelf.get("businessMeaning"), best_trend.get("businessMeaning")),
                known=[first_non_empty(best_trend.get("whyThisIsTrend"), best_trend.get("businessMeaning")), shelf_market_known_label(best_shelf)],
                hypothesis=["商品化存在不等于自有可直接进入"],
                missing=as_list(best_shelf.get("enterpriseGap")) + as_list(best_trend.get("missingEvidence")),
                risks=["需要差异化，否则进入同质化竞争"] + shelf_market_risks(best_shelf),
                next_step="collect_more_evidence",
            )
        )

    if best_visual and best_shelf and intersects(best_visual, best_shelf):
        candidates.append(candidate("ci_005", "visual_shelf_consistency", [best_visual.get("promiseId", ""), best_shelf.get("signalId", "")], evidence_refs(best_visual) + evidence_refs(best_shelf), "视觉承诺与货架证明方向一致"))
        threads.append(
            thread_from_candidate(
                "thread_005",
                "visual_shelf_consistency",
                visual=best_visual,
                shelf=best_shelf,
                headline="视觉承诺与货架表达可相互校验",
                business_meaning=first_non_empty(best_visual.get("businessMeaning"), best_shelf.get("businessMeaning")),
                known=[first_non_empty(best_visual.get("whyThisIsVisualPromise"), best_visual.get("promise"))],
                hypothesis=["视觉证明不是需求证明"],
                missing=as_list(best_visual.get("missingEvidence")) + as_list(best_shelf.get("shelfGaps")),
                risks=["主图承诺需要评价和真实佩戴证明支撑"],
                next_step="collect_more_evidence",
            )
        )

    if best_demand and best_trend and best_visual and best_shelf:
        comp = best_shelf.get("competitiveDifferentiation") if isinstance(best_shelf.get("competitiveDifferentiation"), dict) else {}
        has_diff = bool(as_list(comp.get("differentiationAngles")))
        risks = ["视觉承诺不能替代需求证明", "企业承接仍需自有货架数据"] + shelf_market_risks(best_shelf)
        if not has_diff:
            risks.append("竞品已覆盖但差异化不足，同质化风险高")
        pattern = "full_chain_thread" if has_diff else "gap_or_contradiction"
        candidates.append(candidate("ci_006", pattern, [best_demand.get("signalId", ""), best_trend.get("signalId", ""), best_visual.get("promiseId", ""), best_shelf.get("signalId", "")], evidence_refs(best_demand) + evidence_refs(best_trend) + evidence_refs(best_visual) + evidence_refs(best_shelf), "需求、趋势、视觉、货架形成完整链路" if has_diff else "完整链路存在但差异化不足"))
        threads.append(
            thread_from_candidate(
                "thread_006",
                pattern,
                demand=best_demand,
                trend=best_trend,
                visual=best_visual,
                shelf=best_shelf,
                headline="目标方向具备跨阶段共振" if has_diff else "竞品已覆盖但差异化不足，需要先补货架能力",
                business_meaning="需求、趋势、视觉承诺和货架承接指向同一方向，但进入机会转译前仍要保留企业承接和差异化边界。",
                known=[first_non_empty(best_demand.get("whyThisIsDemand"), "存在需求证据"), first_non_empty(best_trend.get("whyThisIsTrend"), "存在趋势证据"), shelf_market_known_label(best_shelf)],
                hypothesis=[first_non_empty(best_visual.get("whyThisIsNotDemand"), "视觉仍是假设")],
                missing=as_list(best_shelf.get("enterpriseGap")) + as_list(best_demand.get("missingEvidence")) + as_list(best_visual.get("missingEvidence")),
                risks=risks,
                next_step="enter_opportunity_translation" if has_diff else "collect_more_evidence",
                confidence="medium" if has_diff else "low",
            )
        )

    if not demands and best_visual:
        candidates.append(candidate("ci_007", "gap_or_contradiction", [best_visual.get("promiseId", "")], evidence_refs(best_visual), "只有视觉承诺，缺少真实需求证据"))
        threads.append(
            thread_from_candidate(
                "thread_007",
                "gap_or_contradiction",
                visual=best_visual,
                headline="只有视觉承诺，真实需求证据仍不足",
                business_meaning="当前只能说明内容画面在表达某种效果，不能证明用户愿意购买或持续复购。",
                known=[first_non_empty(best_visual.get("whyThisIsVisualPromise"), best_visual.get("promise"))],
                hypothesis=["用户可能被该效果吸引"],
                missing=["缺少真实需求证据：评论购买意图、评价痛点、问答、复购或客服证据"],
                risks=["visualOnlyClaim"],
                next_step="collect_more_evidence",
                confidence="low",
            )
        )

    return candidates, threads


def _backfill_thread_identity(threads: list[dict[str, Any]], data: dict[str, dict[str, Any]]) -> None:
    """For threads built without category context (legacy/external), attach threadIdentity."""
    category_id, category_name = _category_id_name(data)
    demand_index = {
        str(s.get("signalId")): s
        for s in as_list(data.get("demand", {}).get("demandSignals"))
        if isinstance(s, dict) and s.get("signalId")
    }
    visual_index = {
        str(p.get("promiseId")): p
        for p in as_list(data.get("visual", {}).get("visualPromises"))
        if isinstance(p, dict) and p.get("promiseId")
    }
    shelf_index = {
        str(s.get("signalId")): s
        for s in as_list(data.get("shelf", {}).get("shelfFitSignals"))
        if isinstance(s, dict) and s.get("signalId")
    }
    for thread in threads:
        if not isinstance(thread, dict):
            continue
        ident = thread.get("threadIdentity")
        has_real_category = (
            isinstance(ident, dict)
            and ident.get("fingerprint")
            and str(ident.get("category") or "_unknown") != "_unknown"
        )
        if has_real_category:
            continue
        d_ids = as_list(thread.get("linkedDemandSignalIds"))
        v_ids = as_list(thread.get("linkedVisualPromiseIds"))
        s_ids = as_list(thread.get("linkedShelfSignalIds"))
        demand = demand_index.get(str(d_ids[0])) if d_ids else None
        visual = visual_index.get(str(v_ids[0])) if v_ids else None
        shelf = shelf_index.get(str(s_ids[0])) if s_ids else None
        thread["threadIdentity"] = derive_thread_identity(
            demand=demand,
            visual=visual,
            shelf=shelf,
            category_id=category_id,
            category_name=category_name,
        )


def source_quality(data: dict[str, dict[str, Any]]) -> dict[str, bool]:
    return {stage: quality_ok(data.get(stage, {})) for stage in ("demand", "trend", "visual", "shelf")}


def evidence_coverage(data: dict[str, dict[str, Any]]) -> dict[str, int]:
    blocks = as_list(data.get("evidence", {}).get("evidenceBlocks"))
    return {
        "evidenceBlockCount": len(blocks),
        "demandSignalCount": len(as_list(data.get("demand", {}).get("demandSignals"))),
        "trendSignalCount": len(as_list(data.get("trend", {}).get("trendSignals"))),
        "visualPromiseCount": len(as_list(data.get("visual", {}).get("visualPromises"))),
        "shelfSignalCount": len(as_list(data.get("shelf", {}).get("shelfFitSignals"))),
    }


def build_metric_summary(matrix: dict[str, Any] | None) -> dict[str, Any]:
    if not matrix:
        return {
            "status": "missing",
            "contentEngagement": {},
            "marketCompetition": {},
            "ownProductPerformance": {},
            "dataQualityWarnings": ["指标矩阵缺失，关键指标卡只能显示缺口。"],
        }
    content_summary = matrix.get("contentEngagement", {}).get("summary", {})
    market = matrix.get("marketCompetition", {})
    competitors = market.get("trueCompetitors", {})
    own_market = market.get("ownMarketPerformance", {})
    own_product = matrix.get("ownProductPerformance", {}).get("summary", {})
    resolution = market.get("ownershipResolution", {})
    return {
        "status": "available",
        "metricMatrixRef": METRIC_MATRIX_REL,
        "contentEngagement": {
            "contentCount": content_summary.get("contentCount", 0),
            "likedCount": content_summary.get("likedCount", 0),
            "collectedCount": content_summary.get("collectedCount", 0),
            "commentCount": content_summary.get("commentCount", 0),
            "shareCount": content_summary.get("shareCount", 0),
            "interactionCount": content_summary.get("interactionCount", 0),
            "topContentCount": len(as_list(matrix.get("contentEngagement", {}).get("topContent"))),
        },
        "marketCompetition": {
            "ownMarketGoodsCount": len(as_list(own_market.get("topRevenueGoods"))),
            "trueCompetitorCount": len(as_list(competitors.get("topRevenueGoods"))),
            "ownershipConflictCount": len(as_list(resolution.get("ownershipConflicts"))),
            "qualityStatus": competitors.get("qualityStatus", "needs_review"),
        },
        "ownProductPerformance": {
            "ownGoodsCount": own_product.get("ownGoodsCount", 0),
            "observationWindow": own_product.get("observationWindow", ""),
            "visitors": own_product.get("visitors", 0),
            "realAmount": own_product.get("realAmount", 0),
            "realBuyers": own_product.get("realBuyers", 0),
            "conversionRate": own_product.get("conversionRate", 0),
            "uvValue": own_product.get("uvValue", 0),
            "dailyTrend": matrix.get("ownProductPerformance", {}).get("dailyTrend", {}),
        },
        "dataQualityWarnings": as_list(matrix.get("dataQuality", {}).get("warnings")),
        "qualityEval": matrix.get("qualityEval", {}),
    }


def first_dict(items: list[Any]) -> dict[str, Any]:
    for item in items:
        if isinstance(item, dict):
            return item
    return {}


def detail(label_text: str, value: Any) -> dict[str, str]:
    return {"label": label_text, "value": str(value or "").strip()}


def evidence_detail(refs: list[str]) -> dict[str, str]:
    return detail("证据", "、".join(refs) or "待补")


def signal_detail(label_text: str, refs: list[str]) -> dict[str, str]:
    return detail(label_text, "、".join(refs) or "待补")


def signal_hint_for_stage(stage: str, fact: dict[str, Any]) -> str:
    if stage == "demand":
        return "显式购买意愿"
    if stage == "trend":
        return "月环比增长"
    if stage == "visual":
        return "自然无感视觉承诺"
    if stage == "shelf":
        return "真实竞品差异化缺口"
    return str(fact.get("title") or "关键信号")


def source_fact_for_stage(stage: str, data: dict[str, dict[str, Any]], threads: list[dict[str, Any]]) -> dict[str, Any]:
    if stage == "demand":
        all_signals = [s for s in as_list(data.get("demand", {}).get("demandSignals")) if isinstance(s, dict)]
        signal = first_dict(all_signals)
        signal_ids = [str(signal.get("signalId"))] if signal.get("signalId") else []
        refs = evidence_refs(signal)
        counter_refs = counter_evidence_refs(signal)
        primary_id = str(signal.get("signalId") or "")
        alt_strong: list[str] = []
        alt_medium: list[str] = []
        for s in all_signals:
            sid = str(s.get("signalId") or "").strip()
            if not sid or sid == primary_id:
                continue
            strength = str(s.get("strength") or "").lower()
            if strength == "strong":
                alt_strong.append(sid)
            elif strength == "medium":
                alt_medium.append(sid)
        alternative_ids = ordered_unique(alt_strong + alt_medium)
        coverage_note = ""
        if alternative_ids:
            parts = []
            if alt_strong:
                parts.append(f"strong: {'、'.join(alt_strong)}")
            if alt_medium:
                parts.append(f"medium: {'、'.join(alt_medium)}")
            coverage_note = (
                f"本卡仅代表 {primary_id or '主信号'}; 另有 {len(alternative_ids)} 个未代表的需求信号("
                + "; ".join(parts)
                + "), 多卡拆分待 P2 处理"
            )
        details = [
            detail("用户人群", first_non_empty(signal.get("customer"), "待补")),
            detail("典型场景", first_non_empty(signal.get("scenario"), "待补")),
            detail("痛点/任务", first_non_empty(signal.get("painOrJob"), "待补")),
            detail("期待结果", first_non_empty(signal.get("desiredOutcome"), "待补")),
            detail("需求判断", first_non_empty(signal.get("whyThisIsDemand"), "待补")),
            signal_detail("信号", signal_ids),
            evidence_detail(refs),
        ]
        if counter_refs:
            details.append(detail("反证据", "、".join(counter_refs)))
        if alternative_ids:
            details.append(detail("未代表信号", coverage_note))
        return {
            "stage": "demand",
            "title": "需求事实",
            "summary": first_non_empty(signal.get("whyThisIsDemand"), signal.get("painOrJob"), "缺少需求事实"),
            "keyFacts": [
                first_non_empty(signal.get("customer"), "用户人群待补"),
                first_non_empty(signal.get("scenario"), "使用场景待补"),
                first_non_empty(signal.get("painOrJob"), "痛点/任务待补"),
                first_non_empty(signal.get("desiredOutcome"), "期待结果待补"),
            ],
            "detailFacts": details,
            "signalIds": signal_ids,
            "evidenceIds": refs,
            "counterEvidenceIds": counter_refs,
            "alternativeSignalIds": alternative_ids,
            "coverageNote": coverage_note,
            "status": "available" if signal else "missing",
        }
    if stage == "trend":
        signal = first_dict(as_list(data.get("trend", {}).get("trendSignals")))
        signal_ids = [str(signal.get("signalId"))] if signal.get("signalId") else []
        refs = evidence_refs(signal)
        counter_refs = counter_evidence_refs(signal)
        details = [
            detail("趋势名称", first_non_empty(signal.get("trendName"), "待补")),
            detail("变化方向", first_non_empty(signal.get("trendDirection"), "待补")),
            detail("生命周期", first_non_empty(signal.get("lifecycle"), "待补")),
            detail("扩散依据", first_non_empty(signal.get("whyThisIsTrend"), "待补")),
            detail("边界", first_non_empty(signal.get("whyThisIsNotDemand"), "待补")),
            signal_detail("信号", signal_ids),
            evidence_detail(refs),
        ]
        if counter_refs:
            details.append(detail("反证据", "、".join(counter_refs)))
        return {
            "stage": "trend",
            "title": "趋势事实",
            "summary": first_non_empty(signal.get("whyThisIsTrend"), signal.get("businessMeaning"), "缺少趋势事实"),
            "keyFacts": [
                first_non_empty(signal.get("trendName"), "趋势名称待补"),
                first_non_empty(signal.get("trendDirection"), "变化方向待补"),
                first_non_empty(signal.get("lifecycle"), "生命周期待补"),
                first_non_empty(signal.get("whyThisIsNotDemand"), "趋势与需求边界待补"),
            ],
            "detailFacts": details,
            "signalIds": signal_ids,
            "evidenceIds": refs,
            "counterEvidenceIds": counter_refs,
            "status": "available" if signal else "missing",
        }
    if stage == "visual":
        signal = first_dict(as_list(data.get("visual", {}).get("visualPromises")))
        signal_ids = [str(signal.get("promiseId"))] if signal.get("promiseId") else []
        refs = evidence_refs(signal)
        counter_refs = counter_evidence_refs(signal)
        visual_elements = "、".join(str(item) for item in as_list(signal.get("visualElements"))) or "待补"
        details = [
            detail("视觉承诺", first_non_empty(signal.get("promise"), "待补")),
            detail("证明方式", first_non_empty(signal.get("proofPattern"), "待补")),
            detail("可见元素", visual_elements),
            detail("视觉判断", first_non_empty(signal.get("whyThisIsVisualPromise"), "待补")),
            detail("需求边界", first_non_empty(signal.get("whyThisIsNotDemand"), "视觉承诺不是需求证明")),
            signal_detail("信号", signal_ids),
            evidence_detail(refs),
        ]
        if counter_refs:
            details.append(detail("反证据", "、".join(counter_refs)))
        return {
            "stage": "visual",
            "title": "视觉事实",
            "summary": first_non_empty(signal.get("whyThisIsVisualPromise"), signal.get("promise"), "缺少视觉事实"),
            "keyFacts": [
                first_non_empty(signal.get("promise"), "视觉承诺待补"),
                first_non_empty(signal.get("proofPattern"), "证明方式待补"),
                visual_elements if visual_elements != "待补" else "可见元素待补",
                first_non_empty(signal.get("whyThisIsNotDemand"), "视觉承诺不是需求证明"),
            ],
            "detailFacts": details,
            "signalIds": signal_ids,
            "evidenceIds": refs,
            "counterEvidenceIds": counter_refs,
            "status": "available" if signal else "missing",
        }
    signal = first_dict(as_list(data.get("shelf", {}).get("shelfFitSignals")))
    comp = signal.get("competitiveDifferentiation") if isinstance(signal.get("competitiveDifferentiation"), dict) else {}
    comparison = shelf_competitor_comparison(signal)
    own_market = shelf_own_market_performance(signal)
    signal_ids = [str(signal.get("signalId"))] if signal.get("signalId") else []
    refs = evidence_refs(signal)
    counter_refs = counter_evidence_refs(signal)
    competitor_brands = "、".join(str(item) for item in as_list(comparison.get("competitorBrands"))) or "待补"
    differentiation = "、".join(str(item) for item in as_list(comp.get("differentiationAngles"))) or "待补"
    details = [
        detail("承接方向", first_non_empty(signal.get("opportunityDirectionRef"), "待补")),
        detail("自有市场表现", first_non_empty(own_market.get("businessMeaning"), shelf_market_known_label(signal) if signal else "待补")),
        detail("真实竞品", competitor_brands),
        detail("差异化", differentiation),
        detail("同质化风险", first_non_empty(comp.get("parityRisk"), "待补")),
        detail("企业缺口", "、".join(str(item) for item in as_list(signal.get("enterpriseGap"))) or "待补"),
        detail("货架缺口", "、".join(str(item) for item in as_list(signal.get("shelfGaps"))) or "待补"),
        signal_detail("信号", signal_ids),
        evidence_detail(refs),
    ]
    if counter_refs:
        details.append(detail("反证据", "、".join(counter_refs)))
    return {
        "stage": "shelf",
        "title": "货架事实",
        "summary": first_non_empty(signal.get("businessMeaning"), shelf_market_known_label(signal), "缺少货架事实"),
        "keyFacts": [
            first_non_empty(signal.get("opportunityDirectionRef"), "承接方向待补"),
            shelf_market_known_label(signal) if signal else "市场承接待补",
            f"真实竞品：{competitor_brands}",
            f"差异化：{differentiation}",
            first_non_empty(own_market.get("businessMeaning"), ""),
        ],
        "detailFacts": details,
        "signalIds": signal_ids,
        "evidenceIds": refs,
        "counterEvidenceIds": counter_refs,
        "status": "available" if signal else "missing",
    }


def build_core_synthesis(report: dict[str, Any], data: dict[str, dict[str, Any]]) -> dict[str, Any]:
    threads = [thread for thread in as_list(report.get("insightThreads")) if isinstance(thread, dict)]
    full_chain = [thread for thread in threads if thread.get("crossStagePattern") == "full_chain_thread"]
    eligible = full_chain or [thread for thread in threads if thread.get("crossStagePattern") != "gap_or_contradiction"]
    primary = eligible[0] if eligible else (threads[0] if threads else {})
    evidence_strength = "validated" if primary.get("crossStagePattern") == "full_chain_thread" and primary.get("confidence") in {"medium", "high"} else "hypothesis"
    one_line = first_non_empty(primary.get("headline"), report.get("executiveSummary", {}).get("oneLineJudgement"), "当前证据不足以形成综合洞察")
    if evidence_strength != "validated" and "待验证" not in one_line:
        one_line = f"待验证：{one_line}"

    viewpoints: list[dict[str, Any]] = []
    for index, thread in enumerate(eligible[:3] or threads[:3], start=1):
        if not isinstance(thread, dict):
            continue
        viewpoints.append(
            {
                "viewpointId": f"viewpoint_{index:03d}",
                "headline": first_non_empty(thread.get("headline"), "核心观点待补"),
                "whyItMatters": first_non_empty(thread.get("businessMeaning"), "该观点连接了多组分析来源。"),
                "whatSupportsIt": as_list(thread.get("whatIsKnown")),
                "whatRemainsHypothesis": as_list(thread.get("whatIsHypothesis")),
                "sourceThreadIds": [str(thread.get("threadId"))] if thread.get("threadId") else [],
                "supportingEvidenceIds": as_list(thread.get("supportingEvidenceIds")),
                "confidence": str(thread.get("confidence") or "low"),
            }
        )

    source_facts = {stage: source_fact_for_stage(stage, data, threads) for stage in ("demand", "trend", "visual", "shelf")}
    source_coverage = [stage for stage, fact in source_facts.items() if fact.get("status") == "available"]
    cross_methods = ordered_unique(
        [str(thread.get("crossStagePattern")) for thread in threads if thread.get("crossStagePattern")]
    )
    reasoning_steps = [
        "先确认真实需求证据，避免把趋势、视觉或货架热度升级成需求。",
        "再检查趋势增长与需求表达是否指向同一场景或任务。",
        "用视觉承诺验证前台表达是否能承载该需求，但仍保留视觉假设边界。",
        "最后用货架与竞品/自有市场证据检查商业化承接和差异化缺口。",
    ]
    key_evidence = ordered_unique([evidence_id for thread in threads for evidence_id in as_list(thread.get("supportingEvidenceIds"))])
    reference_groups = build_reference_facts_by_stage_top5(data, source_facts, key_evidence)
    visual_assets = collect_visual_assets(data)
    gaps = as_list(report.get("evidenceGaps"))
    if len(source_coverage) < 3:
        gaps = ordered_unique(gaps + ["四源事实链覆盖不足，至少需要三组来源才能形成核心摘要"])
    if not visual_assets:
        gaps = ordered_unique(gaps + ["缺少可展示图片证据"])

    return {
        "coreSummary": {
            "oneLineInsight": truncate_text(one_line, 72),
            "businessMeaning": first_non_empty(primary.get("businessMeaning"), "当前洞察仍需进一步补证。"),
            "evidenceStrength": evidence_strength,
            "recommendedNextStep": report.get("executiveSummary", {}).get("recommendedPath", "collect_more_evidence"),
            "sourceThreadIds": [str(primary.get("threadId"))] if primary.get("threadId") else [],
            "supportingEvidenceIds": as_list(primary.get("supportingEvidenceIds")),
        },
        "coreViewpoints": viewpoints,
        "supportingLogic": {
            "sourceFacts": source_facts,
            "sourceCoverage": source_coverage,
            "crossValidationMethods": cross_methods,
            "reasoningSteps": reasoning_steps,
            "keyEvidenceIds": key_evidence,
        },
        "visualEvidenceAssets": visual_assets,
        "referenceFactsByStageTop5": reference_groups,
        "riskAndGapSummary": {
            "risks": as_list(report.get("risksAndGuardrails")),
            "gaps": gaps,
            "nonUpgradeableClaims": [
                "视觉承诺不能升级为真实需求",
                "趋势增长不能替代购买意图",
                "自有市场表现不能替代真实竞品差异化判断",
            ],
        },
    }


def evaluate_report(report: dict[str, Any]) -> dict[str, Any]:
    threads = as_list(report.get("insightThreads"))
    keys = collect_keys(report)
    forbidden = sorted(keys & FORBIDDEN_SCORE_KEYS)
    source = report.get("sourceQuality") if isinstance(report.get("sourceQuality"), dict) else {}
    synthesis = report.get("coreSynthesis") if isinstance(report.get("coreSynthesis"), dict) else {}
    logic = synthesis.get("supportingLogic") if isinstance(synthesis.get("supportingLogic"), dict) else {}
    viewpoints = as_list(synthesis.get("coreViewpoints"))
    checks = {
        "sourceQualityPass": all(source.get(stage) is True for stage in ("demand", "trend", "visual", "shelf")),
        "threadCountPass": len(threads) >= 3,
        "threadRefsPass": all(
            as_list(thread.get("linkedDemandSignalIds"))
            or as_list(thread.get("linkedTrendSignalIds"))
            or as_list(thread.get("linkedVisualPromiseIds"))
            or as_list(thread.get("linkedShelfSignalIds"))
            for thread in threads
            if isinstance(thread, dict)
        ),
        "evidenceRefsPass": all(as_list(thread.get("supportingEvidenceIds")) for thread in threads if isinstance(thread, dict) and thread.get("crossStagePattern") != "gap_or_contradiction"),
        "nextStepsValid": all(str(thread.get("recommendedNextStep")) in NEXT_STEPS for thread in threads if isinstance(thread, dict)),
        "coreSynthesisPass": bool(synthesis.get("coreSummary")) and bool(viewpoints),
        "sourceFactsPass": len(as_list(logic.get("sourceCoverage"))) >= 3 or bool(synthesis.get("riskAndGapSummary", {}).get("gaps")),
        "coreViewpointRefsPass": all(
            isinstance(viewpoint, dict) and as_list(viewpoint.get("sourceThreadIds")) and as_list(viewpoint.get("supportingEvidenceIds"))
            for viewpoint in viewpoints
        ),
        "noOpportunityScore": not forbidden,
    }
    issues = [key for key, ok in checks.items() if not ok]
    if forbidden:
        issues.append(f"forbidden scoring keys present: {forbidden}")
    score = sum(weight for key, weight in {
        "sourceQualityPass": 15,
        "threadCountPass": 10,
        "threadRefsPass": 15,
        "evidenceRefsPass": 15,
        "nextStepsValid": 10,
        "coreSynthesisPass": 10,
        "sourceFactsPass": 5,
        "coreViewpointRefsPass": 5,
        "noOpportunityScore": 15,
    }.items() if checks[key])
    return {"overallPass": not issues, "score": score, "checks": checks, "issues": issues}


def build_deck_cards(report: dict[str, Any], labels: dict[str, str]) -> dict[str, Any]:
    threads = [thread for thread in as_list(report.get("insightThreads")) if isinstance(thread, dict)]
    cards: list[dict[str, Any]] = []
    sections = [
        {"sectionId": "key_insight_viewpoint", "title": label(labels, "keyInsightAndViewpoint", "关键洞察和核心观点"), "cardIds": []},
        {"sectionId": "metric_overview", "title": label(labels, "metricOverview", "关键指标概览"), "cardIds": []},
        {"sectionId": "evidence_support", "title": label(labels, "evidenceSupport", "四类证据支持"), "cardIds": []},
        {"sectionId": "key_fact_references", "title": label(labels, "keyFactReferences", "关键事实引用"), "cardIds": []},
        {"sectionId": "risk_gap", "title": label(labels, "riskAndGaps", "风险与缺口"), "cardIds": []},
    ]

    summary = report.get("executiveSummary") if isinstance(report.get("executiveSummary"), dict) else {}
    synthesis = report.get("coreSynthesis") if isinstance(report.get("coreSynthesis"), dict) else {}
    core_summary = synthesis.get("coreSummary") if isinstance(synthesis.get("coreSummary"), dict) else {}
    viewpoints = [item for item in as_list(synthesis.get("coreViewpoints")) if isinstance(item, dict)]
    logic = synthesis.get("supportingLogic") if isinstance(synthesis.get("supportingLogic"), dict) else {}
    risks = synthesis.get("riskAndGapSummary") if isinstance(synthesis.get("riskAndGapSummary"), dict) else {}
    visual_assets = as_list(synthesis.get("visualEvidenceAssets"))
    reference_groups = as_list(synthesis.get("referenceFactsByStageTop5"))
    source_facts = logic.get("sourceFacts") if isinstance(logic.get("sourceFacts"), dict) else {}
    signal_hints = {stage: signal_hint_for_stage(stage, fact if isinstance(fact, dict) else {}) for stage, fact in source_facts.items()}
    primary_viewpoint = viewpoints[0] if viewpoints else {}
    metric_matrix = report.get("_metricMatrix") if isinstance(report.get("_metricMatrix"), dict) else {}
    metric_summary = report.get("metricSummary") if isinstance(report.get("metricSummary"), dict) else {}

    cards.append(
        {
            "cardId": "card_key_insight_viewpoint",
            "cardType": "key_insight_viewpoint",
            "headline": label(labels, "keyInsightAndViewpoint", "关键洞察和核心观点"),
            "subheadline": core_summary.get("businessMeaning") or summary.get("evidenceState") or "",
            "displayCopy": {
                "businessMeaning": core_summary.get("businessMeaning") or summary.get("oneLineJudgement") or "",
                "known": ordered_unique(
                    [
                        core_summary.get("oneLineInsight") or summary.get("oneLineJudgement") or "",
                        primary_viewpoint.get("headline") or "",
                    ]
                ),
                "hypothesis": [],
                "missing": [],
                "risk": [],
            },
            "viewpoints": viewpoints[:3],
            "mediaAssets": visual_assets[:3],
            "layoutRole": "wide",
            "sourceThreadIds": as_list(core_summary.get("sourceThreadIds")),
            "qualityStatus": "verified" if report.get("qualityEval", {}).get("overallPass") else "needs_review",
            "traceRefs": {"demandSignalIds": [], "trendSignalIds": [], "visualPromiseIds": [], "shelfSignalIds": [], "evidenceIds": as_list(core_summary.get("supportingEvidenceIds"))},
        }
    )
    sections[0]["cardIds"].append("card_key_insight_viewpoint")

    cards.append(
        {
            "cardId": "card_metric_overview",
            "cardType": "metric_overview",
            "headline": label(labels, "metricOverview", "关键指标概览"),
            "subheadline": "用内容互动、真实竞品和自有商品经营指标校准当前洞察。",
            "displayCopy": {
                "businessMeaning": "指标只作为观测事实，不替代需求判断、机会评分或最终决策。",
                "known": [],
                "hypothesis": [],
                "missing": [],
                "risk": [],
            },
            "metricGroups": {
                "contentEngagement": metric_matrix.get("contentEngagement", {}),
                "marketCompetition": metric_matrix.get("marketCompetition", {}),
                "ownProductPerformance": metric_matrix.get("ownProductPerformance", {}),
                "metricSummary": metric_summary,
            },
            "mediaAssets": [],
            "layoutRole": "wide",
            "sourceThreadIds": [],
            "qualityStatus": "verified" if metric_summary.get("status") == "available" and metric_summary.get("qualityEval", {}).get("overallPass", True) else "needs_review",
            "traceRefs": {"demandSignalIds": [], "trendSignalIds": [], "visualPromiseIds": [], "shelfSignalIds": [], "evidenceIds": []},
        }
    )
    sections[1]["cardIds"].append("card_metric_overview")

    cards.append(
        {
            "cardId": "card_evidence_support",
            "cardType": "evidence_support",
            "headline": label(labels, "evidenceSupport", "四类证据支持"),
            "subheadline": "需求、趋势、视觉和货架共同构成事实链，交叉验证后形成当前洞察。",
            "displayCopy": {
                "businessMeaning": label(labels, "fourSourceFactChain", "四源事实链"),
                "known": as_list(logic.get("reasoningSteps")),
                "hypothesis": [],
                "missing": [],
                "risk": [],
            },
            "sourceFacts": source_facts,
            "signalHints": signal_hints,
            "crossValidationMethods": as_list(logic.get("crossValidationMethods")),
            "mediaAssets": visual_assets[:3],
            "layoutRole": "wide",
            "sourceThreadIds": [thread.get("threadId") for thread in threads[:4] if thread.get("threadId")],
            "qualityStatus": "verified" if len(as_list(logic.get("sourceCoverage"))) >= 3 else "needs_review",
            "traceRefs": {"demandSignalIds": [], "trendSignalIds": [], "visualPromiseIds": [], "shelfSignalIds": [], "evidenceIds": as_list(logic.get("keyEvidenceIds"))},
        }
    )
    sections[2]["cardIds"].append("card_evidence_support")

    cards.append(
        {
            "cardId": "card_key_fact_references",
            "cardType": "key_fact_references",
            "headline": label(labels, "keyFactReferences", "关键事实引用"),
            "subheadline": "从需求、趋势、视觉、货架四类来源中各挑选最多 5 条关键事实。",
            "displayCopy": {
                "businessMeaning": "这些事实片段来自 EvidencePack 原始内容或结构化事实。",
                "known": [],
                "hypothesis": [],
                "missing": [],
                "risk": [],
            },
            "referenceFactGroups": reference_groups,
            "mediaAssets": [],
            "layoutRole": "wide",
            "sourceThreadIds": [],
            "qualityStatus": "verified" if any(as_list(group.get("facts")) for group in reference_groups if isinstance(group, dict)) else "needs_review",
            "traceRefs": {
                "demandSignalIds": [],
                "trendSignalIds": [],
                "visualPromiseIds": [],
                "shelfSignalIds": [],
                "evidenceIds": [
                    str(ref.get("traceEvidenceId"))
                    for group in reference_groups
                    if isinstance(group, dict)
                    for ref in as_list(group.get("facts"))
                    if isinstance(ref, dict) and ref.get("traceEvidenceId")
                ],
            },
        }
    )
    sections[3]["cardIds"].append("card_key_fact_references")

    cards.append(
        {
            "cardId": "card_core_risk_gap",
            "cardType": "risk_gap",
            "headline": "风险与缺口",
            "subheadline": "进入机会转译前需要保留的边界",
            "displayCopy": {
                "businessMeaning": "这些风险不会阻断普通分析，但会影响进入机会转译和后续评分。",
                "known": [],
                "hypothesis": as_list(risks.get("nonUpgradeableClaims")),
                "missing": as_list(risks.get("gaps"))[:8],
                "risk": as_list(risks.get("risks"))[:12],
            },
            "mediaAssets": [],
            "layoutRole": "wide",
            "sourceThreadIds": [thread.get("threadId") for thread in threads if thread.get("crossStagePattern") == "gap_or_contradiction"],
            "qualityStatus": "needs_review",
            "traceRefs": {"demandSignalIds": [], "trendSignalIds": [], "visualPromiseIds": [], "shelfSignalIds": [], "evidenceIds": []},
        }
    )
    sections[4]["cardIds"].append("card_core_risk_gap")

    return {
        "taskId": report.get("taskId"),
        "skillName": "insight-report",
        "createdAt": now_iso(),
        "inputRefs": {
            "artifactRoot": report.get("inputRefs", {}).get("artifactRoot", ""),
            "insightReportRef": "insight/insight_report.json",
            "evidencePackRef": "evidence/evidence_pack.json",
        },
        "preflight": report.get("preflight"),
        "deckSections": sections,
        "cards": cards,
        "qualityEval": report.get("qualityEval"),
    }


def render_list(items: list[Any], empty: str = "暂无") -> str:
    clean = [str(item) for item in items if str(item).strip()]
    if not clean:
        return f'<div class="empty">{escape(empty)}</div>'
    return "<ul>" + "".join(f"<li>{escape(item)}</li>" for item in clean) + "</ul>"


def render_localized_list(items: list[Any], labels: dict[str, str], empty: str = "暂无") -> str:
    clean = [localized_value(str(item), labels) for item in items if str(item).strip()]
    if not clean:
        return f'<div class="empty">{escape(empty)}</div>'
    return "<ul>" + "".join(f"<li>{escape(item)}</li>" for item in clean) + "</ul>"


def render_media_assets(card: dict[str, Any], labels: dict[str, str]) -> str:
    assets = [asset for asset in as_list(card.get("mediaAssets")) if isinstance(asset, dict) and asset.get("url")]
    if not assets:
        return ""
    items = []
    for asset in assets[:3]:
        caption = first_non_empty(asset.get("caption"), localized_value(str(asset.get("assetType") or ""), labels), "视觉证据图")
        items.append(
            f"""
            <figure>
              <img src="{escape(asset.get('url'))}" alt="{escape(caption)}" loading="lazy" />
              <figcaption>{escape(caption)}</figcaption>
            </figure>
            """
        )
    return f"<div class=\"media-grid\">{''.join(items)}</div>"


def render_source_facts(card: dict[str, Any], labels: dict[str, str]) -> str:
    facts = card.get("sourceFacts") if isinstance(card.get("sourceFacts"), dict) else {}
    if not facts:
        return ""
    blocks = []
    stage_titles = {"demand": "需求", "trend": "趋势", "visual": "视觉", "shelf": "货架"}
    hints = card.get("signalHints") if isinstance(card.get("signalHints"), dict) else {}
    hidden_main_labels = {"信号", "证据"}
    for stage in ("demand", "trend", "visual", "shelf"):
        fact = facts.get(stage) if isinstance(facts.get(stage), dict) else {}
        if not fact:
            continue
        detail_rows = [
            item for item in as_list(fact.get("detailFacts"))
            if isinstance(item, dict) and str(item.get("label") or "") not in hidden_main_labels
        ]
        blocks.append(
            f"""
            <div class="fact">
              <div class="fact-title"><b>{escape(stage_titles.get(stage, stage))}</b><span class="hint">{escape(hints.get(stage) or '')}</span></div>
              <p>{escape(fact.get('summary'))}</p>
              <label class="mini-label">{escape(label(labels, 'keyFact', '关键事实'))}</label>
              <dl>{''.join(f'<dt>{escape(item.get("label"))}</dt><dd>{escape(item.get("value"))}</dd>' for item in detail_rows)}</dl>
            </div>
            """
        )
    return (
        f"<section><label>{escape(label(labels, 'fourSourceFactChain', '四源事实链'))}</label>"
        f"<details open class=\"fact-details\"><summary>{escape(label(labels, 'fourSourceFactChain', '四源事实链'))}</summary>"
        f"<div class=\"fact-chain\">{''.join(blocks)}</div></details></section>"
    )


def render_cross_methods(card: dict[str, Any], labels: dict[str, str]) -> str:
    methods = [str(item) for item in as_list(card.get("crossValidationMethods")) if str(item).strip()]
    if not methods:
        return ""
    chips = "".join(f"<span>{escape(localized_value(method, labels))}</span>" for method in methods)
    return f"<section><label>{escape(label(labels, 'crossValidation', '交叉验证'))}</label><div class=\"chips\">{chips}</div></section>"


def format_metric_value(value: Any, *, currency: bool = False, percent: bool = False) -> str:
    number = safe_float(value)
    if percent:
        return f"{number * 100:.2f}%"
    if abs(number) >= 10000:
        formatted = f"{number / 10000:.1f}万"
    elif number.is_integer():
        formatted = f"{int(number):,}"
    else:
        formatted = f"{number:,.2f}"
    return f"¥{formatted}" if currency else formatted


def safe_float(value: Any) -> float:
    try:
        return float(value or 0)
    except (TypeError, ValueError):
        return 0.0


def render_metric_kpis(items: list[tuple[str, str]]) -> str:
    return '<div class="metric-kpis">' + "".join(
        f'<div class="metric-kpi"><strong>{escape(value)}</strong><span>{escape(name)}</span></div>'
        for name, value in items
    ) + "</div>"


def render_metric_goods(items: list[Any], *, growth: bool = False, own_product: bool = False, content: bool = False) -> str:
    goods = [item for item in items if isinstance(item, dict)][:3]
    if not goods:
        return '<div class="empty">暂无可展示商品指标</div>'
    rows: list[str] = []
    for item in goods:
        if content:
            metric_text = f"互动 {format_metric_value(item.get('interactionCount'))}"
            brand = ""
            display_name = item.get("title")
        elif own_product:
            metric_text = f"成交 {format_metric_value(item.get('realAmount'), currency=True)}"
            brand = ""
            display_name = item.get("goodsName")
        elif growth:
            metric_text = f"环比 {safe_float(item.get('salesRevenueMoM')):.2f}%"
            brand = str(item.get("brandName") or "")
            display_name = item.get("goodsName")
        else:
            metric_text = f"销售额 {format_metric_value(item.get('salesRevenue'), currency=True)}"
            brand = str(item.get("brandName") or "")
            display_name = item.get("goodsName")
        rows.append(
            f"""
            <li>
              <b>{escape(display_name or '未命名条目')}</b>
              <span>{escape(' · '.join(part for part in (brand, metric_text) if part))}</span>
            </li>
            """
        )
    return f'<ul class="metric-list">{"".join(rows)}</ul>'


def render_metric_overview(card: dict[str, Any], labels: dict[str, str]) -> str:
    groups = card.get("metricGroups") if isinstance(card.get("metricGroups"), dict) else {}
    content = groups.get("contentEngagement") if isinstance(groups.get("contentEngagement"), dict) else {}
    market = groups.get("marketCompetition") if isinstance(groups.get("marketCompetition"), dict) else {}
    own = groups.get("ownProductPerformance") if isinstance(groups.get("ownProductPerformance"), dict) else {}
    content_summary = content.get("summary") if isinstance(content.get("summary"), dict) else {}
    own_summary = own.get("summary") if isinstance(own.get("summary"), dict) else {}
    own_market = market.get("ownMarketPerformance") if isinstance(market.get("ownMarketPerformance"), dict) else {}
    competitors = market.get("trueCompetitors") if isinstance(market.get("trueCompetitors"), dict) else {}
    resolution = market.get("ownershipResolution") if isinstance(market.get("ownershipResolution"), dict) else {}
    own_trend = own.get("dailyTrend") if isinstance(own.get("dailyTrend"), dict) else {}
    direction_labels = {"growing": "增长", "declining": "下降", "flat": "持平", "unknown": "待补"}
    warnings = as_list(resolution.get("warnings")) + as_list(own.get("dataQuality", {}).get("warnings"))
    warning_html = ""
    if warnings:
        warning_html = (
            f'<div class="metric-warning"><b>{escape(label(labels, "dataQualityNotice", "数据质量提示"))}</b>'
            f'{render_list(ordered_unique([str(item) for item in warnings]))}</div>'
        )
    return f"""
      <section class="metric-grid">
        <div class="metric-panel">
          <h4>{escape(label(labels, 'contentEngagementMetrics', '内容互动指标'))}</h4>
          {render_metric_kpis([
              ('内容样本', format_metric_value(content_summary.get('contentCount'))),
              ('点赞', format_metric_value(content_summary.get('likedCount'))),
              ('收藏', format_metric_value(content_summary.get('collectedCount'))),
              ('评论', format_metric_value(content_summary.get('commentCount'))),
              ('分享', format_metric_value(content_summary.get('shareCount'))),
              ('互动总量', format_metric_value(content_summary.get('interactionCount'))),
          ])}
          <label class="mini-label">互动 TOP 内容</label>
          {render_metric_goods(content.get('topContent', []), content=True)}
        </div>
        <div class="metric-panel">
          <h4>{escape(label(labels, 'marketCompetitorMetrics', '市场与真实竞品指标'))}</h4>
          <div class="metric-subtitle">自有市场表现</div>
          {render_metric_goods(own_market.get('topRevenueGoods', []))}
          <div class="metric-subtitle">真实竞品表现</div>
          {render_metric_goods(competitors.get('topRevenueGoods', []))}
          <div class="metric-subtitle">增长 TOP</div>
          {render_metric_goods(competitors.get('topGrowthGoods', []), growth=True)}
        </div>
        <div class="metric-panel">
          <h4>{escape(label(labels, 'ownProductMetrics', '自有商品指标'))}</h4>
          {render_metric_kpis([
              ('自有商品', format_metric_value(own_summary.get('ownGoodsCount'))),
              ('访客', format_metric_value(own_summary.get('visitors'))),
              ('搜索访客', format_metric_value(own_summary.get('searchVisitors'))),
              ('成交金额', format_metric_value(own_summary.get('realAmount'), currency=True)),
              ('成交买家', format_metric_value(own_summary.get('realBuyers'))),
              ('成交转化率', format_metric_value(own_summary.get('conversionRate'), percent=True)),
              ('退款金额', format_metric_value(own_summary.get('refundAmount'), currency=True)),
              ('UV 价值', format_metric_value(own_summary.get('uvValue'), currency=True)),
          ])}
          <p class="metric-period">{escape(own_summary.get('observationWindow') or '观察窗口待补')}</p>
          <p class="metric-period">成交趋势：{escape(direction_labels.get(str(own_trend.get('realAmountDirection') or 'unknown'), '待补'))} · 访客趋势：{escape(direction_labels.get(str(own_trend.get('visitorsDirection') or 'unknown'), '待补'))}</p>
          <label class="mini-label">自有商品成交 TOP</label>
          {render_metric_goods(own.get('topGoods', []), own_product=True)}
        </div>
      </section>
      {warning_html}
    """


def render_viewpoints(card: dict[str, Any], labels: dict[str, str]) -> str:
    viewpoints = [item for item in as_list(card.get("viewpoints")) if isinstance(item, dict)]
    if not viewpoints:
        return ""
    items = []
    for viewpoint in viewpoints[:3]:
        supports = render_list(as_list(viewpoint.get("whatSupportsIt")), empty="暂无支撑事实")
        items.append(
            f"""
            <div class="viewpoint">
              <div class="viewpoint-main">
                <b>{escape(viewpoint.get('headline'))}</b>
                <p>{escape(viewpoint.get('whyItMatters'))}</p>
              </div>
              <div class="viewpoint-support">
                <span>{escape(label(labels, 'keyEvidence', '关键证据'))}</span>
                {supports}
              </div>
            </div>
            """
        )
    return f"<section><label>{escape(label(labels, 'viewpointDetails', '观点明细'))}</label><div class=\"viewpoints\">{''.join(items)}</div></section>"


def render_reference_facts(card: dict[str, Any], labels: dict[str, str]) -> str:
    groups = [item for item in as_list(card.get("referenceFactGroups")) if isinstance(item, dict)]
    if not groups:
        return ""
    blocks: list[str] = []
    for group in groups:
        refs = [item for item in as_list(group.get("facts")) if isinstance(item, dict)]
        items = []
        for ref in refs[:5]:
            items.append(
                f"""
                <li>
                  <p>{escape(ref.get('factText'))}</p>
                  <small>{escape(label(labels, 'reasonUsed', '引用原因'))}: {escape(ref.get('reasonUsed'))}</small>
                </li>
                """
            )
        if items:
            blocks.append(
                f"""
                <div class="reference-group">
                  <h4>{escape(group.get('sourceLabel'))}</h4>
                  <ol class="references">{''.join(items)}</ol>
                </div>
                """
            )
    return f"<section><label>{escape(label(labels, 'keyFactReferences', '关键事实引用'))}</label><div class=\"reference-groups\">{''.join(blocks)}</div></section>"


def render_card(card: dict[str, Any], labels: dict[str, str]) -> str:
    display = card.get("displayCopy") if isinstance(card.get("displayCopy"), dict) else {}
    status = str(card.get("qualityStatus") or "needs_review")
    status_label = label(labels, "verified" if status == "verified" else "needsReview", "已验证" if status == "verified" else "需复核")
    card_type = str(card.get("cardType") or "")
    primary_label = {
        "key_insight_viewpoint": label(labels, "keyInsightAndViewpoint", "关键洞察和核心观点"),
        "metric_overview": label(labels, "metricOverview", "关键指标概览"),
        "evidence_support": label(labels, "evidenceSupport", "四类证据支持"),
        "key_fact_references": label(labels, "keyFactReferences", "关键事实引用"),
    }.get(card_type, str(card.get("cardType") or ""))
    show_support = card_type in {"key_insight_viewpoint", "evidence_support", "key_fact_references"}
    show_risk_sections = card_type == "risk_gap"
    return f"""
      <article class="insight-card {escape(status)} {escape(str(card.get('layoutRole') or 'half'))}">
        <h3 class="card-title">{escape(card.get('headline') or primary_label)}</h3>
        <div class="card-top"><b>{escape(status_label)}</b></div>
        {render_media_assets(card, labels)}
        <p class="subheadline">{escape(card.get('subheadline'))}</p>
        {render_metric_overview(card, labels) if card_type == "metric_overview" else f"<section><label>{escape(label(labels, 'keyEvidence' if show_support else 'known', '已经成立'))}</label>{render_list(as_list(display.get('known')))}</section>"}
        {render_viewpoints(card, labels)}
        {render_source_facts(card, labels)}
        {render_cross_methods(card, labels)}
        {render_reference_facts(card, labels)}
        {f"<section><label>{escape(label(labels, 'hypothesis', '仍是假设'))}</label>{render_list(as_list(display.get('hypothesis')))}</section>" if show_risk_sections else ""}
        {f"<section><label>{escape(label(labels, 'missing', '还缺什么'))}</label>{render_list(as_list(display.get('missing')))}</section>" if show_risk_sections else ""}
        {f"<section><label>{escape(label(labels, 'businessRisks', '需要关注的业务风险'))}</label>{render_localized_list(as_list(display.get('risk')), labels)}</section>" if show_risk_sections else ""}
      </article>
    """


def render_deck_html(deck: dict[str, Any], report: dict[str, Any], labels: dict[str, str]) -> str:
    cards_by_id = {str(card.get("cardId")): card for card in as_list(deck.get("cards")) if isinstance(card, dict)}
    card_ids: list[str] = []
    for section in as_list(deck.get("deckSections")):
        if not isinstance(section, dict):
            continue
        card_ids.extend(str(card_id) for card_id in as_list(section.get("cardIds")) if str(card_id) in cards_by_id)
    cards_html = "\n".join(render_card(cards_by_id[card_id], labels) for card_id in card_ids)
    summary = report.get("executiveSummary") if isinstance(report.get("executiveSummary"), dict) else {}
    strategy = report.get("strategyContext") if isinstance(report.get("strategyContext"), dict) else {}
    quality = report.get("qualityEval") if isinstance(report.get("qualityEval"), dict) else {}
    return f"""<!doctype html>
<html lang="zh-CN">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>{escape(label(labels, 'pageTitle', '综合洞察卡片'))} · {escape(report.get('taskId'))}</title>
  <style>
    :root {{ --bg:#f6f3ef; --panel:#fffdf9; --ink:#20201d; --muted:#6f6b63; --line:rgba(40,36,30,.14); --accent:#b23a48; --blue:#2f5f78; --green:#23745b; --amber:#a45c1f; }}
    * {{ box-sizing:border-box; }}
    body {{ margin:0; background:var(--bg); color:var(--ink); font-family:-apple-system,BlinkMacSystemFont,"PingFang SC","Microsoft YaHei",sans-serif; }}
    main {{ width:min(1180px, calc(100% - 28px)); margin:0 auto; padding:24px 0 56px; }}
    .hero {{ border:1px solid var(--line); background:var(--panel); border-radius:8px; padding:18px; margin-bottom:18px; }}
    .eyebrow {{ color:var(--accent); font-size:12px; font-weight:800; }}
    h1 {{ margin:8px 0; font-size:30px; line-height:1.15; letter-spacing:0; }}
    .hero p {{ color:var(--muted); line-height:1.65; margin:0; }}
    .stats {{ display:grid; grid-template-columns:repeat(3,minmax(0,1fr)); gap:10px; margin-top:14px; }}
    .stat {{ background:#fff; border:1px solid var(--line); border-radius:8px; padding:12px; }}
    .stat strong {{ display:block; font-size:18px; }}
    .stat span {{ color:var(--muted); font-size:12px; }}
    .cards {{ display:grid; grid-template-columns:repeat(2,minmax(0,1fr)); gap:16px; align-items:start; margin-top:18px; }}
    .insight-card {{ background:var(--panel); border:1px solid var(--line); border-radius:8px; padding:16px; box-shadow:0 18px 42px rgba(60,45,35,.10); }}
    .insight-card.wide {{ grid-column:1 / -1; }}
    .insight-card.needs_review {{ border-color:rgba(164,92,31,.45); }}
    .media-grid {{ display:grid; grid-template-columns:repeat(3,minmax(0,1fr)); gap:8px; margin-bottom:12px; }}
    .media-grid figure {{ margin:0; border:1px solid var(--line); border-radius:8px; overflow:hidden; background:#fff; }}
    .media-grid img {{ width:100%; height:164px; object-fit:cover; display:block; }}
    .media-grid figcaption {{ padding:7px 8px; color:var(--muted); font-size:12px; line-height:1.35; }}
    .card-top {{ display:flex; justify-content:flex-end; gap:8px; color:var(--muted); font-size:12px; margin-bottom:8px; }}
    .card-top b {{ color:var(--green); }}
    .needs_review .card-top b {{ color:var(--amber); }}
    .card-title {{ margin:10px 0 10px; font-size:30px; line-height:1.15; overflow-wrap:anywhere; }}
    .subheadline {{ color:var(--muted); line-height:1.55; margin:0 0 8px; }}
    section {{ margin-top:10px; }}
    label {{ display:block; color:var(--accent); font-size:12px; font-weight:800; margin-bottom:5px; }}
    ul {{ margin:0; padding-left:18px; line-height:1.5; font-size:13px; }}
    .empty {{ color:var(--muted); font-size:12px; }}
    .next {{ background:#fff; border:1px solid var(--line); border-radius:8px; padding:10px; }}
    .next p {{ margin:0; color:var(--blue); font-weight:800; }}
    .fact-chain {{ display:grid; grid-template-columns:repeat(2,minmax(0,1fr)); gap:10px; }}
    .fact {{ background:#fff; border:1px solid var(--line); border-radius:8px; padding:10px; }}
    .fact-title {{ display:flex; align-items:center; justify-content:space-between; gap:8px; }}
    .fact b {{ color:var(--blue); }}
    .hint {{ color:var(--accent); background:rgba(178,58,72,.08); border:1px solid rgba(178,58,72,.18); border-radius:999px; padding:4px 7px; font-size:12px; font-weight:800; }}
    .mini-label {{ margin-top:8px; color:var(--muted); }}
    .fact p {{ margin:6px 0; color:var(--muted); line-height:1.45; font-size:13px; }}
    .fact dl {{ display:grid; grid-template-columns:82px minmax(0,1fr); gap:6px 8px; margin:8px 0 0; font-size:13px; line-height:1.45; }}
    .fact dt {{ color:var(--muted); font-weight:700; }}
    .fact dd {{ margin:0; overflow-wrap:anywhere; }}
    .chips {{ display:flex; flex-wrap:wrap; gap:6px; }}
    .chips span {{ background:#fff; border:1px solid var(--line); border-radius:999px; padding:5px 8px; color:var(--blue); font-size:12px; font-weight:700; }}
    .metric-grid {{ display:grid; grid-template-columns:repeat(3,minmax(0,1fr)); gap:12px; }}
    .metric-panel {{ background:#fff; border:1px solid var(--line); border-radius:8px; padding:12px; }}
    .metric-panel h4 {{ margin:0 0 10px; color:var(--blue); font-size:18px; }}
    .metric-kpis {{ display:grid; grid-template-columns:repeat(2,minmax(0,1fr)); gap:8px; }}
    .metric-kpi {{ border:1px solid var(--line); border-radius:8px; padding:9px; background:#fffdf9; }}
    .metric-kpi strong {{ display:block; font-size:18px; color:var(--ink); }}
    .metric-kpi span {{ display:block; color:var(--muted); font-size:12px; margin-top:2px; }}
    .metric-subtitle {{ color:var(--accent); font-size:12px; font-weight:800; margin:10px 0 6px; }}
    .metric-list {{ list-style:none; padding:0; margin:0; display:grid; gap:8px; }}
    .metric-list li {{ border:1px solid var(--line); border-radius:8px; padding:8px; background:#fffdf9; }}
    .metric-list b {{ display:block; color:var(--ink); font-size:13px; line-height:1.35; }}
    .metric-list span {{ display:block; color:var(--muted); font-size:12px; margin-top:4px; }}
    .metric-warning {{ margin-top:12px; border:1px solid rgba(164,92,31,.35); background:rgba(164,92,31,.07); border-radius:8px; padding:10px; }}
    .metric-warning b {{ color:var(--amber); font-size:13px; }}
    .metric-period {{ margin:8px 0 0; color:var(--muted); font-size:12px; }}
    .viewpoints {{ display:grid; grid-template-columns:1fr; gap:12px; }}
    .viewpoint {{ display:grid; grid-template-columns:minmax(220px,.42fr) minmax(0,1fr); gap:16px; background:#fff; border:1px solid var(--line); border-radius:8px; padding:14px; }}
    .viewpoint b {{ color:var(--blue); }}
    .viewpoint p {{ margin:6px 0; color:var(--muted); line-height:1.45; font-size:13px; }}
    .viewpoint-support {{ border-left:1px solid var(--line); padding-left:14px; }}
    .viewpoint-support span {{ display:block; color:var(--accent); font-size:12px; font-weight:800; margin-bottom:5px; }}
    .reference-groups {{ display:grid; grid-template-columns:repeat(2,minmax(0,1fr)); gap:12px; }}
    .reference-group {{ background:#fff; border:1px solid var(--line); border-radius:8px; padding:12px; }}
    .reference-group h4 {{ margin:0 0 8px; color:var(--blue); font-size:16px; }}
    .references {{ margin:0; padding-left:20px; display:grid; grid-template-columns:1fr; gap:8px; }}
    .references li {{ background:#fff; border:1px solid var(--line); border-radius:8px; padding:10px; }}
    .references b {{ color:var(--blue); }}
    .references p {{ margin:6px 0; line-height:1.5; }}
    .references small {{ display:block; color:var(--muted); line-height:1.45; }}
    details {{ margin-top:12px; border-top:1px solid var(--line); padding-top:10px; color:var(--muted); font-size:12px; }}
    summary {{ cursor:pointer; color:var(--blue); font-weight:700; }}
    @media (max-width:820px) {{ main {{ width:min(100% - 18px, 480px); padding-top:12px; }} .stats {{ grid-template-columns:repeat(2,minmax(0,1fr)); }} .cards {{ grid-template-columns:1fr; }} .insight-card.wide {{ grid-column:auto; }} .media-grid {{ grid-template-columns:1fr; }} .fact-chain {{ grid-template-columns:1fr; }} .metric-grid {{ grid-template-columns:1fr; }} .viewpoint {{ grid-template-columns:1fr; }} .viewpoint-support {{ border-left:0; border-top:1px solid var(--line); padding:10px 0 0; }} .reference-groups {{ grid-template-columns:1fr; }} }}
  </style>
</head>
<body>
  <main>
    <section class="hero">
      <div class="eyebrow">Insight Report</div>
      <h1>{escape(label(labels, 'pageTitle', '综合洞察卡片'))}</h1>
      <p>{escape(summary.get('oneLineJudgement') or label(labels, 'pageSubtitle', '综合洞察卡片'))}</p>
      <div class="stats">
        <div class="stat"><strong>{escape('通过' if quality.get('overallPass') else '需复核')}</strong><span>{escape(label(labels, 'qualityStatus', '质量状态'))}</span></div>
        <div class="stat"><strong>{len(as_list(report.get('insightThreads')))}</strong><span>洞察线程</span></div>
        <div class="stat"><strong>{len(as_list(strategy.get('activeGates')))}</strong><span>{escape(label(labels, 'activeGates', '活跃边界'))}</span></div>
      </div>
    </section>
    <section class="cards" aria-label="核心洞察卡片">
      {cards_html}
    </section>
  </main>
</body>
</html>
"""


def render_report_md(report: dict[str, Any]) -> str:
    summary = report.get("executiveSummary") if isinstance(report.get("executiveSummary"), dict) else {}
    synthesis = report.get("coreSynthesis") if isinstance(report.get("coreSynthesis"), dict) else {}
    core_summary = synthesis.get("coreSummary") if isinstance(synthesis.get("coreSummary"), dict) else {}
    logic = synthesis.get("supportingLogic") if isinstance(synthesis.get("supportingLogic"), dict) else {}
    lines = [
        "# Insight Report",
        "",
        "## 洞察到了什么",
        "",
        core_summary.get("oneLineInsight") or summary.get("oneLineJudgement", ""),
        "",
        "## 核心观点",
        "",
    ]
    for viewpoint in as_list(synthesis.get("coreViewpoints")):
        if not isinstance(viewpoint, dict):
            continue
        lines.extend(
            [
                f"### {viewpoint.get('headline')}",
                "",
                str(viewpoint.get("whyItMatters") or ""),
                "",
            ]
        )
    lines.extend(
        [
            "## 事实与推理",
            "",
        ]
    )
    for step in as_list(logic.get("reasoningSteps")):
        lines.append(f"- {step}")
    lines.extend(
        [
        "",
        "## 关键洞察",
        "",
        ]
    )
    for thread in as_list(report.get("insightThreads")):
        if not isinstance(thread, dict):
            continue
        lines.extend(
            [
                f"### {thread.get('headline')}",
                "",
                str(thread.get("businessMeaning") or ""),
                "",
                f"- 类型: `{thread.get('crossStagePattern')}`",
                f"- 置信度: `{thread.get('confidence')}`",
                f"- 下一步: `{thread.get('recommendedNextStep')}`",
                f"- Evidence refs: `{', '.join(as_list(thread.get('supportingEvidenceIds')))}`",
                "",
            ]
        )
    lines.extend(["## 风险与缺口", ""])
    for item in as_list(report.get("risksAndGuardrails")) + as_list(report.get("evidenceGaps")):
        lines.append(f"- {item}")
    lines.append("")
    return "\n".join(lines)


def build_insight_report(*, artifact_root: Path, strict: bool = False, locale: str = DEFAULT_LOCALE) -> dict[str, Any]:
    resolved_locale, labels = load_locale(locale)
    preflight, data, resolved_pack = preflight_inputs(artifact_root, strict)
    resolved_pack = resolved_pack or {}
    metric_matrix, metric_issues = load_metric_matrix(artifact_root, strict)
    if metric_matrix and metric_matrix.get("qualityEval", {}).get("overallPass") is not True:
        metric_issues.append("metric matrix qualityEval.overallPass is not true")
    if metric_issues:
        preflight["issues"].extend(metric_issues)
        if preflight["status"] == "passed":
            preflight["status"] = "warning"
    if strict and preflight["status"] != "passed":
        for issue in preflight["issues"]:
            print(f"ISSUE: {issue}")
        raise SystemExit(1)

    candidates, threads = build_cross_insights(data, resolved_pack)
    threads = merge_existing_extra_threads(artifact_root, threads)
    _backfill_thread_identity(threads, data)
    coverage = evidence_coverage(data)
    strategy = resolved_pack or {}
    risks = ordered_unique(
        [str(item) for item in as_list(strategy.get("activeGates"))]
        + [str(item) for item in as_list(strategy.get("missingStrategyInputs"))]
        + [risk for thread in threads for risk in as_list(thread.get("risksAndGuardrails"))]
    )
    gaps = ordered_unique([gap for thread in threads for gap in as_list(thread.get("whatIsMissing"))])
    eligible = [thread.get("threadId") for thread in threads if thread.get("recommendedNextStep") == "enter_opportunity_translation"]
    recommended_path = "enter_opportunity_translation" if eligible else "collect_more_evidence"
    report = {
        "taskId": data.get("demand", {}).get("taskId") or data.get("evidence", {}).get("taskId") or artifact_root.name,
        "skillName": "insight-report",
        "createdAt": now_iso(),
        "inputRefs": {"artifactRoot": str(artifact_root), **INPUT_FILES},
        "metricMatrixRef": METRIC_MATRIX_REL if metric_matrix else None,
        "preflight": preflight,
        "sourceQuality": source_quality(data),
        "strategyContext": {
            "resolvedPackId": strategy.get("resolvedPackId"),
            "fallbackFlags": strategy.get("fallbackFlags", {}),
            "activeGates": strategy.get("activeGates", []),
            "missingStrategyInputs": strategy.get("missingStrategyInputs", []),
        },
        "evidenceCoverage": coverage,
        "metricSummary": build_metric_summary(metric_matrix),
        "executiveSummary": {
            "oneLineJudgement": threads[-1]["headline"] if threads else "当前证据不足以形成综合洞察",
            "evidenceState": f"需求 {coverage['demandSignalCount']}｜趋势 {coverage['trendSignalCount']}｜视觉 {coverage['visualPromiseCount']}｜货架 {coverage['shelfSignalCount']}",
            "recommendedPath": recommended_path,
        },
        "crossInsightCandidates": candidates,
        "insightThreads": threads,
        "evidenceGaps": gaps,
        "risksAndGuardrails": risks,
        "downstreamHandoff": {
            "readyForOpportunityTranslation": bool(eligible),
            "eligibleThreadIds": eligible,
            "blockedReasons": [] if eligible else ["no eligible full-chain or validated cross insight"],
        },
    }
    report["coreSynthesis"] = build_core_synthesis(report, data)
    report["qualityEval"] = evaluate_report(report)
    report["_metricMatrix"] = metric_matrix or {}
    deck = build_deck_cards(report, labels)
    report.pop("_metricMatrix", None)
    candidate_doc = build_candidate_opportunity_cards_doc(
        artifact_root=artifact_root,
        report=report,
        data=data,
        metric_matrix=metric_matrix,
        resolved=strategy,
    )
    evaluation_matrix = build_opportunity_evaluation_matrix_doc(
        artifact_root=artifact_root,
        candidate_doc=candidate_doc,
        report=report,
        metric_matrix=metric_matrix,
        resolved=strategy,
    )
    report["downstreamHandoff"]["candidateOpportunityCardsRef"] = "insight/candidate_opportunity_cards.json"
    report["downstreamHandoff"]["opportunityEvaluationMatrixRef"] = "insight/opportunity_evaluation_matrix.json"
    report["downstreamHandoff"]["eligibleCandidateOpportunityIds"] = [
        str(card.get("opportunityId"))
        for card in as_list(candidate_doc.get("candidateOpportunityCards"))
        if as_list(card.get("linkedInsightThreadIds"))
    ]

    output_dir = artifact_root / "insight"
    output_dir.mkdir(parents=True, exist_ok=True)
    write_json(output_dir / "insight_report.json", report)
    (output_dir / "insight_report.md").write_text(render_report_md(report), encoding="utf-8")
    write_json(output_dir / "insight_card_deck.json", deck)
    (output_dir / "insight_card_deck.html").write_text(render_deck_html(deck, report, labels), encoding="utf-8")
    write_json(output_dir / "insight_eval.json", report["qualityEval"])
    write_json(output_dir / "candidate_opportunity_cards.json", candidate_doc)
    (output_dir / "candidate_opportunity_cards.html").write_text(render_candidate_opportunity_cards_html(candidate_doc), encoding="utf-8")
    write_json(output_dir / "opportunity_evaluation_matrix.json", evaluation_matrix)
    write_json(output_dir / "opportunity_evaluation_eval.json", evaluation_matrix["qualityEval"])
    return report


def main() -> int:
    parser = argparse.ArgumentParser(description="Build insight report and insight card deck.")
    parser.add_argument("--artifact-root", type=Path, required=True)
    parser.add_argument("--strict", action="store_true")
    parser.add_argument("--locale", default=DEFAULT_LOCALE)
    args = parser.parse_args()
    try:
        report = build_insight_report(artifact_root=args.artifact_root, strict=args.strict, locale=args.locale)
    except SystemExit:
        raise
    except Exception as exc:
        print(f"ISSUE: {exc}")
        return 1

    output_dir = args.artifact_root / "insight"
    print(f"insight report generated: {output_dir / 'insight_report.json'}")
    print(f"insight card deck generated: {output_dir / 'insight_card_deck.html'}")
    print(
        "summary "
        f"threads={len(report['insightThreads'])} "
        f"preflight={report['preflight']['status']} "
        f"qualityPass={report['qualityEval']['overallPass']}"
    )
    for issue in report["preflight"].get("issues", []):
        print(f"ISSUE: {issue}")
    
    # Auto-invoke report-taste-adapter to render business-readable taste layer
    taste_builder = Path(__file__).resolve().parents[3] / "core" / "report-taste-adapter" / "scripts" / "build_report_taste_adapter.py"
    if taste_builder.exists():
        taste_result = subprocess.run(
            [sys.executable, str(taste_builder), "--artifact-root", str(args.artifact_root)],
            capture_output=True, text=True
        )
        if taste_result.returncode == 0:
            print(f"taste layer generated: {output_dir / 'insight_report_taste.md'}")
            print(f"taste artifact generated: {output_dir / 'insight_report_artifact.html'}")
        else:
            print(f"WARN: taste adapter failed (non-blocking): {taste_result.stderr[:200]}")
    
    return 0 if report["preflight"]["status"] != "failed" else 1


if __name__ == "__main__":
    raise SystemExit(main())
