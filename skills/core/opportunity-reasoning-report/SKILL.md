---
name: opportunity-reasoning-report
description: "Use after opportunity-action-plan and opportunity-expression to compose a static business-readable opportunity reasoning card report. It separates fact, reasoning, and expression layers and emits a machine-readable card graph plus Markdown/HTML without changing evidence, scores, gates, or actions."
version: 0.1.0
author: "Content OS"
license: Proprietary
platforms: [macos, linux]
metadata:
  hermes:
    tags: [content-os, opportunity-reasoning, static-report]
    related_skills: [opportunity-card, opportunity-score-gate, opportunity-execution-blueprint, opportunity-action-plan, opportunity-expression]
---

# Opportunity Reasoning Report

## Position in the Chain

```text
insight-report                    -> insight/candidate_opportunity_cards.json
opportunity-score-gate            -> opportunity/score_gate_result.json
opportunity-execution-blueprint   -> blueprints/execution_blueprint.json
opportunity-action-plan           -> opportunity/opportunity_action_plan.json
opportunity-expression            -> expression/<skillId>_expression.json
optional social persona segments  -> insight/social_persona_segments.json
                                          ↓
opportunity-reasoning-report      -> opportunity/reasoning_card_report.json
                                  -> opportunity/reasoning_card_report.md
                                  -> opportunity/reasoning_card_report.html
optional polish layer             -> opportunity/reasoning_card_report_polished.json
                                  -> opportunity/reasoning_card_report_polished.md
                                  -> opportunity/reasoning_card_report_polished.html
```

## What It Does

This skill composes the existing opportunity chain into a static card report for business review.

The default Markdown/HTML view is V2 business presentation:

- scenario card: who, trigger, use context, constraints, desired outcome, proof standard
- opportunity card: what the opportunity is, how it emerged, why it is worth doing, and which gaps make it actionable
- action cards: deduplicated execution themes with target objects, concrete steps, source path, gap solved, and validation metric

Demand, trend, visual promise, user facts, competitor facts, own facts, metrics, and GAPs remain in the underlying `cards[]/edges[]` graph, but they are summarized into the scenario/opportunity/action narrative instead of being rendered as a visible card wall.

The default view must be business-readable. It uses `skills/shared/opportunity_report_render_map.json` plus `skills/shared/visual_expression_render_map.json` to translate execution enum tokens such as `hook_*`, `shot_*`, `detail_block_*`, and `dim_*` into human-facing labels. Raw refs, enum keys, signal ids, gap ids, handoff ids, and pointers stay only in the JSON graph and folded technical trace.

If `insight/social_persona_segments.json` exists, the builder treats it as optional fact-layer input. It creates `persona_fact` cards and injects persona summaries into the scenario and opportunity presentation, but it never changes scores, rankings, gates, blueprints, action statuses, or handoff decisions.

It separates:

- fact layer: user, competitor, own, and metric facts
- reasoning layer: scenario, demand, trend, visual promise, opportunity, and GAP cards
- expression layer: action cards and execution-expression readiness

It also emits a deterministic card graph with node/edge semantics so a future canvas can reuse the same structure.

## Business Brief Principles

`business_brief.html` is the final business reading entry. It is not an
engineering trace report. `reasoning_card_report.html` and
`reasoning_canvas_report.html` remain the engineering validation and source
trace surfaces.

The business brief keeps the fact, reasoning, and expression layers separate:

- fact layer provides evidence only
- reasoning layer forms opportunities, scores, GAPs, action states, and optional opportunity vectors
- expression layer rewrites business language only, without changing scores, rankings, GAPs, or action-plan status

The top opportunity overview must use a business opportunity-theme heading
instead of a generic numbered heading, then structure the card as category,
applicable scenario, persona, pain statement, opportunity strength, and
opportunity framework. Persona describes the user segment only; pain statement
describes the user's friction, concern, or failed task.

