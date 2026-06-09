#!/usr/bin/env python3
"""Build traceable HTML analysis cards from specialist reasoning outputs."""

from __future__ import annotations

import argparse
import html
import json
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

FORBIDDEN_SCORE_KEYS = {
    "opportunityScore",
    "weightedScore",
    "ranking",
    "rankedOpportunityCards",
    "priority",
}

SUPPORTED_STAGES = {"demand", "trend", "visual", "shelf"}
STAGE_FILES = {
    "demand": "reasoning/demand_signals.json",
    "trend": "reasoning/trend_signals.json",
    "visual": "reasoning/visual_hypotheses.json",
    "shelf": "reasoning/shelf_fit_report.json",
}

DEFAULT_LOCALE = "zh-CN"

VISUAL_MEDIA_FIELD_SPECS = {
    "coverUrl": "cover",
    "mainImageUrl": "main_image",
    "imageUrl": "image",
    "videoFirstFrameUrl": "video_first_frame",
    "firstFrameUrl": "video_first_frame",
    "thumbnailUrl": "thumbnail",
    "posterUrl": "poster",
}


def load_json(path: Path) -> dict[str, Any]:
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise ValueError(f"{path}: root must be an object")
    return data


def write_json(path: Path, data: dict[str, Any]) -> None:
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def repo_root() -> Path:
    return Path(__file__).resolve().parents[4]


def rel(path: Path, root: Path) -> str:
    try:
        return str(path.relative_to(root))
    except ValueError:
        return str(path)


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


def text_len(value: Any) -> int:
    return len(str(value or "").strip())


def truncate_text(value: Any, limit: int) -> str:
    text = " ".join(str(value or "").split())
    if len(text) <= limit:
        return text
    if limit <= 1:
        return text[:limit]
    return text[: limit - 1] + "…"


def first_non_empty(*values: Any) -> str:
    for value in values:
        text = str(value or "").strip()
        if text:
            return text
    return ""


def as_list(value: Any) -> list[Any]:
    return value if isinstance(value, list) else []


def skill_dir() -> Path:
    return Path(__file__).resolve().parents[1]


def load_locale(locale: str) -> tuple[str, dict[str, str]]:
    requested = locale or DEFAULT_LOCALE
    i18n_dir = skill_dir() / "templates/i18n"
    path = i18n_dir / f"{requested}.json"
    if not path.exists():
        requested = DEFAULT_LOCALE
        path = i18n_dir / f"{DEFAULT_LOCALE}.json"
    labels = load_json(path)
    return requested, {str(key): str(value) for key, value in labels.items()}


def evidence_index(evidence_pack: dict[str, Any]) -> dict[str, dict[str, Any]]:
    blocks = evidence_pack.get("evidenceBlocks")
    if not isinstance(blocks, list):
        return {}
    return {
        str(block.get("evidenceId")): block
        for block in blocks
        if isinstance(block, dict) and block.get("evidenceId")
    }


def evidence_quote(block: dict[str, Any]) -> str:
    facts = block.get("facts") if isinstance(block.get("facts"), dict) else {}
    return first_non_empty(
        block.get("rawExcerpt"),
        facts.get("content"),
        facts.get("comment"),
        facts.get("title"),
        facts.get("desc"),
        block.get("claim"),
    )


def evidence_source_label(block: dict[str, Any]) -> str:
    facts = block.get("facts") if isinstance(block.get("facts"), dict) else {}
    author = first_non_empty(facts.get("authorNickname"), facts.get("nickname"))
    location = first_non_empty(facts.get("ipLocation"))
    if author and location:
        return f"{author}｜{location}"
    return author or location or "用户原声"


def trend_evidence_snippet(block: dict[str, Any]) -> str:
    facts = block.get("facts") if isinstance(block.get("facts"), dict) else {}
    velocity = []
    velocity_labels = {
        "salesRevenueMoM": "销售额月环比",
        "salesRevenueYoY": "销售额同比",
        "salesVolumeMoM": "销量月环比",
        "salesVolumeYoY": "销量同比",
    }
    for key, localized_key in velocity_labels.items():
        if facts.get(key) not in (None, ""):
            velocity.append(f"{localized_key}: {facts.get(key)}")
    parts = [
        first_non_empty(block.get("rawExcerpt")),
        first_non_empty(facts.get("goodsName"), facts.get("keyword")),
        first_non_empty(facts.get("sellingPoint")),
        "；".join(velocity),
    ]
    return "｜".join(ordered_unique([part for part in parts if part]))


def generic_evidence_snippet(block: dict[str, Any]) -> str:
    facts = block.get("facts") if isinstance(block.get("facts"), dict) else {}
    parts = [
        first_non_empty(block.get("rawExcerpt")),
        first_non_empty(facts.get("title"), facts.get("goodsName"), facts.get("keyword")),
        first_non_empty(facts.get("desc"), facts.get("sellingPoint")),
        first_non_empty(facts.get("priceBand"), facts.get("price")),
        first_non_empty(facts.get("coverUrl"), facts.get("mainImageUrl"), facts.get("link")),
    ]
    return "｜".join(ordered_unique([part for part in parts if part]))


def visual_asset_label_key(asset_type: Any) -> str:
    return {
        "cover": "coverImage",
        "main_image": "mainImage",
        "mainImage": "mainImage",
        "video_first_frame": "videoFirstFrame",
        "videoFirstFrame": "videoFirstFrame",
        "first_frame": "videoFirstFrame",
    }.get(str(asset_type or ""), "supportingImage")


def visual_media_assets_from_block(evidence_id: str, block: dict[str, Any]) -> list[dict[str, Any]]:
    facts = block.get("facts") if isinstance(block.get("facts"), dict) else {}
    assets: list[dict[str, Any]] = []
    seen_urls: set[str] = set()
    for field, asset_type in VISUAL_MEDIA_FIELD_SPECS.items():
        raw_value = facts.get(field)
        values = raw_value if isinstance(raw_value, list) else [raw_value]
        for value in values:
            url = str(value or "").strip()
            if not url or url in seen_urls:
                continue
            seen_urls.add(url)
            caption = first_non_empty(
                facts.get("title"),
                facts.get("goodsName"),
                facts.get("desc"),
                block.get("rawExcerpt"),
                asset_type,
            )
            assets.append(
                {
                    "assetId": f"{evidence_id}_{field}_{len(assets) + 1}",
                    "assetType": asset_type,
                    "url": url,
                    "sourceEvidenceId": evidence_id,
                    "displayRole": "primary" if not assets else "supporting",
                    "caption": truncate_text(caption, 56),
                    "traceStatus": "found",
                }
            )
    return assets


def visual_media_assets_from_promise(
    promise: dict[str, Any],
    evidence_ids: list[str],
    index: dict[str, dict[str, Any]],
) -> list[dict[str, Any]]:
    assets: list[dict[str, Any]] = []
    seen_urls: set[str] = set()
    declared_assets = as_list(promise.get("visualEvidenceAssets"))
    for item in declared_assets:
        if not isinstance(item, dict):
            continue
        source_id = str(item.get("sourceEvidenceId") or "").strip()
        url = str(item.get("url") or "").strip()
        if not source_id or not url or url in seen_urls:
            continue
        block = index.get(source_id)
        if not block:
            continue
        allowed_urls = {asset["url"] for asset in visual_media_assets_from_block(source_id, block)}
        if url not in allowed_urls:
            continue
        seen_urls.add(url)
        assets.append(
            {
                "assetId": str(item.get("assetId") or f"{source_id}_asset_{len(assets) + 1}"),
                "assetType": str(item.get("assetType") or "image"),
                "url": url,
                "sourceEvidenceId": source_id,
                "displayRole": str(item.get("displayRole") or ("primary" if not assets else "supporting")),
                "caption": truncate_text(first_non_empty(item.get("caption"), generic_evidence_snippet(block)), 56),
                "traceStatus": "found",
            }
        )
        if len(assets) >= 3:
            return assets

    for evidence_id in evidence_ids:
        block = index.get(evidence_id)
        if not block:
            continue
        for asset in visual_media_assets_from_block(evidence_id, block):
            if asset["url"] in seen_urls:
                continue
            seen_urls.add(asset["url"])
            if not assets:
                asset["displayRole"] = "primary"
            assets.append(asset)
            if len(assets) >= 3:
                return assets
    return assets


def detect_stage(artifact_root: Path, requested_stage: str) -> tuple[str | None, list[str]]:
    issues: list[str] = []
    if requested_stage != "auto":
        return requested_stage, issues
    for stage, relative_path in STAGE_FILES.items():
        if (artifact_root / relative_path).exists():
            return stage, issues
    issues.append("no reasoning artifact found; run demand-analysis before analysis-card-visualization")
    return None, issues


def run_demand_validator(artifact_root: Path) -> tuple[bool, list[str]]:
    validator = repo_root() / "skills/reasoning/demand-analysis/scripts/validate_demand_analysis.py"
    if not validator.exists():
        return False, [f"missing demand validator: {validator}"]
    result = subprocess.run(
        [sys.executable, "-B", str(validator), "--artifact-root", str(artifact_root)],
        cwd=repo_root(),
        text=True,
        capture_output=True,
        check=False,
    )
    output = "\n".join(part for part in (result.stdout, result.stderr) if part.strip())
    issues = [
        line.removeprefix("ISSUE: ").strip()
        for line in output.splitlines()
        if line.startswith("ISSUE:")
    ]
    if result.returncode != 0 and not issues:
        issues.append(output.strip() or "demand-analysis validation failed")
    return result.returncode == 0, issues


def run_trend_validator(artifact_root: Path) -> tuple[bool, list[str]]:
    validator = repo_root() / "skills/reasoning/trend-insight/scripts/validate_trend_insight.py"
    if not validator.exists():
        return False, [f"missing trend validator: {validator}"]
    result = subprocess.run(
        [sys.executable, "-B", str(validator), "--artifact-root", str(artifact_root)],
        cwd=repo_root(),
        text=True,
        capture_output=True,
        check=False,
    )
    output = "\n".join(part for part in (result.stdout, result.stderr) if part.strip())
    issues = [
        line.removeprefix("ISSUE: ").strip()
        for line in output.splitlines()
        if line.startswith("ISSUE:")
    ]
    if result.returncode != 0 and not issues:
        issues.append(output.strip() or "trend-insight validation failed")
    return result.returncode == 0, issues


def run_visual_validator(artifact_root: Path) -> tuple[bool, list[str]]:
    validator = repo_root() / "skills/reasoning/visual-demand-probe/scripts/validate_visual_demand_probe.py"
    if not validator.exists():
        return False, [f"missing visual validator: {validator}"]
    result = subprocess.run(
        [sys.executable, "-B", str(validator), "--artifact-root", str(artifact_root)],
        cwd=repo_root(),
        text=True,
        capture_output=True,
        check=False,
    )
    output = "\n".join(part for part in (result.stdout, result.stderr) if part.strip())
    issues = [
        line.removeprefix("ISSUE: ").strip()
        for line in output.splitlines()
        if line.startswith("ISSUE:")
    ]
    if result.returncode != 0 and not issues:
        issues.append(output.strip() or "visual-demand-probe validation failed")
    return result.returncode == 0, issues


