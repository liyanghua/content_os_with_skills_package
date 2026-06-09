# Cross-category Validation

验证目标：同一套 skill 本体不变，只替换 `CategoryProfile` 和 `ParameterPack`。

## 样例

```text
wig_category_profile.example.json
wig_parameter_pack.example.json
children_desk_mat_category_profile.example.json
children_desk_mat_parameter_pack.example.json
```

## 验收规则

- 不修改任何 `SKILL.md`。
- 只替换类目 profile 和参数包。
- 输出仍走同一条链路：采集、证据、专业判断、洞察、机会卡、评分 gate。
- 视觉承诺必须按各自类目解释。
- gate 和权重能体现类目差异。

## 差异示例

```text
假发：视觉一致性和视觉证明更重要。
儿童桌垫：安全、材质、尺寸和合规证明更重要。
```