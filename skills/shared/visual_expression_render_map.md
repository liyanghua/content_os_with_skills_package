# Visual Expression Render Map

`visualExpressionPolicy` 与 blueprint 中 `mustShow / mustAvoid / scenePresets / hookPattern` 等字段只允许出现枚举键。机器源表是 `visual_expression_render_map.json`，本文件是人读镜像说明，供 expression 层理解渲染语义。

> Source of truth：`visual_expression_render_map.json`
> 消费方：execution/* 七剑客（title-optimizer / main-image-spec / detail-page-builder / video-storyboard / content-script / link-fission-planner / new-product-validation）

## 命名约定

```text
枚举键           camelCase 或 snake_case 二选一统一；本表统一 snake_case
分类前缀         shelf_ / content_ / shot_ / hook_ / scene_ / register_ / claim_
品类无关原则     不允许出现品类语言；如确需品类语言，登记到 categories/<id>/visual_taxonomy.override.json
租户专属术语     登记到 tenants/<id>/overrides/visual_taxonomy.override.json
```

## 通用枚举（行业默认）

### shotList / mustShow（货架与内容共用）

```text
shot_white_background        白底干净构图
shot_close_up                近距离细节特写
shot_before_after            使用前后对比
shot_real_use_scene          真实使用场景
shot_size_reference          尺寸/规格参照
shot_packaging_unbox         包装与开箱
shot_material_macro          材质宏观特写
shot_proof_review            真实评价/口碑证明
shot_step_by_step            分步骤演示
shot_failure_alternative     失败/替代方案对比
```

### hookPattern（前 3 秒钩子）

```text
hook_pain_resonance          痛点共鸣开场
hook_before_after            反差对比开场
hook_question_trap           设问引发好奇
hook_stat_shock              数字/反常识冲击
hook_persona_callout         人设标签直呼受众
```

### scenePresets

```text
scene_morning_rush           早高峰赶时间
scene_business_trip          出差/差旅
scene_date_prep              约会/外出准备
scene_living_room_evening    晚间居家
scene_office_focus           办公专注
scene_kid_homework           陪娃学习
scene_kitchen_quick          厨房快做饭
scene_outdoor_camping        户外露营
```

### audience anchor voices

```text
voice_self_talk              第一人称自述
voice_peer_talk              同辈安利
voice_expert_talk            专业人士背书
voice_kol_demo               达人演示
```

### language register

```text
register_casual_zh_cn        生活化中文
register_neutral_zh_cn       中性表达
register_pro_zh_cn           专业向中文
```

### mustAvoid / claim

```text
claim_medical_promise        医疗承诺
claim_permanent_effect       永久效果保证
claim_misleading_compare     误导性对比
claim_unverified_data        未经验证数据
claim_personal_attribution   贬损人身/外貌
```

## 货架侧专属

### detailPage modules

```text
detail_block_selling_proof   卖点证明
detail_block_material_struct 材质/结构说明
detail_block_objection_q     顾虑回答
detail_block_review_proof    评价证明
detail_block_compatibility   兼容/适配说明
detail_block_after_sales     售后承诺
```

### sku differentiation dimensions（链接裂变维度）

```text
dim_keyword                  词
dim_price                    价
dim_image                    图
dim_audience                 人
dim_scene                    场
dim_selling_point            性
```

### compliance

```text
caption_platform_compliant   平台合规字幕
forbidden_phrases_default    平台默认禁词
```

## 内容侧专属

### painPoint frame

```text
frame_pain_point_open        痛点开场帧
frame_promise_proof          承诺-证明帧
frame_user_voice_overlay     用户原话覆叠
frame_solution_demo          方案演示帧
```

## 字段使用规则

```text
1. blueprint / parameter_pack 资产里只允许出现 "枚举键" 字符串
2. 中文短语只在 expression 层渲染时按本表翻译
3. 找不到对应键时：
   - 渲染降级为枚举键原值
   - 同时把 (skill, key) 记到 materialGaps[].gapType=render_map_missing
   - 不允许 expression 自己造短语
4. 租户/品类需要新增枚举：
   - 在 categories/<id>/visual_taxonomy.override.json 或 tenants/<id>/overrides/visual_taxonomy.override.json 登记
   - 资产格式同 onboarding/templates/visual_taxonomy.template.json
   - resolver 把 override 表合并进 render_map 副本，行业表本身不动
```

## 跨品类扩展指引

```text
新品类常见情况          做法
品类有专门镜头需求       categories/<id>/visual_taxonomy.override.json 增 shot_*
品类有专门钩子模式       同上 增 hook_*
品类有合规雷区           tenants/<id>/overrides/visual_taxonomy.override.json 增 claim_*
品类语言要直接出文案     不允许；该走 expression 层模板而不是渲染表
```

## 验收

```text
[ ] 所有 blueprint/visualExpressionPolicy 字段值均能在本表（含 override）找到键
[ ] expression 输出文本不再出现 "shot_*"/"hook_*" 等枚举键字面量
[ ] materialGaps[].gapType=render_map_missing 在缺键时被正确记录
[ ] 行业默认表本身不出现任何品类专有语言（"假发 / 高颅顶 / 网底" 等）
```
