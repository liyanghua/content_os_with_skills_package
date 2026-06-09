# Search as Code Opportunity Agent：电商商机洞察快速落地任务文档

> 面向 AI-coding 工具执行。目标是在一个垂直类目中，基于“关键词扩展 → 多源采集 → 清洗过滤 → 聚类分析 → 缺口回补 → 结构化抽取 → 真实性验证 → 机会卡输出”的链路，快速实现一个可运行、可评测、可扩展的商机洞察 Agent MVP。

---

## 0. 项目定位

### 0.1 一句话目标

构建一个 **Search as Code 风格的电商商机洞察 Agent**：输入一个类目或种子关键词，系统自动生成多组检索关键词，并通过多平台数据采集、结构化抽取、聚类、证据验证和机会评分，输出可执行的「机会卡」。

### 0.2 首版场景

以一个具体类目为例，例如：

```yaml
category: 桌垫 / 桌布 / 餐桌垫
platforms:
  - 小红书
  - 淘宝
  - 抖音
  - 竞品评论
  - 平台榜单
objective: 发现高确定性的细分商机，并输出机会卡
```

### 0.3 核心思想

不要把搜索当作单次 API 调用，而是把搜索、采集、过滤、聚类、验证、回补全部拆成可编排的代码能力。

```text
User Intent
  ↓
Keyword Strategy Generator
  ↓
Multi-source Search / Collect
  ↓
Filter / Dedupe / Normalize
  ↓
Cluster by Scene / User / Price / Selling Point
  ↓
Coverage Gap Detection
  ↓
Backfill Search
  ↓
Structured Extraction
  ↓
Opportunity Verification
  ↓
Opportunity Card
```

---

## 1. MVP 实现范围

### 1.1 必须实现

首版必须完成以下 9 个能力：

1. 生成多组关键词：材质 / 场景 / 痛点 / 人群 / 季节 / 风格。
2. 并发抓取或导入多源数据：小红书、淘宝、抖音、竞品评论、平台榜单。
3. 过滤广告、低质量内容、重复商品、无销量样本。
4. 按场景、人群、价格带、卖点聚类。
5. 判断哪些细分市场数据不足。
6. 自动补充搜索。
7. 结构化抽取：需求、痛点、竞品卖点、价格、转化证据、内容证据。
8. 验证机会真实性：搜索热度、评论频次、竞品销量、内容互动、供应链可做性。
9. 输出机会卡：机会名称、目标人群、场景、痛点、证据、评分、动作建议。

### 1.2 首版不做

MVP 阶段不做以下内容：

- 不做真实下单、自动发布、自动私信等平台执行动作。
- 不做绕过登录、验证码、风控、反爬限制。
- 不做平台私有 API 逆向。
- 不强依赖真实抓取，允许先用 CSV / JSON / Markdown 导入样本数据。
- 不追求复杂前端，先以 CLI + 本地报告输出为主。

---

## 2. 推荐技术栈

### 2.1 后端与执行

```yaml
language: Python 3.11+
framework:
  - FastAPI optional
  - Typer or Click for CLI
  - Pydantic for schema
  - Pandas for tabular processing
  - scikit-learn for clustering
  - sentence-transformers optional for embeddings
  - asyncio / anyio for concurrent search jobs
storage:
  - SQLite for MVP
  - local JSONL / CSV artifacts
llm:
  - OpenAI-compatible API optional
  - local mock extractor for tests
```

### 2.2 文件目录

AI-coding 工具需要按以下结构生成项目：

```text
opportunity-agent/
  README.md
  pyproject.toml
  .env.example
  configs/
    category_desktop_mat.yaml
    scoring_weights.yaml
  data/
    raw/
      xhs_samples.jsonl
      taobao_samples.jsonl
      douyin_samples.jsonl
      comments_samples.jsonl
      ranking_samples.jsonl
    processed/
    output/
  src/
    opportunity_agent/
      __init__.py
      cli.py
      schemas.py
      pipeline.py
      keyword_generator.py
      collectors/
        __init__.py
        base.py
        mock_collector.py
        csv_collector.py
      processors/
        cleaner.py
        deduper.py
        normalizer.py
        clusterer.py
        gap_detector.py
      extractors/
        rule_extractor.py
        llm_extractor.py
      verifiers/
        opportunity_verifier.py
        scoring.py
      renderers/
        markdown_renderer.py
        json_renderer.py
      storage/
        sqlite_store.py
      utils/
        text.py
        logging.py
  tests/
    test_keyword_generator.py
    test_cleaner.py
    test_deduper.py
    test_clusterer.py
    test_gap_detector.py
    test_scoring.py
    test_pipeline_smoke.py
  outputs/
    opportunity_cards.md
    opportunity_cards.json
    evidence_pack.json
```