The visible business brief defaults to opportunities with score >= 70. Lower
scored opportunities remain in `business_brief.json` with
`visibleInBusinessBrief=false` and `hiddenReason=score_below_threshold`, but
HTML/Markdown should not render their candidate or duplicate-variant bodies.
This threshold is a current business default and can be made configurable later.

Action cards must be productized business cards. Target objects should render
as product cards when product data is available. The default action rationale
must be action-specific, not copied from the opportunity card. It should explain
the action-specific reason first, then pain solved, competitive gap, current
own-product coverage, optimized coverage, what data is still needed, what
analysis is required, what can be done now, and what boundary prevents packaging
the action as complete.

Detail-page actions can draft a proof sequence first, but a complete plan
requires own and competitor detail-page teardown and a 9-image / 9-module proof
order. Content-script actions can draft a script framework, but the formal
script requires content material, opening hook, proof shots, user voice,
purchase-entry, and CTA evidence. Link-fission actions must output a concrete
fission checklist in the visible format "fission basis + how to do it", not
old wording such as "variable value". New-product or change-product validation
must stay as a hypothesis until sample/SKU,
review/refund/repurchase, competitor teardown, and validation-plan data are
available.

Action targets must distinguish execution objects from reference objects.
Own products, links, SKU groups, scripts, or proof tasks can be execution
objects. Competitors and own high-selling products are benchmarks only unless
the upstream artifact explicitly marks them as the owned execution object. If
every action card shows the same mixed product set, the business brief has not
completed expression-layer targeting.

Reverse evidence must be concrete. Do not render abstract phrases such as
"own shelf conversion weakness" without naming the affected own products,
available metrics, benchmark products, missing diagnostics, and the next
comparison to run. Visual proof gaps must expand into dispatchable proof
tasks: try-on before/after, hairline/net/edge close-ups, thickness/breathability
or craft details, color transition, real reviews, buyer photos, and purchase
concern answers.

`optimizationDirection` stays in JSON for machine review. HTML/Markdown should
not render a standalone "reverse evidence and optimization direction" block
when it only repeats proof todos, execution boundaries, or the opportunity
framework. Opportunity-detail decision rows should merge duplicate judgment and
recommended-action text into one business conclusion row.

The business brief must not render action trace graphs, raw node/edge/source
refs, handoff ids, gap ids, signal ids, or technical enum keys. Action trace
graphs stay in the canvas view and JSON source of truth.

For the full product rules, see:

```text
docs/specs/opportunity_business_brief_spec.md
```

## Optional Polish Layer

The deterministic builder does not call an LLM. If the user wants a more polished business report, run the separate polish script after the deterministic report has been generated:

```bash
python3 skills/core/opportunity-reasoning-report/scripts/polish_opportunity_reasoning_report.py \
  --artifact-root <artifactRoot> \
  --provider fake

python3 skills/core/opportunity-reasoning-report/scripts/validate_polished_opportunity_reasoning_report.py \
  --artifact-root <artifactRoot>
```

The polish layer may rewrite wording from `presentationViewV2`, but it must not add opportunities, facts, actions, metrics, products, scores, rankings, or GAPs. It writes separate `*_polished.*` files and records `sourceReportRef`, `inputDigestHash`, `polishPromptVersion`, `provider`, and `model`.

Real LLM polish uses OpenAI-compatible chat completions:

```bash
# Qwen via DashScope compatible mode. Requires DASHSCOPE_API_KEY.
python3 skills/core/opportunity-reasoning-report/scripts/polish_opportunity_reasoning_report.py \
  --artifact-root <artifactRoot> \
  --provider qwen \
  --model qwen3.7-max

# DeepSeek compatible mode. Requires DEEPSEEK_API_KEY.
python3 skills/core/opportunity-reasoning-report/scripts/polish_opportunity_reasoning_report.py \
  --artifact-root <artifactRoot> \
  --provider deepseek \
  --model deepseek-v4-pro
```