def run_shelf_validator(artifact_root: Path) -> tuple[bool, list[str]]:
    validator = repo_root() / "skills/reasoning/shelf-fit-analysis/scripts/validate_shelf_fit_analysis.py"
    if not validator.exists():
        return False, [f"missing shelf validator: {validator}"]
    result = subprocess.run(
        [sys.executable, "-B", str(validator), "--artifact-root", str(artifact_root)],
        cwd=repo_root(),
        text=True,
        capture_output=True,
        check=False,
    )
    output = "\n".join(part for part in (result.stdout, result.stderr) if part.strip())
    issues = [
        line.removeprefix("ISSUE: ").strip()
        for line in output.splitlines()
        if line.startswith("ISSUE:")
    ]
    if result.returncode != 0 and not issues:
        issues.append(output.strip() or "shelf-fit-analysis validation failed")
    return result.returncode == 0, issues


def preflight_inputs(
    artifact_root: Path,
    *,
    stage: str | None,
    strict: bool,
) -> tuple[dict[str, Any], dict[str, Any] | None, dict[str, Any] | None, dict[str, Any] | None]:
    issues: list[str] = []
    required_next_skill: str | None = None
    demand_output: dict[str, Any] | None = None
    reasoning_output: dict[str, Any] | None = None
    evidence_pack: dict[str, Any] | None = None
    resolved_pack: dict[str, Any] | None = None

    if not artifact_root.exists():
        issues.append(f"missing artifactRoot: {artifact_root}")

    if stage is None:
        issues.append("missing stage; no supported reasoning artifact discovered")
        required_next_skill = "demand-analysis"
    elif stage not in SUPPORTED_STAGES:
        issues.append(f"unsupported stage for v1: {stage}")
        required_next_skill = f"{stage}-analysis"

    reasoning_path = artifact_root / STAGE_FILES.get(stage or "demand", STAGE_FILES["demand"])
    evidence_path = artifact_root / "evidence/evidence_pack.json"
    resolved_path = artifact_root / "strategy/resolved_parameter_pack.json"

    if stage == "demand":
        demand_path = artifact_root / STAGE_FILES["demand"]
        if not demand_path.exists():
            issues.append(f"missing demand output: {demand_path}; run demand-analysis")
            required_next_skill = "demand-analysis"
        else:
            demand_output = load_json(demand_path)
            reasoning_output = demand_output

        if not evidence_path.exists():
            issues.append(f"missing EvidencePack: {evidence_path}; run evidence-pack")
            required_next_skill = required_next_skill or "evidence-pack"
        else:
            evidence_pack = load_json(evidence_path)

        if resolved_path.exists():
            resolved_pack = load_json(resolved_path)
        else:
            issues.append(f"missing ResolvedParameterPack: {resolved_path}; run parameter-pack-management")
            required_next_skill = required_next_skill or "parameter-pack-management"

        if demand_output and evidence_pack:
            ok, validator_issues = run_demand_validator(artifact_root)
            if not ok:
                issues.extend(f"demand validator: {issue}" for issue in validator_issues)

    if stage == "trend":
        trend_path = artifact_root / STAGE_FILES["trend"]
        if not trend_path.exists():
            issues.append(f"missing trend output: {trend_path}; run trend-insight")
            required_next_skill = "trend-insight"
        else:
            reasoning_output = load_json(trend_path)

        if not evidence_path.exists():
            issues.append(f"missing EvidencePack: {evidence_path}; run evidence-pack")
            required_next_skill = required_next_skill or "evidence-pack"
        else:
            evidence_pack = load_json(evidence_path)

        if resolved_path.exists():
            resolved_pack = load_json(resolved_path)
        else:
            issues.append(f"missing ResolvedParameterPack: {resolved_path}; run parameter-pack-management")
            required_next_skill = required_next_skill or "parameter-pack-management"

        if reasoning_output and evidence_pack:
            ok, validator_issues = run_trend_validator(artifact_root)
            if not ok:
                issues.extend(f"trend validator: {issue}" for issue in validator_issues)

    if stage == "visual":
        if not reasoning_path.exists():
            issues.append(f"missing visual output: {reasoning_path}; run visual-demand-probe")
            required_next_skill = "visual-demand-probe"
        else:
            reasoning_output = load_json(reasoning_path)

        if not evidence_path.exists():
            issues.append(f"missing EvidencePack: {evidence_path}; run evidence-pack")
            required_next_skill = required_next_skill or "evidence-pack"
        else:
            evidence_pack = load_json(evidence_path)

        if resolved_path.exists():
            resolved_pack = load_json(resolved_path)
        else:
            issues.append(f"missing ResolvedParameterPack: {resolved_path}; run parameter-pack-management")
            required_next_skill = required_next_skill or "parameter-pack-management"

        if reasoning_output and evidence_pack:
            ok, validator_issues = run_visual_validator(artifact_root)
            if not ok:
                issues.extend(f"visual validator: {issue}" for issue in validator_issues)

    if stage == "shelf":
        if not reasoning_path.exists():
            issues.append(f"missing shelf output: {reasoning_path}; run shelf-fit-analysis")
            required_next_skill = "shelf-fit-analysis"
        else:
            reasoning_output = load_json(reasoning_path)

        if not evidence_path.exists():
            issues.append(f"missing EvidencePack: {evidence_path}; run evidence-pack")
            required_next_skill = required_next_skill or "evidence-pack"
        else:
            evidence_pack = load_json(evidence_path)

        if resolved_path.exists():
            resolved_pack = load_json(resolved_path)
        else:
            issues.append(f"missing ResolvedParameterPack: {resolved_path}; run parameter-pack-management")
            required_next_skill = required_next_skill or "parameter-pack-management"

        if reasoning_output and evidence_pack:
            ok, validator_issues = run_shelf_validator(artifact_root)
            if not ok:
                issues.extend(f"shelf validator: {issue}" for issue in validator_issues)

    status = "passed"
    if issues:
        status = "failed" if strict or reasoning_output is None or evidence_pack is None else "warning"
    preflight = {
        "status": status,
        "issues": issues,
        "requiredNextSkill": required_next_skill,
    }
    return preflight, reasoning_output, evidence_pack, resolved_pack


def headline_for_signal(signal: dict[str, Any], quality_ok: bool) -> str:
    strength = str(signal.get("strength") or "unknown")
    pain = truncate_text(signal.get("painOrJob") or "需求信号待补充", 24)
    if strength in {"weak", "hypothesis", "unknown"} or not quality_ok:
        return truncate_text(f"待验证：{pain}", 28)
    return truncate_text(pain, 28)


def subheadline_for_signal(signal: dict[str, Any]) -> str:
    customer = truncate_text(signal.get("customer"), 22)
    scenario = truncate_text(signal.get("scenario"), 34)
    if customer and scenario:
        return truncate_text(f"{customer}｜{scenario}", 60)
    return truncate_text(customer or scenario or signal.get("whyThisIsDemand") or "证据支持的需求信号", 60)


def display_copy_for_signal(signal: dict[str, Any], quality_ok: bool) -> dict[str, str]:
    headline = headline_for_signal(signal, quality_ok)
    customer = str(signal.get("customer") or "").strip()
    scenario = str(signal.get("scenario") or "").strip()
    pain = str(signal.get("painOrJob") or "").strip()
    outcome = str(signal.get("desiredOutcome") or "").strip()
    why = str(signal.get("whyThisIsDemand") or "").strip()
    summary_parts = [part for part in (customer, scenario) if part]
    summary = "；".join(summary_parts) if len(summary_parts) == 2 else first_non_empty(customer, scenario, pain)
    insight = first_non_empty(
        f"这类用户的核心任务是：{pain}；理想结果是：{outcome}。" if pain and outcome else "",
        why,
        pain,
    )
    evidence = first_non_empty(
        why,
        "该结论来自需求分析中已回溯的用户评论、问答或评价片段。",
    )
    return {
        "headline": headline,
        "summary": truncate_text(summary, 88),
        "insightExplanation": truncate_text(insight, 160),
        "evidenceExplanation": truncate_text(evidence, 140),
    }


def display_copy_for_trend(signal: dict[str, Any], quality_ok: bool) -> dict[str, str]:
    name = str(signal.get("trendName") or signal.get("description") or "趋势信号待补充").strip()
    headline = truncate_text(name if quality_ok else f"待验证：{name}", 28)
    meaning = str(signal.get("businessMeaning") or "").strip()
    why = str(signal.get("whyThisIsTrend") or "").strip()
    summary = first_non_empty(meaning, why, signal.get("description"))
    insight = first_non_empty(
        meaning,
        why,
        signal.get("description"),
    )
    evidence = first_non_empty(why, "该趋势来自已回溯的速度、价格带、关键词或货架变化证据。")
    return {
        "headline": headline,
        "summary": truncate_text(summary, 60),
        "insightExplanation": truncate_text(insight, 180),
        "evidenceExplanation": truncate_text(evidence, 150),
    }


def display_copy_for_visual(promise: dict[str, Any], quality_ok: bool) -> dict[str, str]:
    name = str(promise.get("promise") or "视觉承诺待补充").strip()
    headline = truncate_text(name if quality_ok else f"待验证：{name}", 28)
    summary = first_non_empty(promise.get("businessMeaning"), promise.get("whyThisIsVisualPromise"), name)
    insight = first_non_empty(
        promise.get("businessMeaning"),
        promise.get("whyThisIsVisualPromise"),
        "该卡片只呈现视觉承诺，不把画面效果升级为真实需求。",
    )
    evidence = first_non_empty(promise.get("whyThisIsVisualPromise"), "该视觉假设来自已回溯的封面、标题、主图或场景素材。")
    return {
        "headline": headline,
        "summary": truncate_text(summary, 60),
        "insightExplanation": truncate_text(insight, 180),
        "evidenceExplanation": truncate_text(evidence, 150),
    }


def display_copy_for_shelf(signal: dict[str, Any], quality_ok: bool) -> dict[str, str]:
    direction = str(signal.get("opportunityDirectionRef") or "货架承接方向待补充").strip()
    headline = truncate_text(direction if quality_ok else f"需复核：{direction}", 28)
    summary = first_non_empty(signal.get("businessMeaning"), f"评估 {direction} 的自有市场表现、真实竞品对比和差异化空间。")
    insight = first_non_empty(
        signal.get("businessMeaning"),
        "该卡片只判断货架承接与差异化，不输出机会优先级。",
    )
    evidence = "该货架判断来自已回溯的商品、SKU、价格带、主图、评价或链接证据。"
    return {
        "headline": headline,
        "summary": truncate_text(summary, 60),
        "insightExplanation": truncate_text(insight, 180),
        "evidenceExplanation": truncate_text(evidence, 150),
    }


