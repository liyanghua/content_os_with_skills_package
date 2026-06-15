# Gap To Target

## Gap 1：Clean Persona Context Is Too Thin

Actual:

```text
cleanCoreNeeds = []
cleanScenes = []
cleanPurchaseBarriers = []
cleanKeywords = ["入户地垫", "玄关地垫"]
categoryRelevantHistoryNoteRate = 0.0202
```

Cause:

- The current upstream `build_social_persona_segments.py` still relies on fixed wig-oriented term maps such as `发量焦虑`, `旅行拍照`, `怕厚重`, `担心不自然`.
- TP-E2E-3a-1 only cleans and audits persona relevance; it does not rebuild category-aware labels from raw history notes.

Impact:

- TP-E2E-3a-2 can still run using direct content/comment evidence, keyword proxy and shelf proxy.
- Data-driven audience/scenario lane discovery from persona will be weak unless a follow-up rebuilds category-aware persona labels.

Blocking:

- Not blocking for safety.
- Potentially blocking for high-quality data-driven lane discovery if the goal is to let XHS persona materially shape lane names.

## Gap 2：Report Contains Filtered Old Terms By Design

Actual:

- `social_persona_segments_clean.json` has no old category terms.
- `social_persona_relevance_report.json/md` lists filtered terms such as `发量焦虑` for audit.

Impact:

- Downstream builders must consume `social_persona_segments_clean.json`, not the report, as persona context.