`--model`, `--base-url`, and `--api-key-env` can override defaults for accounts that expose a different model id, for example a newer DeepSeek model alias. The real LLM prompt receives only `presentationViewV2`, not the full technical graph, and the merge step preserves opportunity/action counts, action titles, statuses, target objects, and source paths.

## What It Does Not Do

- The deterministic builder does not call an LLM.
- Does not change opportunity score, ranking, gate, evidence strength, or action status.
- Does not use social persona data to re-rank or re-gate opportunities.
- Does not hard-code default visible report strings in the builder when a render-map label exists.
- Does not treat trend as demand.
- Does not treat visual promise as demand proof.
- Does not convert content heat directly into strong demand.

## Run

```bash
python3 skills/core/opportunity-reasoning-report/scripts/build_opportunity_reasoning_report.py \
  --artifact-root <artifactRoot>

python3 skills/core/opportunity-reasoning-report/scripts/validate_opportunity_reasoning_report.py \
  --artifact-root <artifactRoot>
```

## Outputs

```text
opportunity/reasoning_card_report.json
opportunity/reasoning_card_report.md
opportunity/reasoning_card_report.html
opportunity/reasoning_card_report_polished.json  # optional
opportunity/reasoning_card_report_polished.md    # optional
opportunity/reasoning_card_report_polished.html  # optional
```

Optional input:

```text
insight/social_persona_segments.json  # optional SocialPersonaSegments fact input
```

## Opportunity Insight Report

When the P1/P2 chain has produced `opportunity_standard_gate` and action quality
artifacts, this skill can render a deterministic opportunity insight report:

```text
opportunity/opportunity_insight_report.json
opportunity/opportunity_insight_report.md
opportunity/opportunity_insight_report.html
```

This report explains:

- which scene candidates passed or failed the five-factor opportunity gate;
- why a low optimizer score should remain `data_needed`;
- which evidence gaps block formal opportunity promotion;
- which action candidates are already verifiable and which need data.

Run:

```bash
python3 skills/core/opportunity-reasoning-report/scripts/build_opportunity_insight_report.py \
  --artifact-root <artifactRoot>

python3 skills/core/opportunity-reasoning-report/scripts/validate_opportunity_insight_report.py \
  --artifact-root <artifactRoot>
```

## E2E Direct Business Brief

For new-category E2E validation, when the standard opportunity gate has no
formal opportunity but does have `data_needed` opportunity candidates, use the
direct P1/P2 renderer:

```bash
python3 skills/core/opportunity-reasoning-report/scripts/build_e2e_business_brief.py \
  --artifact-root <artifactRoot>

python3 skills/core/opportunity-reasoning-report/scripts/validate_e2e_business_brief.py \
  --artifact-root <artifactRoot>
```

It renders:

- candidate opportunity cards instead of pretending they are formal opportunities;
- ready/proof-ready action cards from P2 action quality;
- link fission as `裂变依据 + 做法`, not old variable-table wording.

## Guardrails

- Every card must have stable `id/type/title/summary/sourceRefs/confidence/status`.
- Every edge must connect existing cards and use a known relation type.
- Default HTML/Markdown render only the V2 scenario/opportunity/action presentation.
- Trend and visual-promise cards cannot directly convert to actions.
- Visual-promise cards cannot validate demand.
- A blocked action must have an incoming GAP `blocks` edge.
- Presentation action cards must be deduplicated by business theme.
- Technical refs stay in the folded technical trace of HTML/Markdown.
- Default visible HTML/Markdown must not expose engineering tokens such as `hook_`, `shot_`, `detail_block_`, `sourceRef`, `handoffId`, `gapId`, `scenarioRef`, or `scoreSnapshotRef`.
- Social persona segments can enrich fact and presentation cards only; they cannot alter the upstream reasoning chain.
- The optional polish layer can only rewrite text from `presentationViewV2`.