---

## 3. 输入与输出定义

### 3.1 输入配置

创建 `configs/category_desktop_mat.yaml`：

```yaml
project_id: desktop_mat_opportunity_mvp
category: 桌垫
aliases:
  - 桌布
  - 餐桌垫
  - 防水桌垫
  - 硅胶桌垫
seed_keywords:
  - 桌垫 防水 防油
  - 餐桌垫 免洗
  - 硅胶桌垫 无味
  - 大理石纹 桌垫
platforms:
  - xhs
  - taobao
  - douyin
  - comments
  - ranking
keyword_dimensions:
  material:
    - 硅胶
    - PVC
    - PU皮革
    - 软玻璃
    - 亚麻
    - 棉麻
  scene:
    - 餐桌
    - 茶几
    - 书桌
    - 儿童学习桌
    - 出租屋
    - 新家装修
  pain_point:
    - 防水
    - 防油
    - 免洗
    - 防烫
    - 无味
    - 不翘边
    - 不发黄
    - 易清洁
  audience:
    - 有娃家庭
    - 租房党
    - 宝妈
    - 养宠家庭
    - 懒人
    - 精致家居人群
  season:
    - 春夏
    - 秋冬
    - 开学季
    - 年货节
    - 搬家季
  style:
    - 奶油风
    - 原木风
    - 极简风
    - 北欧风
    - 大理石纹
    - 透明风
limits:
  max_keywords: 120
  max_items_per_platform: 500
  min_cluster_size: 5
  min_sales: 10
  min_interaction: 5
  min_text_length: 20
```

### 3.2 原始数据统一格式

所有平台数据先标准化为 `RawItem`。

```python
class RawItem(BaseModel):
    item_id: str
    platform: Literal["xhs", "taobao", "douyin", "comments", "ranking"]
    keyword: str | None = None
    title: str | None = None
    content: str | None = None
    url: str | None = None
    author: str | None = None
    publish_time: str | None = None
    product_name: str | None = None
    brand: str | None = None
    price: float | None = None
    sales: int | None = None
    comments_count: int | None = None
    likes: int | None = None
    collects: int | None = None
    shares: int | None = None
    rating: float | None = None
    images: list[str] = []
    raw: dict = {}
```

### 3.3 结构化洞察格式

```python
class InsightItem(BaseModel):
    source_item_id: str
    platform: str
    category: str
    scene: str | None = None
    audience: str | None = None
    pain_points: list[str] = []
    materials: list[str] = []
    styles: list[str] = []
    selling_points: list[str] = []
    price_band: str | None = None
    conversion_evidence: list[str] = []
    content_evidence: list[str] = []
    negative_evidence: list[str] = []
    confidence: float = 0.0
```

### 3.4 机会卡输出格式

```python
class OpportunityCard(BaseModel):
    opportunity_id: str
    title: str
    category: str
    target_scene: str
    target_audience: str
    core_pain_point: str
    recommended_product_direction: str
    suggested_price_band: str | None = None
    key_selling_points: list[str]
    evidence_summary: str
    evidence_items: list[dict]
    scores: dict
    confidence_level: Literal["high", "medium", "low"]
    suggested_actions: list[str]
    risks: list[str]
    next_search_queries: list[str]
```

---

## 4. Pipeline 设计

### 4.1 主流程

实现 `src/opportunity_agent/pipeline.py`：