def badge_for_block(evidence_id: str, block: dict[str, Any] | None) -> dict[str, Any]:
    if not block:
        return {
            "evidenceId": evidence_id,
            "type": "",
            "usableFor": [],
            "traceStatus": "missing",
        }
    return {
        "evidenceId": evidence_id,
        "type": str(block.get("type") or ""),
        "usableFor": [str(item) for item in as_list(block.get("usableFor"))],
        "traceStatus": "found",
    }


def signal_classification_risks(signal: dict[str, Any]) -> list[str]:
    risks = signal.get("classificationRisk")
    if isinstance(risks, bool):
        return ["classificationRisk"] if risks else []
    if isinstance(risks, list):
        return [str(item) for item in risks if str(item).strip()]
    if risks:
        return [str(risks)]
    return []


def card_quality_status(
    signal: dict[str, Any],
    *,
    demand_quality_ok: bool,
    missing_refs: list[str],
) -> tuple[str, list[str]]:
    warnings: list[str] = []
    strength = str(signal.get("strength") or "unknown")
    if missing_refs:
        warnings.append("evidenceTraceFailed")
    if not demand_quality_ok:
        warnings.append("qualityEvalFailed")
    if strength in {"weak", "hypothesis", "unknown"}:
        warnings.append("unverifiedSignal")
    warnings.extend(signal_classification_risks(signal))

    if missing_refs or not demand_quality_ok:
        return ("unverified" if strength in {"weak", "hypothesis", "unknown"} else "needs_review"), ordered_unique(warnings)
    if strength in {"weak", "hypothesis", "unknown"}:
        return "unverified", ordered_unique(warnings)
    return "verified", ordered_unique(warnings)


def quality_status_for_strength(strength: str, *, quality_ok: bool, missing_refs: list[str]) -> str:
    normalized = str(strength or "unknown")
    if normalized in {"weak", "hypothesis", "unknown"}:
        return "unverified"
    if quality_ok and not missing_refs:
        return "verified"
    return "needs_review"


def ordered_unique(items: list[str]) -> list[str]:
    seen: set[str] = set()
    result: list[str] = []
    for item in items:
        if item in seen:
            continue
        seen.add(item)
        result.append(item)
    return result


def build_cards_from_demand(
    demand_output: dict[str, Any],
    evidence_pack: dict[str, Any],
    *,
    artifact_root: Path,
    quality_ok: bool,
) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    index = evidence_index(evidence_pack)
    missing_all: list[str] = []
    resolved_count = 0
    total_refs = 0
    cards: list[dict[str, Any]] = []

    signals = demand_output.get("demandSignals") if isinstance(demand_output.get("demandSignals"), list) else []
    for index_no, signal in enumerate(signals, start=1):
        if not isinstance(signal, dict):
            continue
        signal_id = str(signal.get("signalId") or f"signal_{index_no:03d}")
        evidence_ids = [str(item) for item in as_list(signal.get("supportingEvidenceIds")) if str(item).strip()]
        total_refs += len(evidence_ids)
        missing_refs = [evidence_id for evidence_id in evidence_ids if evidence_id not in index]
        missing_all.extend(missing_refs)
        resolved_count += len(evidence_ids) - len(missing_refs)

        badges = [badge_for_block(evidence_id, index.get(evidence_id)) for evidence_id in evidence_ids]
        quotes = []
        voices = []
        for evidence_id in evidence_ids:
            block = index.get(evidence_id)
            if not block:
                continue
            quote = evidence_quote(block)
            if not quote:
                continue
            quotes.append(
                {
                    "evidenceId": evidence_id,
                    "quote": truncate_text(quote, 86),
                    "sourceType": str(block.get("type") or ""),
                }
            )
            voices.append(
                {
                    "quote": truncate_text(quote, 92),
                    "evidenceId": evidence_id,
                    "sourceLabel": evidence_source_label(block),
                }
            )
            if len(quotes) >= 3:
                break

        quality_status, warnings = card_quality_status(signal, demand_quality_ok=quality_ok, missing_refs=missing_refs)
        display_copy = display_copy_for_signal(signal, quality_ok and not missing_refs)
        card = {
            "cardId": f"demand_card_{index_no:03d}",
            "analysisType": "demand",
            "sourceSignalId": signal_id,
            "headline": display_copy["headline"],
            "subheadline": subheadline_for_signal(signal),
            "displayCopy": display_copy,
            "customer": str(signal.get("customer") or ""),
            "scenario": str(signal.get("scenario") or ""),
            "painOrJob": str(signal.get("painOrJob") or ""),
            "desiredOutcome": str(signal.get("desiredOutcome") or ""),
            "objections": [str(item) for item in as_list(signal.get("objections"))],
            "signalStrength": str(signal.get("strength") or "unknown"),
            "confidence": str(signal.get("confidence") or "low"),
            "qualityStatus": quality_status,
            "supportingEvidenceIds": evidence_ids,
            "evidenceBadges": badges,
            "evidenceQuotes": quotes,
            "voiceOfCustomer": voices,
            "missingEvidence": [str(item) for item in as_list(signal.get("missingEvidence"))],
            "guardrailWarnings": warnings,
            "sourceArtifactRefs": {
                "reasoningRef": rel(artifact_root / STAGE_FILES["demand"], artifact_root),
                "evidencePackRef": rel(artifact_root / "evidence/evidence_pack.json", artifact_root),
            },
        }
        cards.append(card)

    trace = {
        "totalEvidenceRefs": total_refs,
        "resolvedEvidenceRefs": resolved_count,
        "missingEvidenceIds": ordered_unique(missing_all),
    }
    return cards, trace


def build_cards_from_trend(
    trend_output: dict[str, Any],
    evidence_pack: dict[str, Any],
    *,
    artifact_root: Path,
    quality_ok: bool,
) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    index = evidence_index(evidence_pack)
    missing_all: list[str] = []
    resolved_count = 0
    total_refs = 0
    cards: list[dict[str, Any]] = []

    signals = trend_output.get("trendSignals") if isinstance(trend_output.get("trendSignals"), list) else []
    for index_no, signal in enumerate(signals, start=1):
        if not isinstance(signal, dict):
            continue
        signal_id = str(signal.get("signalId") or f"trend_{index_no:03d}")
        evidence_ids = [str(item) for item in as_list(signal.get("supportingEvidenceIds")) if str(item).strip()]
        total_refs += len(evidence_ids)
        missing_refs = [evidence_id for evidence_id in evidence_ids if evidence_id not in index]
        missing_all.extend(missing_refs)
        resolved_count += len(evidence_ids) - len(missing_refs)

        badges = [badge_for_block(evidence_id, index.get(evidence_id)) for evidence_id in evidence_ids]
        snippets = []
        for evidence_id in evidence_ids:
            block = index.get(evidence_id)
            if not block:
                continue
            snippet = trend_evidence_snippet(block)
            if not snippet:
                continue
            snippets.append(
                {
                    "evidenceId": evidence_id,
                    "snippet": truncate_text(snippet, 120),
                    "sourceLabel": first_non_empty(block.get("subType"), block.get("type"), "趋势证据"),
                }
            )
            if len(snippets) >= 3:
                break

        warnings: list[str] = []
        if missing_refs:
            warnings.append("evidenceTraceFailed")
        if not quality_ok:
            warnings.append("qualityEvalFailed")
        risks = signal.get("classificationRisk")
        if isinstance(risks, list):
            warnings.extend(str(item) for item in risks)
        elif risks:
            warnings.append(str(risks))
        quality_status = quality_status_for_strength(str(signal.get("strength") or "unknown"), quality_ok=quality_ok, missing_refs=missing_refs)
        display_copy = display_copy_for_trend(signal, quality_ok and not missing_refs)
        card = {
            "cardId": f"trend_card_{index_no:03d}",
            "analysisType": "trend",
            "sourceSignalId": signal_id,
            "headline": display_copy["headline"],
            "subheadline": display_copy["summary"],
            "displayCopy": display_copy,
            "trendDisplay": {
                "trendName": str(signal.get("trendName") or ""),
                "trendType": str(signal.get("trendType") or ""),
                "businessMeaning": str(signal.get("businessMeaning") or ""),
                "trendDirection": str(signal.get("trendDirection") or ""),
                "lifecycle": str(signal.get("lifecycle") or ""),
                "whyThisIsTrend": str(signal.get("whyThisIsTrend") or ""),
                "whyThisIsNotDemand": str(signal.get("whyThisIsNotDemand") or ""),
            },
            "signalStrength": str(signal.get("strength") or "unknown"),
            "confidence": str(signal.get("confidence") or "low"),
            "qualityStatus": quality_status,
            "supportingEvidenceIds": evidence_ids,
            "counterEvidenceIds": [str(item) for item in as_list(signal.get("counterEvidenceIds"))],
            "evidenceBadges": badges,
            "trendEvidence": snippets,
            "missingEvidence": [str(item) for item in as_list(signal.get("missingEvidence"))],
            "guardrailWarnings": ordered_unique(warnings),
            "sourceArtifactRefs": {
                "reasoningRef": rel(artifact_root / STAGE_FILES["trend"], artifact_root),
                "evidencePackRef": rel(artifact_root / "evidence/evidence_pack.json", artifact_root),
            },
        }
        cards.append(card)

    trace = {
        "totalEvidenceRefs": total_refs,
        "resolvedEvidenceRefs": resolved_count,
        "missingEvidenceIds": ordered_unique(missing_all),
    }
    return cards, trace


