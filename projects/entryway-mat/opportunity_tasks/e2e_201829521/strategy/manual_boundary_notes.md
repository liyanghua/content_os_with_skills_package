# 入户地垫人工边界记录

Run: `run-20260612-1439`  
Status: `needs_human_review`

## Own Product Boundary

Pending:

- `ownBrandNames`
- `ownShopIds`
- `ownGoodsCandidates`
- excluded internal goods / shops

Impact:

- E2E-1 can create shelf collection plan.
- E2E-3 cannot evaluate own coverage or action target objects reliably until this is confirmed.

## Competitor Boundary

Pending:

- mustIncludeCompetitors
- excludedBrands
- excludedShops
- benchmark price bands

Impact:

- E2E-1 can plan competitor discovery from DataAPI ranked goods.
- Full competitor benchmark remains `data_needed`.

## Trigger Keywords For Human Review

Bootstrap keyword set:

- 入户地垫
- 门口地垫
- 玄关地垫
- 防滑地垫
- 吸水地垫
- 刮泥地垫
- 可裁剪地垫
- 门垫家用

Review questions:

- Are these terms aligned with actual content collection intent?
- Are there tenant-specific brand, competitor, or material terms that must be added?
- Should XHS/DY content collection use the same terms or separate terms?

## Forbidden Claims

These claims require proof and must not appear as unqualified promises:

- 绝对防滑
- 绝对安全
- 环保无害
- 防火
- 老人儿童零风险
- 宠物完全安全

## Old Category Term Guard

Old category terms are forbidden outside explicit guardrail sections:

- 刘海
- 假发
- 高颅顶
- 遮白发

Current status: no leakage found in generated category artifacts outside guardrail context.