```python
class OpportunityPipeline:
    def run(self, config_path: str) -> PipelineResult:
        config = load_config(config_path)

        # 1. 关键词扩展
        keyword_plan = KeywordGenerator(config).generate()

        # 2. 多源采集或导入
        raw_items = MultiSourceCollector(config).collect(keyword_plan)

        # 3. 清洗、过滤、去重、归一化
        cleaned = Cleaner(config).filter(raw_items)
        deduped = Deduper().dedupe(cleaned)
        normalized = Normalizer().normalize(deduped)

        # 4. 结构化抽取
        insights = InsightExtractor(config).extract(normalized)

        # 5. 聚类
        clusters = Clusterer(config).cluster(insights)

        # 6. 数据缺口判断
        gaps = GapDetector(config).detect(clusters, keyword_plan)

        # 7. 自动回补搜索，最多一轮
        if gaps:
            backfill_keywords = KeywordGenerator(config).generate_backfill(gaps)
            backfill_items = MultiSourceCollector(config).collect(backfill_keywords)
            backfill_insights = self.process_backfill(backfill_items)
            insights.extend(backfill_insights)
            clusters = Clusterer(config).cluster(insights)

        # 8. 机会真实性验证与评分
        verified_opportunities = OpportunityVerifier(config).verify(clusters)

        # 9. 输出机会卡和证据包
        cards = OpportunityCardBuilder(config).build(verified_opportunities)
        MarkdownRenderer().render(cards, "outputs/opportunity_cards.md")
        JsonRenderer().render(cards, "outputs/opportunity_cards.json")
        EvidencePackRenderer().render(verified_opportunities, "outputs/evidence_pack.json")

        return PipelineResult(cards=cards, gaps=gaps, stats=...)
```

### 4.2 CLI 命令

实现命令：

```bash
python -m opportunity_agent.cli run \
  --config configs/category_desktop_mat.yaml \
  --input-dir data/raw \
  --output-dir outputs
```

执行后输出：

```text
outputs/opportunity_cards.md
outputs/opportunity_cards.json
outputs/evidence_pack.json
outputs/run_report.json
```

---

## 5. 模块详细要求

## 5.1 关键词生成模块

文件：`src/opportunity_agent/keyword_generator.py`

### 目标

围绕类目生成多维关键词组合，覆盖：材质、场景、痛点、人群、季节、风格。

### 生成策略

必须生成以下几类组合：

```text
类目 + 痛点
类目 + 材质 + 痛点
类目 + 场景 + 痛点
类目 + 人群 + 痛点
类目 + 风格 + 场景
类目 + 季节 + 场景
材质 + 场景 + 痛点
人群 + 场景 + 痛点
```

### 示例输出

```json
[
  {"keyword": "桌垫 防水 防油", "dimension": ["category", "pain_point"]},
  {"keyword": "硅胶 桌垫 无味", "dimension": ["material", "category", "pain_point"]},
  {"keyword": "儿童学习桌 桌垫 防污", "dimension": ["scene", "category", "pain_point"]},
  {"keyword": "宝妈 餐桌垫 易清洁", "dimension": ["audience", "category", "pain_point"]},
  {"keyword": "奶油风 餐桌垫 新家装修", "dimension": ["style", "category", "scene"]}
]
```

### 验收标准

- 至少生成 50 个关键词组合。
- 去重后不超过 `max_keywords`。
- 每个关键词必须携带 `dimension` 元信息。
- 支持根据 gap 生成补充关键词。

---

## 5.2 多源采集模块

文件：

```text
src/opportunity_agent/collectors/base.py
src/opportunity_agent/collectors/mock_collector.py
src/opportunity_agent/collectors/csv_collector.py
```

### 目标

首版不强制真实抓取，必须支持：

1. 从 `data/raw/*.jsonl` 读取样本。
2. 按 platform 和 keyword 过滤。
3. 并发模拟多源采集任务。
4. 输出统一 `RawItem` 列表。

### Collector 接口

```python
class BaseCollector(Protocol):
    async def collect(self, keyword_plan: list[KeywordPlan]) -> list[RawItem]:
        ...
```

### 平台适配器

```text
xhs_collector      小红书笔记数据
 taobao_collector   淘宝商品搜索 / 竞品数据
 douyin_collector   抖音内容 / 视频标题 / 互动数据
 comments_collector 竞品评论
 ranking_collector  平台榜单
```

MVP 阶段可以全部由 `CsvCollector` / `MockCollector` 实现。

### 验收标准

- 能读取至少 5 类数据源样本。
- 输出数据统一为 RawItem。
- 支持 asyncio 并发任务。
- 失败平台不影响整体流程，记录 risk_event。