def build_cards_from_visual(
    visual_output: dict[str, Any],
    evidence_pack: dict[str, Any],
    *,
    artifact_root: Path,
    quality_ok: bool,
) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    index = evidence_index(evidence_pack)
    missing_all: list[str] = []
    resolved_count = 0
    total_refs = 0
    cards: list[dict[str, Any]] = []
    hypotheses = {
        str(item.get("hypothesisId")): item
        for item in as_list(visual_output.get("visualDemandHypotheses"))
        if isinstance(item, dict) and item.get("hypothesisId")
    }

    promises = visual_output.get("visualPromises") if isinstance(visual_output.get("visualPromises"), list) else []
    for index_no, promise in enumerate(promises, start=1):
        if not isinstance(promise, dict):
            continue
        promise_id = str(promise.get("promiseId") or f"visual_{index_no:03d}")
        evidence_ids = [str(item) for item in as_list(promise.get("supportingEvidenceIds")) if str(item).strip()]
        total_refs += len(evidence_ids)
        missing_refs = [evidence_id for evidence_id in evidence_ids if evidence_id not in index]
        missing_all.extend(missing_refs)
        resolved_count += len(evidence_ids) - len(missing_refs)

        badges = [badge_for_block(evidence_id, index.get(evidence_id)) for evidence_id in evidence_ids]
        media_assets = visual_media_assets_from_promise(promise, evidence_ids, index)
        snippets = []
        for evidence_id in evidence_ids:
            block = index.get(evidence_id)
            if not block:
                continue
            snippet = generic_evidence_snippet(block)
            if not snippet:
                continue
            snippets.append(
                {
                    "evidenceId": evidence_id,
                    "snippet": truncate_text(snippet, 120),
                    "sourceLabel": first_non_empty(block.get("subType"), block.get("type"), "视觉证据"),
                }
            )
            if len(snippets) >= 3:
                break

        related_hypotheses = [
            hypothesis
            for hypothesis in hypotheses.values()
            if promise_id in [str(item) for item in as_list(hypothesis.get("relatedPromiseIds"))]
        ]
        required_demand_evidence: list[str] = []
        hypothesis_text = ""
        for hypothesis in related_hypotheses:
            required_demand_evidence.extend(str(item) for item in as_list(hypothesis.get("requiredDemandEvidence")))
            hypothesis_text = hypothesis_text or str(hypothesis.get("hypothesis") or "")

        warnings: list[str] = []
        if missing_refs:
            warnings.append("evidenceTraceFailed")
        if not quality_ok:
            warnings.append("qualityEvalFailed")
        warnings.extend(signal_classification_risks(promise))
        quality_status = quality_status_for_strength("medium", quality_ok=quality_ok, missing_refs=missing_refs)
        display_copy = display_copy_for_visual(promise, quality_ok and not missing_refs)
        card = {
            "cardId": f"visual_card_{index_no:03d}",
            "analysisType": "visual",
            "sourceSignalId": promise_id,
            "headline": display_copy["headline"],
            "subheadline": display_copy["summary"],
            "displayCopy": display_copy,
            "visualDisplay": {
                "promise": str(promise.get("promise") or ""),
                "businessMeaning": str(promise.get("businessMeaning") or ""),
                "visualElements": [str(item) for item in as_list(promise.get("visualElements"))],
                "proofPattern": str(promise.get("proofPattern") or ""),
                "whyThisIsVisualPromise": str(promise.get("whyThisIsVisualPromise") or ""),
                "whyThisIsNotDemand": str(promise.get("whyThisIsNotDemand") or ""),
                "hypothesis": hypothesis_text,
                "requiredDemandEvidence": ordered_unique(required_demand_evidence),
            },
            "signalStrength": "medium",
            "confidence": str(promise.get("confidence") or "low"),
            "qualityStatus": quality_status,
            "supportingEvidenceIds": evidence_ids,
            "counterEvidenceIds": [str(item) for item in as_list(promise.get("counterEvidenceIds"))],
            "evidenceBadges": badges,
            "visualEvidence": snippets,
            "mediaAssets": media_assets,
            "missingEvidence": [str(item) for item in as_list(promise.get("missingEvidence"))],
            "proofGaps": [str(item) for item in as_list(promise.get("proofGapIds"))],
            "guardrailWarnings": ordered_unique(warnings),
            "sourceArtifactRefs": {
                "reasoningRef": rel(artifact_root / STAGE_FILES["visual"], artifact_root),
                "evidencePackRef": rel(artifact_root / "evidence/evidence_pack.json", artifact_root),
            },
        }
        cards.append(card)

    trace = {
        "totalEvidenceRefs": total_refs,
        "resolvedEvidenceRefs": resolved_count,
        "missingEvidenceIds": ordered_unique(missing_all),
    }
    return cards, trace


def build_cards_from_shelf(
    shelf_output: dict[str, Any],
    evidence_pack: dict[str, Any],
    *,
    artifact_root: Path,
    quality_ok: bool,
) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    index = evidence_index(evidence_pack)
    missing_all: list[str] = []
    resolved_count = 0
    total_refs = 0
    cards: list[dict[str, Any]] = []

    signals = shelf_output.get("shelfFitSignals") if isinstance(shelf_output.get("shelfFitSignals"), list) else []
    for index_no, signal in enumerate(signals, start=1):
        if not isinstance(signal, dict):
            continue
        signal_id = str(signal.get("signalId") or f"shelf_{index_no:03d}")
        comp = signal.get("competitiveDifferentiation") if isinstance(signal.get("competitiveDifferentiation"), dict) else {}
        evidence_ids = [str(item) for item in as_list(signal.get("supportingEvidenceIds")) if str(item).strip()]
        competitor_ids = [str(item) for item in as_list(comp.get("supportingCompetitorEvidenceIds")) if str(item).strip()]
        all_refs = ordered_unique(evidence_ids + competitor_ids)
        total_refs += len(all_refs)
        missing_refs = [evidence_id for evidence_id in all_refs if evidence_id not in index]
        missing_all.extend(missing_refs)
        resolved_count += len(all_refs) - len(missing_refs)

        badges = [badge_for_block(evidence_id, index.get(evidence_id)) for evidence_id in all_refs]
        snippets = []
        for evidence_id in all_refs:
            block = index.get(evidence_id)
            if not block:
                continue
            snippet = generic_evidence_snippet(block)
            if not snippet:
                continue
            snippets.append(
                {
                    "evidenceId": evidence_id,
                    "snippet": truncate_text(snippet, 120),
                    "sourceLabel": first_non_empty(block.get("subType"), block.get("type"), "货架证据"),
                }
            )
            if len(snippets) >= 3:
                break

        warnings: list[str] = []
        if missing_refs:
            warnings.append("evidenceTraceFailed")
        if not quality_ok:
            warnings.append("qualityEvalFailed")
        warnings.extend(signal_classification_risks(signal))
        signal_strength = str(signal.get("competitorShelfFit") or "unknown")
        quality_status = quality_status_for_strength(signal_strength, quality_ok=quality_ok, missing_refs=missing_refs)
        display_copy = display_copy_for_shelf(signal, quality_ok and not missing_refs)
        card = {
            "cardId": f"shelf_card_{index_no:03d}",
            "analysisType": "shelf",
            "sourceSignalId": signal_id,
            "headline": display_copy["headline"],
            "subheadline": display_copy["summary"],
            "displayCopy": display_copy,
            "shelfDisplay": {
                "opportunityDirectionRef": str(signal.get("opportunityDirectionRef") or ""),
                "businessMeaning": str(signal.get("businessMeaning") or ""),
                "competitorShelfFit": str(signal.get("competitorShelfFit") or "unknown"),
                "ownShelfFit": str(signal.get("ownShelfFit") or "unknown"),
                "priceBandFit": str(signal.get("priceBandFit") or "unknown"),
                "skuFit": str(signal.get("skuFit") or "unknown"),
                "mainImageProof": str(signal.get("mainImageProof") or "unknown"),
                "reviewProof": str(signal.get("reviewProof") or "unknown"),
                "linkStructureFit": str(signal.get("linkStructureFit") or "unknown"),
                "ownMarketPerformance": signal.get("ownMarketPerformance") if isinstance(signal.get("ownMarketPerformance"), dict) else {},
                "competitorComparison": signal.get("competitorComparison") if isinstance(signal.get("competitorComparison"), dict) else {},
                "competitiveDifferentiation": comp,
            },
            "signalStrength": signal_strength,
            "confidence": "medium",
            "qualityStatus": quality_status,
            "supportingEvidenceIds": all_refs,
            "counterEvidenceIds": [str(item) for item in as_list(signal.get("counterEvidenceIds"))],
            "evidenceBadges": badges,
            "shelfEvidence": snippets,
            "enterpriseGap": [str(item) for item in as_list(signal.get("enterpriseGap"))],
            "shelfGaps": [str(item) for item in as_list(signal.get("shelfGaps"))],
            "recommendedFixes": [str(item) for item in as_list(signal.get("recommendedFixes"))],
            "guardrailWarnings": ordered_unique(warnings),
            "sourceArtifactRefs": {
                "reasoningRef": rel(artifact_root / STAGE_FILES["shelf"], artifact_root),
                "evidencePackRef": rel(artifact_root / "evidence/evidence_pack.json", artifact_root),
            },
        }
        cards.append(card)

    trace = {
        "totalEvidenceRefs": total_refs,
        "resolvedEvidenceRefs": resolved_count,
        "missingEvidenceIds": ordered_unique(missing_all),
    }
    return cards, trace


def evaluate_cards(data: dict[str, Any], source_quality_ok: bool) -> dict[str, Any]:
    cards = data.get("cards") if isinstance(data.get("cards"), list) else []
    analysis_type = data.get("analysisType")
    keys = collect_keys(data)
    forbidden = sorted(keys & FORBIDDEN_SCORE_KEYS)
    headline_ok = all(text_len(card.get("headline")) <= 28 for card in cards if isinstance(card, dict))
    subheadline_ok = all(text_len(card.get("subheadline")) <= 60 for card in cards if isinstance(card, dict))
    if analysis_type == "trend":
        readable = bool(cards) and all(
            isinstance(card, dict)
            and isinstance(card.get("trendDisplay"), dict)
            and str(card.get("headline") or "").strip()
            and str(card["trendDisplay"].get("trendName") or "").strip()
            and str(card["trendDisplay"].get("businessMeaning") or "").strip()
            for card in cards
        )
    elif analysis_type == "visual":
        readable = bool(cards) and all(
            isinstance(card, dict)
            and isinstance(card.get("visualDisplay"), dict)
            and str(card.get("headline") or "").strip()
            and str(card["visualDisplay"].get("promise") or "").strip()
            and str(card["visualDisplay"].get("businessMeaning") or "").strip()
            for card in cards
        )
    elif analysis_type == "shelf":
        readable = bool(cards) and all(
            isinstance(card, dict)
            and isinstance(card.get("shelfDisplay"), dict)
            and str(card.get("headline") or "").strip()
            and str(card["shelfDisplay"].get("opportunityDirectionRef") or "").strip()
            and isinstance(card["shelfDisplay"].get("competitiveDifferentiation"), dict)
            for card in cards
        )
    else:
        readable = bool(cards) and all(
            isinstance(card, dict)
            and all(str(card.get(field) or "").strip() for field in ("headline", "customer", "scenario", "painOrJob", "desiredOutcome"))
            for card in cards
        )
    trace = data.get("evidenceTrace") if isinstance(data.get("evidenceTrace"), dict) else {}
    refs_valid = not trace.get("missingEvidenceIds")
    quotes_grounded = all(
        isinstance(card, dict)
        and all(
            (quote.get("evidenceId") or quote.get("sourceEvidenceId")) in card.get("supportingEvidenceIds", [])
            for quote in (
                as_list(card.get("evidenceQuotes"))
                + as_list(card.get("trendEvidence"))
                + as_list(card.get("visualEvidence"))
                + as_list(card.get("shelfEvidence"))
                + as_list(card.get("mediaAssets"))
            )
            if isinstance(quote, dict)
        )
        for card in cards
    )
    unverified_labeled = all(
        not isinstance(card, dict)
        or card.get("signalStrength") not in {"weak", "hypothesis", "unknown"}
        or card.get("qualityStatus") == "unverified"
        for card in cards
    )
    checks = {
        "cardsReadable": readable,
        "headlineLengthPass": headline_ok,
        "subheadlineLengthPass": subheadline_ok,
        "evidenceRefsValid": refs_valid,
        "evidenceQuotesGrounded": quotes_grounded,
        "unverifiedSignalsLabeled": unverified_labeled,
        "noOpportunityScore": not forbidden,
    }
    issues = [key for key, value in checks.items() if not value]
    if forbidden:
        issues.append(f"forbidden scoring keys present: {forbidden}")
    if not source_quality_ok:
        issues.append("source reasoning qualityEval did not pass")
    score = sum(
        weight
        for key, weight in {
            "cardsReadable": 20,
            "headlineLengthPass": 10,
            "subheadlineLengthPass": 10,
            "evidenceRefsValid": 25,
            "evidenceQuotesGrounded": 15,
            "unverifiedSignalsLabeled": 10,
            "noOpportunityScore": 10,
        }.items()
        if checks[key]
    )
    return {
        "overallPass": not issues and source_quality_ok,
        "score": score,
        "checks": checks,
        "issues": issues,
    }


