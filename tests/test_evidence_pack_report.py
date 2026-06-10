from __future__ import annotations

import hashlib
import json
import subprocess
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SCRIPT_PATH = ROOT / "skills/core/evidence-pack/scripts/build_evidence_pack_report.py"
PYTHON = sys.executable


def write_json(path: Path, data: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def make_evidence_root(tmp_path: Path) -> Path:
    artifact_root = tmp_path / "task"
    write_json(
        artifact_root / "evidence/evidence_pack.json",
        {
            "evidencePackId": "pack_test",
            "taskId": "task_test",
            "createdAt": "2026-06-08T00:00:00Z",
            "categoryProfile": {"categoryId": "50023285", "categoryName": "刘海片"},
            "quality": {
                "evidenceCount": 10,
                "knownGaps": [
                    {
                        "gapType": "target_category_keyword_empty",
                        "source": "sky_tree.market.industry_keywords_7d",
                        "categoryId": "50023285",
                        "categoryName": "刘海片",
                        "message": "目标类目近 7 天关键词接口返回 0 条；如有上级/相邻类目 fallback，仅可作为搜索趋势代理。",
                    }
                ],
            },
            "evidenceBlocks": [
                {
                    "evidenceId": "ev_00001",
                    "type": "commentEvidence",
                    "subType": "platform_comment",
                    "usableFor": ["demandStrength"],
                    "rawExcerpt": "这个刘海片有链接吗，想买自然一点的。",
                    "facts": {
                        "content": "这个刘海片有链接吗，想买自然一点的。",
                        "authorNickname": "用户A",
                        "likeCount": 12,
                        "ipLocation": "浙江",
                        "createdAt": "2026-06-01",
                        "contentId": "content_1",
                    },
                },
                {
                    "evidenceId": "ev_00002",
                    "type": "contentEvidence",
                    "subType": "platform_content",
                    "usableFor": ["contentPotential", "visualConsistency"],
                    "rawExcerpt": "高颅顶遮白发刘海片教程",
                    "facts": {
                        "title": "高颅顶遮白发刘海片教程",
                        "desc": "真人试戴前后对比。",
                        "authorNickname": "博主B",
                        "contentId": "content_1",
                        "coverUrl": "https://example.com/cover.jpg",
                        "sourceKeyword": "高颅顶",
                        "awemeUrl": "https://example.com/aweme",
                    },
                },
                {
                    "evidenceId": "ev_00003",
                    "type": "engagementEvidence",
                    "subType": "keyword_price_demand_proxy",
                    "usableFor": ["contentPotential", "trendStrength"],
                    "rawExcerpt": "关键词价格带成交上升",
                    "facts": {
                        "contentId": "content_1",
                        "keyword": "遮白发",
                        "likedCount": 1000,
                        "commentCount": 80,
                        "collectedCount": 300,
                        "shareCount": 20,
                        "salesRevenue": "12000",
                    },
                },
                {
                    "evidenceId": "ev_00004",
                    "type": "shelfEvidence",
                    "subType": "monthly_speed_goods",
                    "usableFor": ["shelfFit", "trendStrength"],
                    "sourceRef": {"userId": "1992156223758704642"},
                    "rawExcerpt": "月增速商品：轻薄高颅顶遮白发补发片",
                    "facts": {
                        "goodsId": "comp_001",
                        "goodsName": "轻薄高颅顶遮白发补发片",
                        "sellingPoint": "轻薄自然、遮白发",
                        "price": "199",
                        "salesRevenue": "4696318",
                        "salesRevenueMoM": "91.78",
                        "mainImageUrl": "https://example.com/goods.jpg",
                        "rank": 1,
                    },
                },
                {
                    "evidenceId": "ev_00005",
                    "type": "enterpriseEvidence",
                    "subType": "own_product",
                    "usableFor": ["ownProductFit"],
                    "rawExcerpt": "自有商品：裸感无边高颅顶遮白发刘海补发片",
                    "facts": {
                        "goodsId": "858945669535",
                        "goodsName": "裸感无边高颅顶遮白发刘海补发片",
                        "salesRevenue": "1842000",
                        "unitPrice": "199.38",
                        "pic": "https://example.com/own.jpg",
                    },
                },
                {
                    "evidenceId": "ev_00006",
                    "type": "enterpriseEvidence",
                    "subType": "own_product_performance",
                    "usableFor": ["ownProductFit"],
                    "rawExcerpt": "自有商品经营指标",
                    "facts": {
                        "goodsId": "858945669535",
                        "statistDate": "2026-05-13",
                        "visitors": "11",
                        "searchVisitors": "2",
                        "realAmount": "167.00",
                        "realQty": "1",
                        "realBuyers": "1",
                        "payPercent": "0.0909",
                        "refundPercent": "0.0000",
                        "avgStayTime": "15.70",
                        "uvValue": "15.18",
                    },
                },
                {
                    "evidenceId": "ev_00007",
                    "type": "shelfEvidence",
                    "subType": "price_band_goods",
                    "usableFor": ["shelfFit", "trendStrength"],
                    "sourceRef": {"fallbackReason": "candidateCoverageGap"},
                    "rawExcerpt": "价格带商品：自然轻薄刘海片",
                    "facts": {
                        "goodsName": "价格带自然轻薄刘海片",
                        "priceBand": "35-90",
                        "sourceKeyword": "自然",
                        "goodsKeywords": "女 / 自然 / 头顶",
                        "salesRevenue": "70439.11",
                        "salesRevenueMoM": "0.5708",
                        "salesRevenueYoY": "-0.549",
                        "payBuyers": "2500 ~ 5000",
                        "visitors": "7.5万 ~ 10万",
                        "unitPrice": "26.04",
                        "rank": "2",
                        "lastMonthRank": "3",
                        "numTotal": "2705",
                        "pic": "https://example.com/price-band.jpg",
                    },
                },
                {
                    "evidenceId": "ev_00008",
                    "type": "engagementEvidence",
                    "subType": "industry_keyword_7d",
                    "usableFor": ["contentPotential", "trendStrength"],
                    "sourceRef": {
                        "fallbackForCategoryId": "50023285",
                        "fallbackForCategoryName": "刘海片",
                        "fallbackCategoryId": "50023325",
                        "fallbackCategoryName": "其它假发",
                        "fallbackReason": "刘海片近 7 天关键词为空，用上级/相邻假发类目补充搜索趋势代理。",
                        "supplementReason": "candidateCoverageGap",
                    },
                    "rawExcerpt": "近 7 天关键词：头顶",
                    "facts": {
                        "keyword": "头顶",
                        "targetCategoryId": "50023285",
                        "targetCategoryName": "刘海片",
                        "fallbackCategoryId": "50023325",
                        "fallbackCategoryName": "其它假发",
                        "searchPopularityRange": "5000 ~ 10000",
                        "searchPopularityMoM": "-0.0500",
                        "payBuyersRange": "750 ~ 1000",
                        "payBuyersMoM": "-0.1500",
                        "payRateRange": "20% ~ 25%",
                        "demandSupplyRatio": "0.3600",
                        "demandSupplyRatioMoM": "-0.0270",
                        "tmallClickShare": "0.4271",
                    },
                },
                {
                    "evidenceId": "ev_00009",
                    "type": "riskEvidence",
                    "subType": "shelf_fit_gap",
                    "usableFor": ["riskGate"],
                    "rawExcerpt": "缺少真实买家秀验证自然感",
                    "facts": {"risk": "缺少真实买家秀验证自然感", "impactDimension": "visualConsistency"},
                },
                {
                    "evidenceId": "ev_00010",
                    "type": "shelfEvidence",
                    "subType": "price_band_summary",
                    "usableFor": ["shelfFit", "trendStrength"],
                    "rawExcerpt": "35-90 元价格带商品数和销售额分布",
                    "facts": {
                        "categoryName": "刘海片",
                        "priceBand": "35-90",
                        "minPrice": "35",
                        "maxPrice": "90",
                        "goodsCount": "1485",
                        "salesRevenue": "8800000",
                        "businessDate": "2026-04-01",
                    },
                },
            ],
        },
    )
    return artifact_root


def write_social_persona_segments(artifact_root: Path) -> None:
    write_json(
        artifact_root / "insight/social_persona_segments.json",
        {
            "schemaVersion": "0.1.0",
            "taskId": "task_test",
            "sourcePlatform": "xhs",
            "historyNoteSelection": {
                "mode": "hybrid",
                "topN": 20,
                "timeWindowDays": 180,
                "sortBy": "relevance_then_engagement",
                "fallback": "if_not_enough_notes_use_recent_topN",
                "minNotesForPersona": 8,
            },
            "quality": {
                "sampleUserCount": 2,
                "sampledHistoryNoteCount": 18,
                "filteredMerchantCount": 1,
                "filteredOutOfWindowCount": 3,
                "filteredLowRelevanceCount": 5,
                "dataGaps": [],
            },
            "segments": [
                {
                    "personaId": "persona_hair_volume_commute",
                    "name": "发量焦虑通勤用户",
                    "confidence": "medium",
                    "coreNeeds": ["发量焦虑", "自然无痕"],
                    "scenes": ["通勤快速出门", "职场近景不穿帮"],
                    "purchaseBarriers": ["怕假发感", "怕厚重"],
                    "keywords": ["高颅顶", "轻薄无边"],
                    "evidenceRoles": ["audienceLaneSupport", "scenarioPreference"],
                    "sampledUsers": [
                        {
                            "userId": "xhs_u1",
                            "nickname": "通勤用户A",
                            "region": "浙江",
                            "historyNoteCount": 12,
                            "topHistoryNotes": [
                                {"title": "通勤快速出门发量焦虑", "createdAt": "2026-06-01", "likedCount": 120}
                            ],
                        },
                        {
                            "userId": "xhs_u2",
                            "nickname": "职场用户B",
                            "region": "上海",
                            "historyNoteCount": 6,
                            "topHistoryNotes": [
                                {"title": "职场近景自然无痕", "createdAt": "2026-05-20", "likedCount": 88}
                            ],
                        },
                    ],
                }
            ],
        },
    )


def test_build_evidence_pack_report_html(tmp_path: Path) -> None:
    artifact_root = make_evidence_root(tmp_path)
    evidence_path = artifact_root / "evidence/evidence_pack.json"
    before_hash = hashlib.sha256(evidence_path.read_bytes()).hexdigest()

    result = subprocess.run(
        [PYTHON, str(SCRIPT_PATH), "--artifact-root", str(artifact_root)],
        cwd=ROOT,
        text=True,
        capture_output=True,
    )

    assert result.returncode == 0, result.stderr + result.stdout
    assert hashlib.sha256(evidence_path.read_bytes()).hexdigest() == before_hash

    html_path = artifact_root / "evidence/evidence_pack_report.html"
    html = html_path.read_text(encoding="utf-8")

    assert "Evidence Explorer" in html
    assert "证据浏览器" in html
    assert "总证据数" in html
    assert "10" in html
    for token in ("commentEvidence", "contentEvidence", "shelfEvidence", "enterpriseEvidence", "riskEvidence"):
        assert token in html
    assert "这个刘海片有链接吗" in html
    assert "轻薄高颅顶遮白发补发片" in html
    assert "销售额" in html
    assert "价格" in html
    assert "价格带自然轻薄刘海片" in html
    assert "查询词" in html
    assert "商品关键词" in html
    assert "支付买家" in html
    assert "商品数" in html
    assert "搜索人气" in html
    assert "供需比" in html
    assert "质量提示" in html
    assert "目标类目近 7 天关键词接口返回 0 条" in html
    assert "候选漏映射补入" in html
    assert "https://example.com/own.jpg" in html
    assert "data-evidence-json" in html
    assert '"evidenceBlocks"' in html
    assert "function applyFilters" in html
    assert "typeFilter" in html
    assert "usableForFilter" in html
    assert "hasImageFilter" in html
    assert "hasCommerceFilter" in html


def test_evidence_pack_report_has_clear_business_view_sections(tmp_path: Path) -> None:
    artifact_root = make_evidence_root(tmp_path)

    result = subprocess.run(
        [PYTHON, str(SCRIPT_PATH), "--artifact-root", str(artifact_root)],
        cwd=ROOT,
        text=True,
        capture_output=True,
    )

    assert result.returncode == 0, result.stderr + result.stdout
    html = (artifact_root / "evidence/evidence_pack_report.html").read_text(encoding="utf-8")

    for token in (
        "business-view-nav",
        "content-view-section",
        "own-product-view-section",
        "user-view-section",
        "competitor-view-section",
        "industry-keyword-view-section",
        "keyword-proxy-view-section",
        "price-band-view-section",
    ):
        assert token in html
    for title in ("内容（互动+评论）", "自有商品", "用户相关", "竞品相关", "行业关键词 7D", "货架关键词代理", "价格带"):
        assert title in html

    assert "内容主证据" in html
    assert "关联互动" in html
    assert "关联评论" in html
    assert "内容作者" in html
    assert "评论用户" in html
    assert "地域切片" in html
    assert "博主B" in html
    assert "用户A" in html
    assert "浙江" in html
    assert "这个刘海片有链接吗" in html
    assert "高颅顶遮白发刘海片教程" in html
    assert "data-user-group-id" in html
    assert "data-open-user-group" in html
    assert "consumer-user-id\">1992156223758704642" not in html
    assert "自有商品主证据" in html
    assert "关联经营指标" in html
    assert "竞品商品" in html
    assert "竞品指标" in html
    assert "行业关键词 7D" in html
    assert "货架关键词代理" in html
    assert "上级/相邻类目代理：其它假发 → 刘海片" in html
    assert "候选漏映射补入" in html
    assert "目标类目" in html
    assert "代理类目" in html
    assert "价格带汇总" in html
    assert "价格带商品" in html

    content_pos = html.index("content-view-section")
    own_pos = html.index("own-product-view-section")
    user_pos = html.index("user-view-section")
    competitor_pos = html.index("competitor-view-section")
    industry_keyword_pos = html.index("industry-keyword-view-section")
    keyword_proxy_pos = html.index("keyword-proxy-view-section")
    price_pos = html.index("price-band-view-section")
    assert content_pos < own_pos < user_pos < competitor_pos < industry_keyword_pos < keyword_proxy_pos < price_pos


def test_evidence_pack_report_shows_social_persona_segments_when_present(tmp_path: Path) -> None:
    artifact_root = make_evidence_root(tmp_path)
    write_social_persona_segments(artifact_root)

    result = subprocess.run(
        [PYTHON, str(SCRIPT_PATH), "--artifact-root", str(artifact_root)],
        cwd=ROOT,
        text=True,
        capture_output=True,
    )

    assert result.returncode == 0, result.stderr + result.stdout
    html = (artifact_root / "evidence/evidence_pack_report.html").read_text(encoding="utf-8")
    assert "画像分组" in html
    assert "作者历史笔记" in html
    assert "典型内容主题" in html
    assert "发量焦虑通勤用户" in html
    assert "通勤快速出门" in html
    assert "通勤用户A" in html
    assert "职场近景自然无痕" in html
    assert "demandStrength" not in html.split("画像分组", 1)[1].split("内容作者", 1)[0]


def test_content_evidence_groups_comment_and_engagement_children(tmp_path: Path) -> None:
    artifact_root = make_evidence_root(tmp_path)

    result = subprocess.run(
        [PYTHON, str(SCRIPT_PATH), "--artifact-root", str(artifact_root)],
        cwd=ROOT,
        text=True,
        capture_output=True,
    )

    assert result.returncode == 0, result.stderr + result.stdout
    html = (artifact_root / "evidence/evidence_pack_report.html").read_text(encoding="utf-8")

    assert "content-evidence-group" in html
    assert 'data-content-id="content_1"' in html
    assert "关联互动" in html
    assert "关联评论" in html
    assert "child-evidence-list" in html
    assert 'data-open-id="ev_00001"' in html
    assert 'data-open-id="ev_00003"' in html
    assert "未挂载证据" in html

    group_start = html.index("content-evidence-group")
    comment_pos = html.index('data-open-id="ev_00001"')
    engagement_pos = html.index('data-open-id="ev_00003"')
    unmounted_pos = html.index("未挂载证据")
    assert group_start < comment_pos < unmounted_pos
    assert group_start < engagement_pos < unmounted_pos


def test_own_product_groups_performance_children_and_metrics(tmp_path: Path) -> None:
    artifact_root = make_evidence_root(tmp_path)

    result = subprocess.run(
        [PYTHON, str(SCRIPT_PATH), "--artifact-root", str(artifact_root)],
        cwd=ROOT,
        text=True,
        capture_output=True,
    )

    assert result.returncode == 0, result.stderr + result.stdout
    html = (artifact_root / "evidence/evidence_pack_report.html").read_text(encoding="utf-8")

    assert "own-product-group" in html
    assert 'data-goods-id="858945669535"' in html
    assert "自有商品主证据" in html
    assert "关联经营指标" in html
    assert 'data-open-id="ev_00006"' in html
    for token in ("成交金额", "成交件数", "支付买家", "支付转化率", "退款率", "平均停留", "UV 价值", "搜索访客"):
        assert token in html

    product_pos = html.index("own-product-group")
    performance_pos = html.index('data-open-id="ev_00006"')
    unmounted_pos = html.index("未挂载证据")
    assert product_pos < performance_pos < unmounted_pos


def test_build_evidence_pack_report_supports_custom_output(tmp_path: Path) -> None:
    artifact_root = make_evidence_root(tmp_path)
    custom_output = tmp_path / "custom_report.html"

    result = subprocess.run(
        [PYTHON, str(SCRIPT_PATH), "--artifact-root", str(artifact_root), "--output", str(custom_output)],
        cwd=ROOT,
        text=True,
        capture_output=True,
    )

    assert result.returncode == 0, result.stderr + result.stdout
    html = custom_output.read_text(encoding="utf-8")
    assert "Evidence Explorer" in html
    assert "裸感无边高颅顶遮白发刘海补发片" in html