---

## 5.3 清洗过滤模块

文件：`src/opportunity_agent/processors/cleaner.py`

### 过滤规则

必须实现以下规则：

```yaml
ad_filter:
  remove_if_title_contains:
    - 广告
    - 招商
    - 加盟
    - 批发代理
low_quality_filter:
  min_text_length: 20
  min_interaction: 5
  remove_empty_title: true
sales_filter:
  min_sales: 10
platform_specific:
  taobao:
    require_price: true
  comments:
    require_content: true
```

### 输出

返回：

```python
CleanResult:
  kept_items: list[RawItem]
  removed_items: list[RemovedItem]
  stats: dict
```

### 验收标准

- 每条被过滤的数据必须记录原因。
- 输出清洗统计：原始数量、保留数量、过滤数量、过滤原因分布。
- 支持配置化阈值。

---

## 5.4 去重模块

文件：`src/opportunity_agent/processors/deduper.py`

### 去重规则

按照以下优先级：

1. URL 完全一致。
2. `platform + item_id` 一致。
3. 标题归一化后高度相似。
4. 商品名 + 价格 + 品牌一致。

### 简化相似度

MVP 可使用：

```python
from difflib import SequenceMatcher
similarity = SequenceMatcher(None, text_a, text_b).ratio()
```

阈值默认：`0.88`。

### 验收标准

- 能识别重复商品 / 重复笔记 / 重复评论。
- 保留互动数据最高或字段最完整的一条。
- 输出 dedupe_report。

---

## 5.5 归一化模块

文件：`src/opportunity_agent/processors/normalizer.py`

### 目标

将不同平台字段统一为可分析格式。

### 规则

```text
interaction_score = likes + collects * 2 + comments_count * 3 + shares * 4
sales_score = log(1 + sales)
price_band:
  0-29     低价
  30-79    中低价
  80-199   中高价
  200+     高价
text_for_analysis = title + content + product_name + comments
```

### 验收标准

- 每条数据必须生成 `text_for_analysis`。
- 淘宝数据必须生成 price_band。
- 内容平台数据必须生成 interaction_score。

---

## 5.6 结构化抽取模块

文件：

```text
src/opportunity_agent/extractors/rule_extractor.py
src/opportunity_agent/extractors/llm_extractor.py
```

### 目标

从标题、内容、评论、商品信息中抽取结构化字段：

```text
需求
痛点
竞品卖点
价格
转化证据
内容证据
负向证据
```

### MVP 优先级

先实现 `RuleExtractor`，再预留 `LLMExtractor`。

### 规则抽取词典

```yaml
pain_points:
  - 防水
  - 防油
  - 不好清洁
  - 容易脏
  - 有味道
  - 翘边
  - 发黄
  - 不服帖
  - 烫坏桌面
selling_points:
  - 免洗
  - 无味
  - 防烫
  - 可裁剪
  - 不翘边
  - 高级感
  - 透明
  - 厚实
  - 防滑
scenes:
  - 餐桌
  - 茶几
  - 书桌
  - 儿童学习桌
  - 厨房
  - 出租屋
  - 新家
styles:
  - 奶油风
  - 北欧风
  - 原木风
  - 大理石纹
  - 极简风
materials:
  - 硅胶
  - PVC
  - 软玻璃
  - PU
  - 棉麻
```

### LLM 抽取 Prompt

实现时保留此 prompt 模板：

```text
你是电商行业商机洞察分析师。请从下面的商品/内容文本中抽取结构化洞察。

文本：
{{text}}

请输出 JSON：
{
  "scene": "具体使用场景",
  "audience": "目标人群",
  "pain_points": ["痛点1", "痛点2"],
  "materials": ["材质"],
  "styles": ["风格"],
  "selling_points": ["卖点"],
  "conversion_evidence": ["销量、价格、评论等转化证据"],
  "content_evidence": ["点赞、收藏、互动、用户表达等内容证据"],
  "negative_evidence": ["差评、风险、供应链问题"],
  "confidence": 0.0-1.0
}
```

### 验收标准

- RuleExtractor 不依赖外部模型即可运行。
- 每条 InsightItem 至少包含 platform、category、confidence。
- 对无信息文本允许输出空字段，但 confidence 必须低。

---

## 5.7 聚类模块