def build_analysis_signal_cards(
    *,
    artifact_root: Path,
    stage: str = "auto",
    style: str = "xiaohongshu",
    strict: bool = False,
    locale: str = DEFAULT_LOCALE,
) -> dict[str, Any]:
    resolved_locale, labels = load_locale(locale)
    stage, discovery_issues = detect_stage(artifact_root, stage)
    preflight, reasoning_output, evidence_pack, resolved_pack = preflight_inputs(
        artifact_root,
        stage=stage,
        strict=strict,
    )
    preflight["issues"] = discovery_issues + preflight["issues"]
    if discovery_issues and preflight["status"] == "passed":
        preflight["status"] = "warning"

    if strict and preflight["status"] != "passed":
        for issue in preflight["issues"]:
            print(f"ISSUE: {issue}")
        raise SystemExit(1)

    source_quality_ok = False
    cards: list[dict[str, Any]] = []
    evidence_trace = {"totalEvidenceRefs": 0, "resolvedEvidenceRefs": 0, "missingEvidenceIds": []}
    if stage == "demand" and reasoning_output and evidence_pack:
        quality_eval = reasoning_output.get("qualityEval") if isinstance(reasoning_output.get("qualityEval"), dict) else {}
        source_quality_ok = quality_eval.get("overallPass") is True
        cards, evidence_trace = build_cards_from_demand(
            reasoning_output,
            evidence_pack,
            artifact_root=artifact_root,
            quality_ok=source_quality_ok,
        )
        if evidence_trace["missingEvidenceIds"] and preflight["status"] == "passed":
            preflight["status"] = "warning"
            preflight["issues"].append(
                f"evidence trace failed for ids: {', '.join(evidence_trace['missingEvidenceIds'])}"
            )
        if not source_quality_ok and preflight["status"] == "passed":
            preflight["status"] = "warning"
            preflight["issues"].append("source demand qualityEval.overallPass is not true")

    if stage == "trend" and reasoning_output and evidence_pack:
        quality_eval = reasoning_output.get("qualityEval") if isinstance(reasoning_output.get("qualityEval"), dict) else {}
        source_quality_ok = quality_eval.get("overallPass") is True
        cards, evidence_trace = build_cards_from_trend(
            reasoning_output,
            evidence_pack,
            artifact_root=artifact_root,
            quality_ok=source_quality_ok,
        )
        if evidence_trace["missingEvidenceIds"] and preflight["status"] == "passed":
            preflight["status"] = "warning"
            preflight["issues"].append(
                f"evidence trace failed for ids: {', '.join(evidence_trace['missingEvidenceIds'])}"
            )
        if not source_quality_ok and preflight["status"] == "passed":
            preflight["status"] = "warning"
            preflight["issues"].append("source trend qualityEval.overallPass is not true")

    if stage == "visual" and reasoning_output and evidence_pack:
        quality_eval = reasoning_output.get("qualityEval") if isinstance(reasoning_output.get("qualityEval"), dict) else {}
        source_quality_ok = quality_eval.get("overallPass") is True
        cards, evidence_trace = build_cards_from_visual(
            reasoning_output,
            evidence_pack,
            artifact_root=artifact_root,
            quality_ok=source_quality_ok,
        )
        if evidence_trace["missingEvidenceIds"] and preflight["status"] == "passed":
            preflight["status"] = "warning"
            preflight["issues"].append(
                f"evidence trace failed for ids: {', '.join(evidence_trace['missingEvidenceIds'])}"
            )
        if not source_quality_ok and preflight["status"] == "passed":
            preflight["status"] = "warning"
            preflight["issues"].append("source visual qualityEval.overallPass is not true")

    if stage == "shelf" and reasoning_output and evidence_pack:
        quality_eval = reasoning_output.get("qualityEval") if isinstance(reasoning_output.get("qualityEval"), dict) else {}
        source_quality_ok = quality_eval.get("overallPass") is True
        cards, evidence_trace = build_cards_from_shelf(
            reasoning_output,
            evidence_pack,
            artifact_root=artifact_root,
            quality_ok=source_quality_ok,
        )
        if evidence_trace["missingEvidenceIds"] and preflight["status"] == "passed":
            preflight["status"] = "warning"
            preflight["issues"].append(
                f"evidence trace failed for ids: {', '.join(evidence_trace['missingEvidenceIds'])}"
            )
        if not source_quality_ok and preflight["status"] == "passed":
            preflight["status"] = "warning"
            preflight["issues"].append("source shelf qualityEval.overallPass is not true")

    output = {
        "taskId": (reasoning_output or {}).get("taskId") or artifact_root.name,
        "skillName": "analysis-card-visualization",
        "createdAt": now_iso(),
        "inputRefs": {
            "artifactRoot": str(artifact_root),
            "reasoningRef": STAGE_FILES.get(stage or "demand", STAGE_FILES["demand"]),
            "evidencePackRef": "evidence/evidence_pack.json",
            "resolvedParameterPackRef": "strategy/resolved_parameter_pack.json",
        },
        "preflight": preflight,
        "analysisType": stage or "unknown",
        "styleProfile": {
            "style": style,
            "cardRatio": "4:5" if style == "xiaohongshu" else "auto",
            "renderingMode": "html",
            "locale": resolved_locale,
        },
        "displayLabels": labels,
        "cards": cards,
        "evidenceTrace": evidence_trace,
        "strategyContext": {
            "resolvedPackId": (resolved_pack or {}).get("resolvedPackId"),
            "activeGates": (resolved_pack or {}).get("activeGates", []),
        },
    }
    output["qualityEval"] = evaluate_cards(output, source_quality_ok)

    output_dir = artifact_root / "visualization"
    output_dir.mkdir(parents=True, exist_ok=True)
    cards_path = output_dir / "analysis_signal_cards.json"
    html_path = output_dir / "analysis_signal_cards.html"
    report_path = output_dir / "analysis_signal_cards_report.md"
    write_json(cards_path, output)
    html_path.write_text(render_html(output, cards_path), encoding="utf-8")
    report_path.write_text(render_report(output, cards_path, html_path), encoding="utf-8")
    return output


def escape(value: Any) -> str:
    return html.escape(str(value or ""), quote=True)


def status_label(status: str) -> str:
    return {
        "verified": "已验证",
        "needs_review": "需复核",
        "unverified": "待验证",
    }.get(status, status)


def labels_for(data: dict[str, Any]) -> dict[str, str]:
    labels = data.get("displayLabels")
    if not isinstance(labels, dict):
        return {}
    return {str(key): str(value) for key, value in labels.items()}


def label(labels: dict[str, str], key: str, fallback: str) -> str:
    return labels.get(key) or fallback


def localized_status_label(status: str, labels: dict[str, str]) -> str:
    return {
        "verified": label(labels, "verified", "已验证"),
        "needs_review": label(labels, "needsReview", "需复核"),
        "unverified": label(labels, "unverified", "待验证"),
    }.get(status, status)


def localized_value(value: Any, labels: dict[str, str], prefix: str) -> str:
    text = str(value or "").strip()
    return label(labels, f"{prefix}.{text}", text) if text else ""


def render_badges(items: list[Any]) -> str:
    if not items:
        return '<span class="badge muted">无证据引用</span>'
    badges = []
    for item in items[:8]:
        if not isinstance(item, dict):
            continue
        state = "missing" if item.get("traceStatus") == "missing" else "found"
        label = f"{item.get('evidenceId')} · {item.get('type') or 'unknown'}"
        badges.append(f'<span class="badge {state}">{escape(label)}</span>')
    return "".join(badges)


def render_quotes(items: list[Any]) -> str:
    if not items:
        return '<div class="empty">无可回溯摘录，需复核证据链。</div>'
    rows = []
    for item in items:
        if not isinstance(item, dict):
            continue
        rows.append(
            "".join(
                [
                    '<figure class="quote">',
                    f'<blockquote>{escape(item.get("quote"))}</blockquote>',
                    f'<figcaption>{escape(item.get("evidenceId"))} · {escape(item.get("sourceType"))}</figcaption>',
                    "</figure>",
                ]
            )
        )
    return "".join(rows)


def render_voice(items: list[Any], labels: dict[str, str]) -> str:
    if not items:
        return f'<div class="empty">{escape(label(labels, "noVoice", "暂无可回溯原声，需复核证据链。"))}</div>'
    rows = []
    for item in items[:3]:
        if not isinstance(item, dict):
            continue
        rows.append(
            "".join(
                [
                    '<figure class="voice">',
                    f'<blockquote>{escape(item.get("quote"))}</blockquote>',
                    f'<figcaption>{escape(item.get("sourceLabel") or "用户原声")}</figcaption>',
                    "</figure>",
                ]
            )
        )
    return "".join(rows)


def render_trend_evidence(items: list[Any], labels: dict[str, str]) -> str:
    if not items:
        return f'<div class="empty">{escape(label(labels, "noTrendEvidence", "暂无可回溯趋势证据片段，需复核证据链。"))}</div>'
    rows = []
    for item in items[:3]:
        if not isinstance(item, dict):
            continue
        rows.append(
            "".join(
                [
                    '<figure class="voice">',
                    f'<blockquote>{escape(item.get("snippet"))}</blockquote>',
                    f'<figcaption>{escape(localized_value(item.get("sourceLabel"), labels, "trendEvidenceSource") or "趋势证据")}</figcaption>',
                    "</figure>",
                ]
            )
        )
    return "".join(rows)


