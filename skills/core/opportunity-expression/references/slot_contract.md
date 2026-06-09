# Slot Contract — opportunity-expression

This document is the contract between the seven execution brief skills and
opportunity-expression. Each row says: "if a brief slice contains this
pointer, opportunity-expression resolves it against this upstream
document/index."

## Resolver routing

| ptr sourceField prefix          | upstream document                                            | indexed by               |
|---------------------------------|--------------------------------------------------------------|--------------------------|
| `demand_signals.*`              | `reasoning/demand_signals.json`                              | `demandSignals[].signalId` |
| `visual_hypotheses.*`           | `reasoning/visual_hypotheses.json`                           | `visualPromises[].promiseId` |
| `shelf_fit_report.*`            | `reasoning/shelf_fit_report.json`                            | `shelfFitSignals[].signalId` |
| `candidate_opportunity_cards.*` | `insight/candidate_opportunity_cards.json`                   | `candidateOpportunityCards[].opportunityId` |
| `client_opportunity_policy.<ruleId>.*` | `strategy/resolved_parameter_pack.json#clientOpportunityPolicy.policyRules[]` | `ruleId`               |
| `client_opportunity_policy.<other>...`  | `strategy/resolved_parameter_pack.json#clientOpportunityPolicy`               | dotted-path walk        |

Sub-paths after the bucket+id pair are walked field-by-field. Array
indexing uses the `name[idx]` form (e.g. `visualPromises[0].promise`).

Multi-source: a sourceField containing ` + ` is split positionally and each
segment is resolved against the matching `sourceRefs[i]`. The resulting
`value` is a list of partial values plus a `resolvedSegments[]` trace.

## Per-skill slot contract

| skillId                | scope       | required slots                                                  | optional slots                                |
|------------------------|-------------|-----------------------------------------------------------------|-----------------------------------------------|
| `title-optimizer`      | scenario    | firstScreen.headlinePtr, firstScreen.sublinePtr, firstScreen.keyTerms, renderEnums | firstScreen.objectionHookPtr |
| `main-image-spec`      | scenario    | firstScreen.proofAssetPtr, firstScreen.headlinePtr, firstScreen.keyTerms, shotList | —                                             |
| `detail-page-builder`  | scenario    | detailPageBlocks[].contentPtr, detailPageBlocks[].requiredAssets | shelfRepair.directives                        |
| `video-storyboard`     | scenario    | shotList, firstScreen, renderEnums                              | contentVariants                               |
| `content-script`       | scenario    | contentVariants[].contentPtr, firstScreen, renderEnums          | —                                             |
| `link-fission-planner` | opportunity | linkFissionHints.recommendedDimensions[].splitExamplesPtr, linkFissionHints.guardrailsPtr | linkFissionHints.fissionRuleRef |
| `new-product-validation` | opportunity | newProductHypothesis.directionPtr, newProductHypothesis.demandBasisPtr, newProductHypothesis.shelfGapPtr | newProductHypothesis.validationNeeds, recommendedPath |

## Resolve statuses

| status              | meaning                                                                  |
|---------------------|--------------------------------------------------------------------------|
| `ok`                | Field resolved verbatim from the upstream document.                       |
| `field_unresolved`  | The bucket+ref were found, but the requested sub-path does not exist.     |
| `ref_unknown`       | The upstream bucket exists but the sourceRef is not present in its index. |
| `ptr_empty`         | The slot was a ptr but `sourceField` is empty / null.                     |

## Downgrade policy

Within a `ready` item, if every non-empty ptr fails to resolve, the item is
downgraded to `blocked` and a reason of the form
`expression slots unresolved: <field1>, <field2>, ...` is appended to
`blockedReasons`. The originating brief stays unchanged.