文件：`src/opportunity_agent/processors/clusterer.py`

### 聚类维度

必须从以下维度聚合：

```text
场景 scene
人群 audience
价格带 price_band
痛点 pain_points
卖点 selling_points
风格 styles
材质 materials
```

### MVP 聚类策略

不用一开始上复杂 embedding。先做规则聚类：

```text
cluster_key = scene + audience + price_band + top_pain_point + top_selling_point
```

如果字段为空，用 `unknown`。

### Cluster 输出

```python
class OpportunityCluster(BaseModel):
    cluster_id: str
    scene: str | None
    audience: str | None
    price_band: str | None
    top_pain_points: list[str]
    top_selling_points: list[str]
    top_materials: list[str]
    top_styles: list[str]
    items: list[InsightItem]
    stats: dict
```

### stats 至少包含

```yaml
item_count: 样本数
platform_count: 覆盖平台数
avg_interaction_score: 平均互动
total_sales: 总销量
comment_frequency: 评论痛点频次
price_median: 中位价格
positive_evidence_count: 正向证据数
negative_evidence_count: 负向证据数
```

### 验收标准

- 至少能输出 5 个 cluster。
- cluster 必须包含可解释的 key。
- 每个 cluster 必须有 stats。

---

## 5.8 缺口检测模块

文件：`src/opportunity_agent/processors/gap_detector.py`

### 目标

判断哪些细分市场数据不足，需要自动补充搜索。

### 缺口类型

```yaml
coverage_gap:
  description: 某个维度组合样本太少
  condition: cluster.item_count < min_cluster_size
platform_gap:
  description: 只有单一平台数据，缺少交叉验证
  condition: cluster.platform_count < 2
evidence_gap:
  description: 有内容热度但缺少销量或评论证据
  condition: content_evidence_count > 0 and sales_evidence_count == 0
conversion_gap:
  description: 有销量但缺少用户痛点解释
  condition: sales_evidence_count > 0 and pain_point_count == 0
supply_gap:
  description: 有需求但供应链可做性未知
  condition: material is unknown or product_direction is vague
```

### 回补关键词生成

例如：

```text
cluster: 儿童学习桌 + 防污 + 硅胶
补充搜索：
- 儿童学习桌 桌垫 防污 评论
- 硅胶儿童桌垫 淘宝 销量
- 儿童桌垫 防水 防油 差评
- 小红书 儿童学习桌 桌垫 推荐
```

### 验收标准

- 能输出 gap_report。
- gap 必须携带 backfill_queries。
- MVP 最多自动回补 1 轮，避免无限循环。

---

## 5.9 真实性验证与评分模块

文件：

```text
src/opportunity_agent/verifiers/opportunity_verifier.py
src/opportunity_agent/verifiers/scoring.py
```

### 真实性验证维度

必须验证以下 5 类信号：

1. 搜索热度：关键词覆盖数量、平台覆盖数量、搜索结果数量。
2. 评论频次：痛点在评论中反复出现的频率。
3. 竞品销量：淘宝 / 榜单 / 商品样本中的销量信号。
4. 内容互动：小红书 / 抖音点赞、收藏、评论、分享。
5. 供应链可做性：材质、工艺、价格带是否清晰，是否适合现有供应链。

### 评分配置

创建 `configs/scoring_weights.yaml`：

```yaml
weights:
  search_heat: 0.20
  comment_frequency: 0.20
  competitor_sales: 0.25
  content_interaction: 0.20
  supply_feasibility: 0.15
thresholds:
  high_confidence: 0.75
  medium_confidence: 0.55
  low_confidence: 0.35
```

### 分数计算

```python
opportunity_score = (
    search_heat_score * 0.20 +
    comment_frequency_score * 0.20 +
    competitor_sales_score * 0.25 +
    content_interaction_score * 0.20 +
    supply_feasibility_score * 0.15
)
```

### 各分数计算建议

```python
search_heat_score = min(1.0, log(1 + item_count) / log(1 + 100))
comment_frequency_score = min(1.0, pain_point_mentions / 50)
competitor_sales_score = min(1.0, log(1 + total_sales) / log(1 + 10000))
content_interaction_score = min(1.0, log(1 + total_interaction) / log(1 + 50000))
supply_feasibility_score = rule_based_score(materials, price_band, selling_points)
```