def render_signal_evidence(items: list[Any], labels: dict[str, str], *, empty_key: str, empty_fallback: str, source_prefix: str, source_fallback: str) -> str:
    if not items:
        return f'<div class="empty">{escape(label(labels, empty_key, empty_fallback))}</div>'
    rows = []
    for item in items[:3]:
        if not isinstance(item, dict):
            continue
        rows.append(
            "".join(
                [
                    '<figure class="voice">',
                    f'<blockquote>{escape(item.get("snippet"))}</blockquote>',
                    f'<figcaption>{escape(localized_value(item.get("sourceLabel"), labels, source_prefix) or source_fallback)}</figcaption>',
                    "</figure>",
                ]
            )
        )
    return "".join(rows)


def render_visual_media_assets(items: list[Any], labels: dict[str, str]) -> str:
    if not items:
        return f'<div class="empty">{escape(label(labels, "imageUnavailable", "图片暂不可访问，证据 URL 已保留"))}</div>'
    rows = []
    for item in items[:3]:
        if not isinstance(item, dict):
            continue
        url = str(item.get("url") or "").strip()
        if not url:
            continue
        asset_label = label(labels, visual_asset_label_key(item.get("assetType")), "辅助视觉证据")
        caption = first_non_empty(item.get("caption"), asset_label)
        rows.append(
            "".join(
                [
                    '<figure class="media-asset">',
                    f'<img src="{escape(url)}" alt="{escape(caption)}" loading="lazy" referrerpolicy="no-referrer" />',
                    f'<figcaption><strong>{escape(asset_label)}</strong><span>{escape(caption)}</span></figcaption>',
                    f'<div class="image-fallback">{escape(label(labels, "imageUnavailable", "图片暂不可访问，证据 URL 已保留"))}</div>',
                    "</figure>",
                ]
            )
        )
    if not rows:
        return f'<div class="empty">{escape(label(labels, "imageUnavailable", "图片暂不可访问，证据 URL 已保留"))}</div>'
    return "".join(rows)


def render_list(items: list[Any], empty: str) -> str:
    if not items:
        return f'<div class="empty">{escape(empty)}</div>'
    return "<ul>" + "".join(f"<li>{escape(item)}</li>" for item in items) + "</ul>"


def render_card(card: dict[str, Any], index: int, labels: dict[str, str]) -> str:
    if card.get("analysisType") == "trend":
        return render_trend_card(card, index, labels)
    if card.get("analysisType") == "visual":
        return render_visual_card(card, index, labels)
    if card.get("analysisType") == "shelf":
        return render_shelf_card(card, index, labels)
    quality = str(card.get("qualityStatus") or "needs_review")
    warnings = as_list(card.get("guardrailWarnings"))
    display_copy = card.get("displayCopy") if isinstance(card.get("displayCopy"), dict) else {}
    warning_html = "".join(f'<span class="warn">{escape(item)}</span>' for item in warnings)
    evidence_ids = ", ".join(str(item) for item in as_list(card.get("supportingEvidenceIds")))
    return f"""
      <article class="insight-card {escape(quality)}" data-card-index="{index}" data-signal-id="{escape(card.get('sourceSignalId'))}">
        <div class="card-top">
          <span class="type-pill">{escape(label(labels, "coreFinding", "核心发现"))}</span>
          <span class="status-pill">{escape(localized_status_label(quality, labels))}</span>
        </div>
        <h2>{escape(display_copy.get('headline') or card.get('headline'))}</h2>
        <p class="subheadline">{escape(display_copy.get('summary') or card.get('subheadline'))}</p>
        <section class="readout">
          <div class="section-title">{escape(label(labels, "businessReadout", "业务解读"))}</div>
          <p>{escape(display_copy.get('insightExplanation'))}</p>
        </section>
        <section class="story">
          <div><label>{escape(label(labels, "who", "用户是谁"))}</label><p>{escape(card.get('customer'))}</p></div>
          <div><label>{escape(label(labels, "typicalScene", "典型场景"))}</label><p>{escape(card.get('scenario'))}</p></div>
          <div><label>{escape(label(labels, "realPain", "真实痛点"))}</label><p>{escape(card.get('painOrJob'))}</p></div>
          <div><label>{escape(label(labels, "desiredOutcome", "期待结果"))}</label><p>{escape(card.get('desiredOutcome'))}</p></div>
        </section>
        <section>
          <div class="section-title">{escape(label(labels, "voiceOfCustomer", "用户原声"))}</div>
          <div class="voices">{render_voice(as_list(card.get('voiceOfCustomer')), labels)}</div>
        </section>
        <section class="two-col">
          <div>
            <div class="section-title">{escape(label(labels, "purchaseObjections", "购买顾虑"))}</div>
            {render_list(as_list(card.get('objections')), label(labels, "noObjections", "暂无明确顾虑"))}
          </div>
          <div>
            <div class="section-title">{escape(label(labels, "missingEvidence", "待补证据"))}</div>
            {render_list(as_list(card.get('missingEvidence')), label(labels, "noMissingEvidence", "暂无额外待补证据"))}
          </div>
        </section>
        <details class="audit-details">
          <summary>{escape(label(labels, "traceDetails", "查看证据追溯"))}</summary>
          <div class="audit-body">
            <p><strong>{escape(label(labels, "sourceSignal", "来源信号"))}</strong> {escape(card.get('sourceSignalId'))}</p>
            <p><strong>{escape(label(labels, "supportingEvidence", "支持证据"))}</strong> {escape(evidence_ids)}</p>
            <div class="badge-row">{render_badges(as_list(card.get('evidenceBadges')))}</div>
            <div>{warning_html or f'<span class="ok">{escape(label(labels, "guardrail", "边界提醒"))}: OK</span>'}</div>
          </div>
        </details>
      </article>
    """


def render_visual_card(card: dict[str, Any], index: int, labels: dict[str, str]) -> str:
    quality = str(card.get("qualityStatus") or "needs_review")
    warnings = as_list(card.get("guardrailWarnings"))
    display_copy = card.get("displayCopy") if isinstance(card.get("displayCopy"), dict) else {}
    visual = card.get("visualDisplay") if isinstance(card.get("visualDisplay"), dict) else {}
    warning_html = "".join(f'<span class="warn">{escape(item)}</span>' for item in warnings)
    evidence_ids = ", ".join(str(item) for item in as_list(card.get("supportingEvidenceIds")))
    return f"""
      <article class="insight-card {escape(quality)}" data-card-index="{index}" data-signal-id="{escape(card.get('sourceSignalId'))}">
        <div class="card-top">
          <span class="type-pill">{escape(label(labels, "visualPromise", "视觉承诺"))}</span>
          <span class="status-pill">{escape(localized_status_label(quality, labels))}</span>
        </div>
        <h2>{escape(display_copy.get('headline') or visual.get('promise'))}</h2>
        <p class="subheadline">{escape(display_copy.get('summary'))}</p>
        <section class="readout">
          <div class="section-title">{escape(label(labels, "businessMeaning", "业务含义"))}</div>
          <p>{escape(display_copy.get('insightExplanation') or visual.get('businessMeaning'))}</p>
        </section>
        <section>
          <div class="section-title">{escape(label(labels, "visualEvidenceImages", "视觉证据图"))}</div>
          <div class="media-grid">{render_visual_media_assets(as_list(card.get('mediaAssets')), labels)}</div>
        </section>
        <section class="story">
          <div><label>{escape(label(labels, "whatSeen", "看见了什么"))}</label><p>{escape("、".join(str(item) for item in as_list(visual.get('visualElements'))))}</p></div>
          <div><label>{escape(label(labels, "proofPattern", "证明方式"))}</label><p>{escape(localized_value(visual.get('proofPattern'), labels, "proofPattern") or visual.get('proofPattern'))}</p></div>
          <div><label>{escape(label(labels, "visualHypothesis", "视觉假设"))}</label><p>{escape(visual.get('hypothesis'))}</p></div>
          <div><label>{escape(label(labels, "whyNotDemand", "为什么还不是需求"))}</label><p>{escape(visual.get('whyThisIsNotDemand'))}</p></div>
        </section>
        <section>
          <div class="section-title">{escape(label(labels, "visualEvidence", "视觉证据片段"))}</div>
          <div class="voices">{render_signal_evidence(as_list(card.get('visualEvidence')), labels, empty_key='noVisualEvidence', empty_fallback='暂无可回溯视觉证据片段，需复核证据链。', source_prefix='visualEvidenceSource', source_fallback='视觉证据')}</div>
        </section>
        <section class="two-col">
          <div>
            <div class="section-title">{escape(label(labels, "requiredDemandEvidence", "需要补的需求证据"))}</div>
            {render_list(as_list(visual.get('requiredDemandEvidence')), label(labels, "noMissingEvidence", "暂无额外待补证据"))}
          </div>
          <div>
            <div class="section-title">{escape(label(labels, "proofGap", "证明缺口"))}</div>
            {render_list(as_list(card.get('proofGaps')) + as_list(card.get('missingEvidence')), label(labels, "noMissingEvidence", "暂无额外待补证据"))}
          </div>
        </section>
        <details class="audit-details">
          <summary>{escape(label(labels, "traceDetails", "查看证据追溯"))}</summary>
          <div class="audit-body">
            <p><strong>{escape(label(labels, "sourceSignal", "来源信号"))}</strong> {escape(card.get('sourceSignalId'))}</p>
            <p><strong>{escape(label(labels, "supportingEvidence", "支持证据"))}</strong> {escape(evidence_ids)}</p>
            <div class="badge-row">{render_badges(as_list(card.get('evidenceBadges')))}</div>
            <div>{warning_html or f'<span class="ok">{escape(label(labels, "guardrail", "边界提醒"))}: OK</span>'}</div>
          </div>
        </details>
      </article>
    """


