# Next Steps

Recommended next task after review:

1. `TP-E2E-3g：Category-aware Business Brief Validator`
   - Make proof-standard checks category-aware.
   - Remove wig-specific required labels from entryway-mat validation.
   - Add old-category term leakage as a blocking validator rule across JSON/MD/HTML.

2. `TP-E2E-3h：Direct P1/P2 Opportunity Brief Rendering`
   - Render opportunity details directly from optimizer + action quality outputs.
   - Stop depending on missing legacy reasoning-card/action-plan refs for new-category brief structure.

3. `TP-E2E-3i：Action-specific Evidence Tightening`
   - Reduce `actionEvidenceOverlapRate`.
   - Raise `actionSpecificityRate` above the target threshold.
   - Split opportunity evidence and action-specific evidence in both data and display.

4. `TP-E2E-3a：Data-driven Emergent Lane Discovery`
   - Use the now-populated content/comment/persona/fact layer to derive emergent lanes from real data.

Manual review focus for this run:

- Check `projects/entryway-mat/opportunity_tasks/e2e_201829521/collection/raw_data_manifest.json`.
- Check `projects/entryway-mat/opportunity_tasks/e2e_201829521/insight/social_persona_segments.json`.
- Check `projects/entryway-mat/opportunity_tasks/e2e_201829521/insight/opportunity_optimization_result.json`.
- Check `projects/entryway-mat/opportunity_tasks/e2e_201829521/opportunity/business_brief.html`.
- Decide whether to proceed to `TP-E2E-3g` or `TP-E2E-3h` first.