### 供应链可做性规则

```text
如果材质明确 + 价格带明确 + 卖点明确：0.9
如果材质明确 + 价格带明确：0.7
如果只有需求和痛点，没有产品方向：0.4
如果涉及高风险、难交付、无法确认材质：0.2
```

### 验收标准

- 每张机会卡必须有完整 scores。
- 分数必须可解释。
- 低置信度机会不能排在高置信度机会前面。

---

## 5.10 机会卡生成模块

文件：`src/opportunity_agent/renderers/markdown_renderer.py`

### Markdown 输出模板

```markdown
# 商机洞察机会卡报告

## 机会 1：{{title}}

### 1. 机会结论

- 类目：{{category}}
- 场景：{{target_scene}}
- 人群：{{target_audience}}
- 核心痛点：{{core_pain_point}}
- 推荐产品方向：{{recommended_product_direction}}
- 建议价格带：{{suggested_price_band}}
- 置信度：{{confidence_level}}
- 综合分：{{opportunity_score}}

### 2. 核心卖点建议

{{key_selling_points}}

### 3. 证据摘要

{{evidence_summary}}

### 4. 证据明细

| 来源 | 证据类型 | 内容 | 指标 |
|---|---|---|---|
| {{platform}} | {{evidence_type}} | {{text}} | {{metric}} |

### 5. 评分拆解

| 维度 | 分数 | 解释 |
|---|---:|---|
| 搜索热度 | {{search_heat_score}} | {{explanation}} |
| 评论频次 | {{comment_frequency_score}} | {{explanation}} |
| 竞品销量 | {{competitor_sales_score}} | {{explanation}} |
| 内容互动 | {{content_interaction_score}} | {{explanation}} |
| 供应链可做性 | {{supply_feasibility_score}} | {{explanation}} |

### 6. 建议动作

{{suggested_actions}}

### 7. 风险与反证

{{risks}}

### 8. 下一步补充搜索

{{next_search_queries}}
```

### 机会卡排序规则

```text
优先级 = opportunity_score desc
同分时：
1. platform_count 更多优先
2. evidence_count 更多优先
3. negative_evidence 更少优先
4. supply_feasibility 更高优先
```

### 验收标准

- 输出 Markdown 和 JSON 两种格式。
- 至少输出 Top 5 机会卡。
- 每张卡必须有证据明细和评分拆解。

---

## 6. 样本数据要求

AI-coding 工具需要生成最小可运行样本。

### 6.1 xhs_samples.jsonl

```jsonl
{"item_id":"xhs_001","platform":"xhs","keyword":"桌垫 防水 防油","title":"有娃家庭真的需要这种免洗餐桌垫","content":"每天吃饭洒汤洒油，普通桌布太难洗，这种硅胶桌垫一擦就干净，适合有娃家庭。","likes":328,"collects":96,"comments_count":42,"shares":18}
{"item_id":"xhs_002","platform":"xhs","keyword":"奶油风 餐桌垫","title":"奶油风餐桌垫让餐厅高级了很多","content":"大理石纹理很适合新家装修，拍照也好看，但要注意边缘不要翘。","likes":512,"collects":188,"comments_count":61,"shares":22}
```

### 6.2 taobao_samples.jsonl

```jsonl
{"item_id":"tb_001","platform":"taobao","keyword":"硅胶桌垫 无味","product_name":"无味硅胶防水防油餐桌垫","brand":"示例品牌A","price":69,"sales":2350,"comments_count":816,"title":"无味硅胶桌垫 防水防油免洗防烫"}
{"item_id":"tb_002","platform":"taobao","keyword":"儿童学习桌 桌垫 防污","product_name":"儿童学习桌防污桌垫","brand":"示例品牌B","price":39,"sales":4180,"comments_count":1290,"title":"儿童学习桌垫 防水防污 可裁剪"}
```

### 6.3 comments_samples.jsonl

```jsonl
{"item_id":"cmt_001","platform":"comments","product_name":"无味硅胶防水防油餐桌垫","content":"确实好擦，但是刚打开还是有一点味道，希望更无味。","rating":4,"comments_count":1}
{"item_id":"cmt_002","platform":"comments","product_name":"儿童学习桌防污桌垫","content":"孩子画画弄脏了也能擦掉，不翘边就更好了。","rating":5,"comments_count":1}
```