def render_shelf_card(card: dict[str, Any], index: int, labels: dict[str, str]) -> str:
    quality = str(card.get("qualityStatus") or "needs_review")
    warnings = as_list(card.get("guardrailWarnings"))
    display_copy = card.get("displayCopy") if isinstance(card.get("displayCopy"), dict) else {}
    shelf = card.get("shelfDisplay") if isinstance(card.get("shelfDisplay"), dict) else {}
    own_market = shelf.get("ownMarketPerformance") if isinstance(shelf.get("ownMarketPerformance"), dict) else {}
    competitor_comparison = shelf.get("competitorComparison") if isinstance(shelf.get("competitorComparison"), dict) else {}
    comp = shelf.get("competitiveDifferentiation") if isinstance(shelf.get("competitiveDifferentiation"), dict) else {}
    warning_html = "".join(f'<span class="warn">{escape(item)}</span>' for item in warnings)
    evidence_ids = ", ".join(str(item) for item in as_list(card.get("supportingEvidenceIds")))
    own_market_text = first_non_empty(
        own_market.get("businessMeaning"),
        "已发现自有品牌市场表现" if own_market.get("hasOwnMarketProof") is True else "暂无明确自有市场榜单证明",
    )
    competitor_brands = "、".join(str(item) for item in as_list(competitor_comparison.get("competitorBrands")) if str(item).strip())
    competitor_text = first_non_empty(
        competitor_brands,
        localized_value(shelf.get("competitorShelfFit"), labels, "fitLevel"),
    )
    return f"""
      <article class="insight-card {escape(quality)}" data-card-index="{index}" data-signal-id="{escape(card.get('sourceSignalId'))}">
        <div class="card-top">
          <span class="type-pill">{escape(label(labels, "shelfFitJudgment", "货架承接判断"))}</span>
          <span class="status-pill">{escape(localized_status_label(quality, labels))}</span>
        </div>
        <h2>{escape(display_copy.get('headline') or shelf.get('opportunityDirectionRef'))}</h2>
        <p class="subheadline">{escape(display_copy.get('summary'))}</p>
        <section class="readout">
          <div class="section-title">{escape(label(labels, "businessMeaning", "业务含义"))}</div>
          <p>{escape(display_copy.get('insightExplanation') or shelf.get('businessMeaning'))}</p>
        </section>
        <section class="story">
          <div><label>{escape(label(labels, "opportunityDirection", "承接方向"))}</label><p>{escape(shelf.get('opportunityDirectionRef'))}</p></div>
          <div><label>{escape(label(labels, "ownMarketPerformance", "自有市场表现"))}</label><p>{escape(own_market_text)}</p></div>
          <div><label>{escape(label(labels, "trueCompetitorComparison", "真实竞品对比"))}</label><p>{escape(competitor_text)}</p></div>
          <div><label>{escape(label(labels, "ownShelfFit", "我们能否承接"))}</label><p>{escape(localized_value(shelf.get('ownShelfFit'), labels, "fitLevel"))}</p></div>
          <div><label>{escape(label(labels, "parityRisk", "同质化风险"))}</label><p>{escape(localized_value(comp.get('parityRisk'), labels, "riskLevel"))}</p></div>
        </section>
        <section class="story">
          <div><label>{escape(label(labels, "priceBandSkuImageReviewLink", "价格带/SKU/主图/评价/链接"))}</label><p>{escape(" / ".join(localized_value(shelf.get(key), labels, "fitLevel") for key in ('priceBandFit', 'skuFit', 'mainImageProof', 'reviewProof', 'linkStructureFit')))}</p></div>
          <div><label>{escape(label(labels, "differentiationOpportunity", "差异化机会"))}</label><p>{escape("；".join(str(item) for item in as_list(comp.get('differentiationAngles'))))}</p></div>
          <div><label>{escape(label(labels, "competitorWeaknesses", "竞品弱点"))}</label><p>{escape("；".join(str(item) for item in as_list(comp.get('competitorWeaknesses'))))}</p></div>
          <div><label>{escape(label(labels, "requiredShelfChanges", "需要补的货架能力"))}</label><p>{escape("；".join(str(item) for item in as_list(comp.get('requiredShelfChanges'))))}</p></div>
        </section>
        <section>
          <div class="section-title">{escape(label(labels, "shelfEvidence", "货架证据片段"))}</div>
          <div class="voices">{render_signal_evidence(as_list(card.get('shelfEvidence')), labels, empty_key='noShelfEvidence', empty_fallback='暂无可回溯货架证据片段，需复核证据链。', source_prefix='shelfEvidenceSource', source_fallback='货架证据')}</div>
        </section>
        <section class="two-col">
          <div>
            <div class="section-title">{escape(label(labels, "enterpriseGap", "企业缺口"))}</div>
            {render_list(as_list(card.get('enterpriseGap')) + as_list(card.get('shelfGaps')), label(labels, "noMissingEvidence", "暂无额外待补证据"))}
          </div>
          <div>
            <div class="section-title">{escape(label(labels, "recommendedFixes", "修复建议"))}</div>
            {render_list(as_list(card.get('recommendedFixes')), label(labels, "noMissingEvidence", "暂无额外待补证据"))}
          </div>
        </section>
        <details class="audit-details">
          <summary>{escape(label(labels, "traceDetails", "查看证据追溯"))}</summary>
          <div class="audit-body">
            <p><strong>{escape(label(labels, "sourceSignal", "来源信号"))}</strong> {escape(card.get('sourceSignalId'))}</p>
            <p><strong>{escape(label(labels, "supportingEvidence", "支持证据"))}</strong> {escape(evidence_ids)}</p>
            <div class="badge-row">{render_badges(as_list(card.get('evidenceBadges')))}</div>
            <div>{warning_html or f'<span class="ok">{escape(label(labels, "guardrail", "边界提醒"))}: OK</span>'}</div>
          </div>
        </details>
      </article>
    """


def render_trend_card(card: dict[str, Any], index: int, labels: dict[str, str]) -> str:
    quality = str(card.get("qualityStatus") or "needs_review")
    warnings = as_list(card.get("guardrailWarnings"))
    display_copy = card.get("displayCopy") if isinstance(card.get("displayCopy"), dict) else {}
    trend = card.get("trendDisplay") if isinstance(card.get("trendDisplay"), dict) else {}
    warning_html = "".join(f'<span class="warn">{escape(item)}</span>' for item in warnings)
    evidence_ids = ", ".join(str(item) for item in as_list(card.get("supportingEvidenceIds")))
    counter_ids = ", ".join(str(item) for item in as_list(card.get("counterEvidenceIds")))
    return f"""
      <article class="insight-card {escape(quality)}" data-card-index="{index}" data-signal-id="{escape(card.get('sourceSignalId'))}">
        <div class="card-top">
          <span class="type-pill">{escape(label(labels, "coreTrend", "核心趋势"))}</span>
          <span class="status-pill">{escape(localized_status_label(quality, labels))}</span>
        </div>
        <h2>{escape(display_copy.get('headline') or trend.get('trendName'))}</h2>
        <p class="subheadline">{escape(display_copy.get('summary'))}</p>
        <section class="readout">
          <div class="section-title">{escape(label(labels, "businessMeaning", "业务含义"))}</div>
          <p>{escape(display_copy.get('insightExplanation') or trend.get('businessMeaning'))}</p>
        </section>
        <section class="story">
          <div><label>{escape(label(labels, "trendDirection", "变化方向"))}</label><p>{escape(localized_value(trend.get('trendDirection'), labels, "trendDirection"))}</p></div>
          <div><label>{escape(label(labels, "lifecycle", "生命周期"))}</label><p>{escape(localized_value(trend.get('lifecycle'), labels, "lifecycle"))}</p></div>
          <div><label>{escape(label(labels, "diffusionReason", "扩散依据"))}</label><p>{escape(trend.get('whyThisIsTrend'))}</p></div>
          <div><label>{escape(label(labels, "guardrail", "边界提醒"))}</label><p>{escape(trend.get('whyThisIsNotDemand'))}</p></div>
        </section>
        <section>
          <div class="section-title">{escape(label(labels, "trendEvidence", "趋势证据片段"))}</div>
          <div class="voices">{render_trend_evidence(as_list(card.get('trendEvidence')), labels)}</div>
        </section>
        <section class="two-col">
          <div>
            <div class="section-title">{escape(label(labels, "counterOrSaturation", "饱和/反证"))}</div>
            <div class="empty">{escape(counter_ids or label(labels, "noCounterEvidence", "暂无明确饱和或反证"))}</div>
          </div>
          <div>
            <div class="section-title">{escape(label(labels, "missingEvidence", "待补证据"))}</div>
            {render_list(as_list(card.get('missingEvidence')), label(labels, "noMissingEvidence", "暂无额外待补证据"))}
          </div>
        </section>
        <details class="audit-details">
          <summary>{escape(label(labels, "traceDetails", "查看证据追溯"))}</summary>
          <div class="audit-body">
            <p><strong>{escape(label(labels, "sourceSignal", "来源信号"))}</strong> {escape(card.get('sourceSignalId'))}</p>
            <p><strong>{escape(label(labels, "supportingEvidence", "支持证据"))}</strong> {escape(evidence_ids)}</p>
            <div class="badge-row">{render_badges(as_list(card.get('evidenceBadges')))}</div>
            <div>{warning_html or f'<span class="ok">{escape(label(labels, "guardrail", "边界提醒"))}: OK</span>'}</div>
          </div>
        </details>
      </article>
    """