---

## 7. Evidence Pack 设计

每次运行必须生成 `outputs/evidence_pack.json`，用于审计和复盘。

```json
{
  "run_id": "20260602_001",
  "category": "桌垫",
  "keyword_plan": [],
  "collection_stats": {},
  "cleaning_stats": {},
  "dedupe_stats": {},
  "clusters": [],
  "gaps": [],
  "opportunity_cards": [],
  "risk_events": []
}
```

必须保留：

```text
检索关键词
数据来源
过滤原因
聚类结果
缺口判断
评分过程
证据样本
最终机会卡
```

---

## 8. 测试要求

### 8.1 单元测试

必须实现以下测试：

```text
test_keyword_generator.py
- test_generate_keywords_contains_all_dimensions
- test_generate_keywords_deduped
- test_generate_backfill_keywords_from_gap

test_cleaner.py
- test_filter_ads
- test_filter_low_quality_text
- test_filter_low_sales_product

test_deduper.py
- test_dedupe_by_url
- test_dedupe_by_title_similarity

test_clusterer.py
- test_cluster_by_scene_audience_price_pain
- test_cluster_stats_generated

test_gap_detector.py
- test_detect_platform_gap
- test_detect_evidence_gap

test_scoring.py
- test_opportunity_score_weighted_sum
- test_confidence_level_threshold

test_pipeline_smoke.py
- test_pipeline_runs_and_outputs_cards
```

### 8.2 集成测试

运行：

```bash
pytest
python -m opportunity_agent.cli run --config configs/category_desktop_mat.yaml
```

必须通过：

```text
1. 程序无异常退出
2. outputs/opportunity_cards.md 存在
3. outputs/opportunity_cards.json 存在
4. outputs/evidence_pack.json 存在
5. 至少生成 3 张机会卡
6. 每张机会卡包含 scores 和 evidence_items
```

---

## 9. 开发分阶段

## Phase 1：本地 MVP，可运行闭环

### 目标

不用真实抓取，基于样本数据跑通完整链路。

### 任务

```text
1. 建立项目结构
2. 定义 Pydantic schema
3. 实现配置加载
4. 实现 KeywordGenerator
5. 实现 CsvCollector / MockCollector
6. 实现 Cleaner / Deduper / Normalizer
7. 实现 RuleExtractor
8. 实现 RuleBasedClusterer
9. 实现 GapDetector
10. 实现 OpportunityVerifier / Scoring
11. 实现 Markdown / JSON Renderer
12. 实现 CLI
13. 补齐测试
```

### 验收

```bash
python -m opportunity_agent.cli run --config configs/category_desktop_mat.yaml
```

输出 Top 5 机会卡。

---

## Phase 2：接入真实采集适配器

### 目标

替换 Mock 数据源，接入合规的数据采集或人工导出数据。

### 任务

```text
1. 小红书：支持人工导出 / 浏览器自动化采集结果导入
2. 淘宝：支持搜索结果 / 竞品商品表导入
3. 抖音：支持内容搜索结果导入
4. 评论：支持商品评论导入
5. 榜单：支持平台榜单数据导入
6. 每个平台保留 adapter，不直接耦合 pipeline
```

### 注意

不实现验证码绕过、账号风控规避、私有 API 逆向。

---

## Phase 3：LLM 结构化抽取与 Reviewer

### 目标

提升字段抽取质量，并给机会卡增加审核链路。

### 任务

```text
1. 实现 LLMExtractor
2. 增加 JSON schema 校验
3. 增加 Extractor fallback：LLM 失败时使用 RuleExtractor
4. 增加 Reviewer：检查机会卡是否有足够证据
5. 增加低质量机会卡拦截
```

---

## Phase 4：Auto-Research 参数寻优

### 目标

对关键词扩展策略、过滤阈值、评分权重、聚类规则做离线寻优。

### 任务

```text
1. 定义实验配置 experiment.yaml
2. 多组参数批量运行 pipeline
3. 人工评分机会卡质量
4. 计算质量指标
5. 输出最优参数组合
6. 回写 configs/scoring_weights.yaml 和 category strategy
```

---

## 10. 关键工程原则

### 10.1 Search as Code 原则