def render_html(data: dict[str, Any], cards_path: Path) -> str:
    cards = data.get("cards") if isinstance(data.get("cards"), list) else []
    labels = labels_for(data)
    preflight = data.get("preflight") if isinstance(data.get("preflight"), dict) else {}
    quality = data.get("qualityEval") if isinstance(data.get("qualityEval"), dict) else {}
    trace = data.get("evidenceTrace") if isinstance(data.get("evidenceTrace"), dict) else {}
    issues = as_list(preflight.get("issues")) + as_list(quality.get("issues"))
    analysis_type = str(data.get("analysisType") or "demand")
    page_title_key = {
        "trend": "trendPageTitle",
        "visual": "visualPageTitle",
        "shelf": "shelfPageTitle",
    }.get(analysis_type, "pageTitle")
    page_subtitle_key = {
        "trend": "trendPageSubtitle",
        "visual": "visualPageSubtitle",
        "shelf": "shelfPageSubtitle",
    }.get(analysis_type, "pageSubtitle")
    page_title = label(labels, page_title_key, "洞察卡片")
    page_subtitle = label(labels, page_subtitle_key, "把已验证分析信号转成业务可读的卡片，保留证据追溯，不生成机会评分。")
    card_html = "\n".join(render_card(card, index + 1, labels) for index, card in enumerate(cards) if isinstance(card, dict))
    if not card_html:
        card_html = '<article class="insight-card unverified"><h2>暂无可展示卡片</h2><p class="subheadline">请先完成 demand-analysis 并通过 preflight。</p></article>'
    issue_html = "".join(f"<li>{escape(item)}</li>" for item in issues) or "<li>无阻断问题</li>"
    return f"""<!doctype html>
<html lang="zh-CN">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>{escape(page_title)} · {escape(data.get('taskId'))}</title>
  <style>
    :root {{
      color-scheme: light;
      --bg: #f7f2ef;
      --ink: #211d1b;
      --muted: #746962;
      --panel: #fffaf7;
      --line: rgba(72, 50, 37, .14);
      --red: #d93d59;
      --green: #23745b;
      --amber: #b26722;
      --blue: #315f85;
    }}
    * {{ box-sizing: border-box; }}
    body {{
      margin: 0;
      font-family: -apple-system, BlinkMacSystemFont, "SF Pro Display", "PingFang SC", "Microsoft YaHei", sans-serif;
      background:
        linear-gradient(180deg, rgba(217,61,89,.12), transparent 340px),
        var(--bg);
      color: var(--ink);
    }}
    .page {{ width: min(1180px, calc(100% - 28px)); margin: 0 auto; padding: 24px 0 48px; }}
    .summary {{
      border: 1px solid var(--line);
      background: rgba(255,250,247,.86);
      border-radius: 8px;
      padding: 18px;
      margin-bottom: 18px;
    }}
    .eyebrow {{ color: var(--red); font-size: 12px; font-weight: 800; text-transform: uppercase; letter-spacing: 0; }}
    h1 {{ font-size: 30px; line-height: 1.15; margin: 8px 0; letter-spacing: 0; }}
    .summary p {{ color: var(--muted); line-height: 1.7; margin: 0; }}
    .stats {{ display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)); gap: 10px; margin-top: 14px; }}
    .stat {{ background: #fff; border: 1px solid var(--line); border-radius: 8px; padding: 12px; }}
    .stat strong {{ display: block; font-size: 22px; }}
    .stat span {{ color: var(--muted); font-size: 12px; }}
    .cards {{ display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 18px; align-items: start; }}
    .insight-card {{
      display: flex;
      flex-direction: column;
      border: 1px solid var(--line);
      background: var(--panel);
      border-radius: 8px;
      padding: 18px;
      box-shadow: 0 20px 48px rgba(80, 46, 35, .12);
    }}
    .insight-card.unverified {{ border-color: rgba(217,61,89,.46); }}
    .insight-card.needs_review {{ border-color: rgba(178,103,34,.46); }}
    .card-top {{ display: flex; align-items: center; justify-content: space-between; gap: 8px; }}
    .type-pill, .status-pill, .badge, .warn, .ok {{
      display: inline-flex;
      max-width: 100%;
      border-radius: 999px;
      padding: 6px 9px;
      font-size: 12px;
      line-height: 1;
      white-space: nowrap;
    }}
    .type-pill {{ background: rgba(217,61,89,.12); color: var(--red); font-weight: 800; }}
    .status-pill {{ background: rgba(35,116,91,.1); color: var(--green); font-weight: 800; }}
    .unverified .status-pill {{ background: rgba(217,61,89,.12); color: var(--red); }}
    .needs_review .status-pill {{ background: rgba(178,103,34,.13); color: var(--amber); }}
    h2 {{ margin: 16px 0 8px; font-size: 24px; line-height: 1.2; letter-spacing: 0; overflow-wrap: anywhere; }}
    .subheadline {{ min-height: 44px; color: var(--muted); line-height: 1.55; margin: 0 0 12px; overflow-wrap: anywhere; }}
    section {{ margin-top: 12px; }}
    .readout {{ background: rgba(255,255,255,.72); border: 1px solid var(--line); border-radius: 8px; padding: 12px; }}
    .readout p {{ margin: 0; color: var(--ink); line-height: 1.58; overflow-wrap: anywhere; }}
    .story {{ display: grid; grid-template-columns: 1fr 1fr; gap: 8px; }}
    .story div, .two-col > div {{
      background: #fff;
      border: 1px solid var(--line);
      border-radius: 8px;
      padding: 10px;
      min-width: 0;
    }}
    label, .section-title {{ display: block; color: var(--red); font-size: 12px; font-weight: 800; margin-bottom: 5px; }}
    .story p {{ margin: 0; line-height: 1.45; font-size: 13px; overflow-wrap: anywhere; }}
    .badge-row {{ display: flex; flex-wrap: wrap; gap: 6px; }}
    .badge {{ background: #fff; border: 1px solid var(--line); color: var(--blue); }}
    .badge.missing {{ color: var(--red); border-color: rgba(217,61,89,.35); }}
    .badge.muted {{ color: var(--muted); }}
    .voices {{ display: grid; gap: 8px; margin-top: 8px; }}
    .voice {{ margin: 0; background: #fff; border: 1px solid var(--line); border-radius: 8px; padding: 10px; }}
    .media-grid {{ display: grid; grid-template-columns: 1.25fr 1fr; gap: 8px; margin-top: 8px; align-items: stretch; }}
    .media-asset {{ margin: 0; min-width: 0; background: #fff; border: 1px solid var(--line); border-radius: 8px; padding: 8px; }}
    .media-asset:first-child {{ grid-row: span 2; }}
    .media-asset img {{
      display: block;
      width: 100%;
      aspect-ratio: 0.8;
      object-fit: cover;
      border-radius: 6px;
      background: #f0e7e1;
      border: 1px solid rgba(72, 50, 37, .1);
    }}
    .media-asset figcaption {{ display: grid; gap: 3px; }}
    .media-asset figcaption strong {{ color: var(--red); font-size: 12px; }}
    .media-asset figcaption span {{ color: var(--muted); font-size: 12px; line-height: 1.35; overflow-wrap: anywhere; }}
    .image-fallback {{ margin-top: 6px; color: var(--muted); font-size: 11px; line-height: 1.35; }}
    blockquote {{ margin: 0; line-height: 1.45; font-size: 13px; overflow-wrap: anywhere; }}
    figcaption {{ margin-top: 6px; color: var(--muted); font-size: 12px; }}
    .two-col {{ display: grid; grid-template-columns: 1fr 1fr; gap: 8px; }}
    ul {{ margin: 0; padding-left: 18px; line-height: 1.45; font-size: 12px; }}
    .empty {{ color: var(--muted); font-size: 12px; line-height: 1.4; }}
    .audit-details {{ margin-top: 12px; padding-top: 10px; border-top: 1px solid var(--line); color: var(--muted); font-size: 12px; }}
    .audit-details summary {{ cursor: pointer; color: var(--blue); font-weight: 700; }}
    .audit-body {{ margin-top: 8px; }}
    .audit-body p {{ margin: 6px 0; overflow-wrap: anywhere; }}
    .warn {{ background: rgba(217,61,89,.1); color: var(--red); margin: 0 6px 6px 0; }}
    .ok {{ background: rgba(35,116,91,.1); color: var(--green); }}
    .refs {{ color: var(--muted); font-size: 11px; line-height: 1.4; overflow-wrap: anywhere; }}
    .audit {{ margin-top: 18px; border: 1px solid var(--line); background: rgba(255,250,247,.9); border-radius: 8px; padding: 16px; }}
    .audit h2 {{ font-size: 18px; margin: 0 0 10px; }}
    .audit li {{ color: var(--muted); line-height: 1.6; }}
    @media (max-width: 820px) {{
      .page {{ width: min(100% - 18px, 480px); padding-top: 12px; }}
      .stats {{ grid-template-columns: repeat(2, minmax(0, 1fr)); }}
      .cards {{ grid-template-columns: minmax(0, 1fr); }}
      .media-grid {{ grid-template-columns: 1fr; }}
      .media-asset:first-child {{ grid-row: auto; }}
      .story, .two-col {{ grid-template-columns: 1fr; }}
    }}
  </style>
</head>
<body>
  <main class="page">
    <section class="summary">
      <div class="eyebrow">Analysis Card Visualization</div>
      <h1>{escape(page_title)}</h1>
      <p>{escape(page_subtitle)}</p>
      <div class="stats">
        <div class="stat"><strong>{len(cards)}</strong><span>{escape(label(labels, 'cardCount', '卡片数'))}</span></div>
        <div class="stat"><strong>{escape(localized_status_label('verified' if quality.get('overallPass') else 'needs_review', labels))}</strong><span>{escape(label(labels, 'qualityStatus', '质量状态'))}</span></div>
        <div class="stat"><strong>{escape(trace.get('resolvedEvidenceRefs'))}/{escape(trace.get('totalEvidenceRefs'))}</strong><span>{escape(label(labels, 'traceCoverage', '证据回溯'))}</span></div>
      </div>
    </section>
    <section class="cards">
      {card_html}
    </section>
    <section class="audit">
      <h2>{escape(label(labels, 'auditSummary', '审计信息'))}</h2>
      <ul>{issue_html}</ul>
      <p class="refs">cards json: {escape(cards_path)}</p>
    </section>
  </main>
</body>
</html>
"""


def render_report(data: dict[str, Any], cards_path: Path, html_path: Path) -> str:
    cards = data.get("cards") if isinstance(data.get("cards"), list) else []
    preflight = data.get("preflight") if isinstance(data.get("preflight"), dict) else {}
    quality = data.get("qualityEval") if isinstance(data.get("qualityEval"), dict) else {}
    sample = []
    for card in cards[:5]:
        if isinstance(card, dict):
            sample.append(
                f"- `{card.get('cardId')}`｜{card.get('qualityStatus')}｜{card.get('headline')}｜signal `{card.get('sourceSignalId')}`"
            )
    if not sample:
        sample.append("- 无卡片")
    issues = [f"- {item}" for item in as_list(preflight.get("issues")) + as_list(quality.get("issues"))]
    if not issues:
        issues = ["- 无"]
    return "\n".join(
        [
            "# Analysis Signal Cards Report",
            "",
            "## Summary",
            "",
            f"- taskId: `{data.get('taskId')}`",
            f"- analysisType: `{data.get('analysisType')}`",
            f"- cards: `{len(cards)}`",
            f"- preflight: `{preflight.get('status')}`",
            f"- qualityPass: `{quality.get('overallPass')}`",
            "",
            "## Outputs",
            "",
            f"- cards: `{cards_path}`",
            f"- html: `{html_path}`",
            "",
            "## Sample Cards",
            "",
            *sample,
            "",
            "## Issues",
            "",
            *issues,
            "",
            "## Guardrail",
            "",
            "This artifact visualizes existing reasoning outputs only. It does not create opportunity scores, rankings, priorities, or final business decisions.",
            "",
        ]
    )


def main() -> int:
    parser = argparse.ArgumentParser(description="Build analysis signal cards from reasoning outputs.")
    parser.add_argument("--artifact-root", type=Path, required=True)
    parser.add_argument("--stage", choices=["auto", "demand", "trend", "visual", "shelf", "all"], default="auto")
    parser.add_argument("--style", choices=["xiaohongshu", "executive", "audit"], default="xiaohongshu")
    parser.add_argument("--locale", default=DEFAULT_LOCALE)
    parser.add_argument("--strict", action="store_true")
    args = parser.parse_args()

    try:
        output = build_analysis_signal_cards(
            artifact_root=args.artifact_root,
            stage=args.stage,
            style=args.style,
            strict=args.strict,
            locale=args.locale,
        )
    except SystemExit:
        raise
    except Exception as exc:
        print(f"ISSUE: {exc}")
        return 1

    output_dir = args.artifact_root / "visualization"
    print(f"analysis signal cards generated: {output_dir / 'analysis_signal_cards.json'}")
    print(f"analysis signal cards html generated: {output_dir / 'analysis_signal_cards.html'}")
    print(f"analysis signal cards report generated: {output_dir / 'analysis_signal_cards_report.md'}")
    print(
        "summary "
        f"analysisType={output['analysisType']} "
        f"cards={len(output['cards'])} "
        f"preflight={output['preflight']['status']} "
        f"qualityPass={output['qualityEval']['overallPass']}"
    )
    for issue in output["preflight"].get("issues", []):
        print(f"ISSUE: {issue}")
    return 0 if output["preflight"]["status"] != "failed" else 1


if __name__ == "__main__":
    raise SystemExit(main())