所有搜索策略必须可代码化、可复现、可审计。

```text
不要只保存结果，要保存搜索过程。
不要只保存结论，要保存证据链。
不要只靠 LLM 推理，要用代码完成确定性计算。
不要把平台采集耦合进主流程，要通过 adapter 解耦。
```

### 10.2 Evidence-first 原则

每张机会卡必须回答：

```text
这个机会来自哪里？
有多少样本支持？
哪些平台支持？
有没有销量证据？
有没有评论痛点？
有没有内容互动？
有没有供应链可做性？
有哪些反证或风险？
下一步应该验证什么？
```

### 10.3 可扩展原则

后续扩展到其他类目时，只应该修改：

```text
configs/category_xxx.yaml
领域词典
平台数据输入
评分权重
```

不应该大改 pipeline 主流程。

---

## 11. Definition of Done

AI-coding 工具完成任务后，必须满足：

```text
[ ] 项目可以本地安装和运行
[ ] CLI 命令可以跑通完整 pipeline
[ ] 有样本数据
[ ] 有单元测试和 smoke test
[ ] 输出 opportunity_cards.md
[ ] 输出 opportunity_cards.json
[ ] 输出 evidence_pack.json
[ ] 每张机会卡包含证据、评分、动作建议、风险
[ ] 低质量数据会被过滤并记录原因
[ ] 重复数据会被去重并记录报告
[ ] gap_detector 可以生成补充搜索词
[ ] scoring 逻辑可配置
[ ] README 写清楚如何运行
```

---

## 12. AI-coding 执行提示词

可以把下面这段直接交给 AI-coding 工具：

```text
请根据本 MD 文档实现一个 Python 项目 opportunity-agent。

优先完成 Phase 1：本地 MVP，可运行闭环。

要求：
1. 按文档中的目录结构创建项目。
2. 使用 Python 3.11+、Pydantic、Typer、Pandas、pytest。
3. 不依赖真实平台抓取，先用 data/raw/*.jsonl 样本数据跑通。
4. 实现完整 pipeline：关键词生成、多源导入、过滤、去重、归一化、结构化抽取、聚类、缺口检测、回补关键词生成、评分、机会卡输出。
5. 输出 outputs/opportunity_cards.md、outputs/opportunity_cards.json、outputs/evidence_pack.json。
6. 补齐 tests 中列出的测试。
7. 代码要模块化，Collector、Extractor、Verifier、Renderer 都要可替换。
8. 所有评分和阈值都要从 YAML 配置读取。
9. README 中写清楚安装、运行、测试命令。
10. 不实现任何绕过平台风控、验证码、登录限制或私有 API 逆向的逻辑。

完成后请运行：
pytest
python -m opportunity_agent.cli run --config configs/category_desktop_mat.yaml

并确认输出文件存在且至少生成 3 张机会卡。
```

---

## 13. 预期首版机会卡示例

```markdown
## 机会 1：有娃家庭的免洗防污硅胶餐桌垫

### 1. 机会结论

- 类目：桌垫
- 场景：餐桌 / 儿童学习桌
- 人群：有娃家庭 / 宝妈
- 核心痛点：洒汤洒油、孩子画画弄脏、普通桌布难清洗
- 推荐产品方向：无味硅胶防水防油免洗桌垫，可裁剪，不翘边
- 建议价格带：39-79 元
- 置信度：high
- 综合分：0.82

### 2. 核心卖点建议

- 一擦即净
- 无味安全
- 防水防油
- 不翘边
- 可裁剪适配儿童桌 / 餐桌

### 3. 证据摘要

小红书内容中“有娃家庭”“免洗”“一擦干净”反复出现；淘宝样本中儿童学习桌防污桌垫销量较高；评论中用户明确反馈“画画弄脏也能擦掉”，但也出现“有味道”“翘边”等风险点。

### 4. 建议动作

1. 商品侧：重点开发无味硅胶、防污、防水、防油、不翘边版本。
2. 内容侧：围绕“孩子吃饭/画画弄脏，一擦就干净”制作真实买家秀。
3. 搜索侧：布局“儿童学习桌垫 防污”“有娃家庭 餐桌垫 免洗”等长尾词。
4. 供应链侧：优先验证无味、边缘服帖、可裁剪三个工艺指标。
```
