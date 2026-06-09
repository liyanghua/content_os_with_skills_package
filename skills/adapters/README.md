# Skill Manifest Adapters

纯 stdlib 实现。从 `skill_manifest.json` 派生各 runtime 所需的描述文件；单向派生，不回写 manifest。

## 目录

```
adapters/
├── manifest_io.py                   # 共享：加载/校验/YAML/frontmatter/占位符
├── hermes_loader.py                 # Hermes Agent frontmatter + activation 快照
├── openclaw_loader.py               # OpenClaw YAML 工具描述
├── validate_skill_manifests.py      # 跨仓校验：contract 引用/重复 skillId
└── README.md                        # 本文档
```

## Manifest 是单一事实源

```text
skill_manifest.json       机读：调度、IO、契约、runtime hints
SKILL.md                  人读：场景、流程图、提示词、guardrail 解释
openclaw.yaml             派生：OpenClaw 工具挂载与权限声明
_generated_activation.md  派生：所有 skill 的 activation 汇总快照
```

**适配器行为：**
- `hermes_loader --apply` 更新 SKILL.md frontmatter 的 name/version/tags/related_skills，保留人工 description/author
- `openclaw_loader --apply` 生成/覆盖 `openclaw.yaml`
- 两者都不修改 `skill_manifest.json`

## 快速使用

```bash
cd content_os/skills/adapters

# 检查全仓 Hermes frontmatter 漂移（不写文件）
python3 hermes_loader.py --check

# 应用 Hermes frontmatter 更新 + 生成 activation 快照
python3 hermes_loader.py --apply

# 检查单个 skill
python3 hermes_loader.py --skill title-optimizer --check

# 生成/更新所有 openclaw.yaml
python3 openclaw_loader.py --apply

# 跨仓校验：contract 引用、重复 skillId、stage 枚举
python3 validate_skill_manifests.py
```

## 校验规则

### manifest_io.validate_manifest（结构校验）

- `schemaVersion` 必须 `0.1.0`
- `skillId` 必须等于目录名（`skills/<group>/<skillId>/skill_manifest.json`）
- `skillGroup` 必须在枚举：core / reasoning / strategy / execution / memory / sandbox / onboarding / orchestrator / adapters
- `stage` 必须在枚举：L0.protocol / L1.collection / L1.evidence / L2.reasoning / L2.aggregation / L3.strategy_overlay / L4.score_gate / L5.execution_blueprint / L5.handoff / L5.execution / L6.memory / L6.sandbox / L7.orchestrator
- `version` 建议 semver
- `summary` 必填，建议 ≤120 字符
- `inputs[].alias` 必填；`inputs[].required` 建议明确声明
- `inputs[].pathScope` 必须在枚举：run-scoped / tenant-scoped / repo-scoped / external
- `pathScope=tenant-scoped` 要求 `tenantAware=true`
- `outputs[].relativePath` 必填
- `scripts[].entry` 必须指向存在的文件
- `scripts[].args[]` 中的占位符 `{xxx}` 必须在 `inputs[].alias` 或 `KNOWN_PLACEHOLDERS` 中
- `runtimeHints.hermes` 与 `runtimeHints.openclaw` 必填

### validate_skill_manifests（跨仓校验）

- 无重复 skillId
- `consumes[].contract` / `produces[].contract` 引用的契约名必须出现在 `shared/schemas.md` 中（否则 warn）

## 占位符

manifest 的 `scripts[].args[]` 可用占位符：

| 占位符 | 含义 | 解析方 |
| --- | --- | --- |
| `{artifactRoot}` | 本次分析产物根 | 编排器传入 |
| `{tenantId}` / `{tenantRoot}` | 当前租户标识/目录 | 编排器推断或传入 |
| `{categoryId}` / `{categoryRoot}` | 品类标识/目录 | 同上 |
| `{repoRoot}` | content_os 仓库根 | 环境探测 |
| `{ruleDictPath}` | `skills/onboarding/templates/policy_rule_dictionary.template.json` | 硬编码 |
| `{tenantManifestPath}` | `tenants/<tenantId>/tenant_manifest.json` | 拼接自 tenantId |
| `{<inputAlias>}` | 对应 `inputs[]` 中声明的 alias | manifest 内引用 |
| `{<inputAlias>Path}` | type=path 的 input 自动派生 `<alias>Path` | 同上 |

**未识别的占位符会触发 manifest_io 校验错误，禁止静默回填空串。**

## Hermes Frontmatter 派生

`hermes_loader.py` 从 manifest 派生/校验 SKILL.md frontmatter 的以下字段：

```yaml
name: <skillId>
description: <manifest.longDescription || existing.description || manifest.summary>
version: <manifest.version>
author: <existing.author || "Content OS">
license: <manifest.license || existing.license || "Proprietary">
platforms: <manifest.platforms || ["macos", "linux"]>
metadata:
  hermes:
    tags: <runtimeHints.hermes.tags || manifest.tags>
    related_skills: <runtimeHints.hermes.relatedSkills || manifest.relatedSkills>
```

**保留字段：**
- `description`：若 manifest 无 `longDescription`，保留现有人工描述；只在两者都缺时回退到 summary
- `author`：保留现有值（如 "Sky Tree Team"），缺省才填 "Content OS"

**不修改字段：**
- SKILL.md body（提示词、流程图、guardrail）
- 现有 frontmatter 的其他自定义字段

`--apply` 模式额外生成 `skills/industry-opportunity-brain/references/_generated_activation.md`，按 stage 分组展示所有 skill 的 `runtimeHints.hermes.activationHints[]`。该文件是镜像快照，**不替代** 手写的 `activation_matrix.md`（后者保留为路由叙述的事实源）。

## OpenClaw YAML 派生

`openclaw_loader.py` 生成/覆盖 `<skill>/openclaw.yaml`：

```yaml
tool: <runtimeHints.openclaw.toolName || skillId>
description: <manifest.summary>
entry: <scripts[0].entry>
args: <scripts[0].args[]>
timeout: <scripts[0].timeoutSec || 60>
permissions:
  fs: <runtimeHints.openclaw.permissions.fs || ["read"]>
  net: <runtimeHints.openclaw.permissions.net || []>
workingDir: /<runtimeHints.openclaw.workingDirScope || "run">
mounts:
  - source: <derived from inputs[].pathScope>
    target: /tenant | /repo | /artifact
    mode: ro | rw
contracts:
  consumes: [<consumes[].contract>]
  produces: [<produces[].contract>]
```

**Mounts 推断规则：**
- `pathScope=tenant-scoped` → `{tenantRoot}:/tenant:ro`
- `pathScope=repo-scoped` → `{repoRoot}:/repo:ro`
- `pathScope=run-scoped` → `{artifactRoot}:/artifact:rw`
- `pathScope=external` → 不自动挂载

重复 target 去重；多个 input 共享同一 pathScope 时只挂载一次。

## 退出码

| 工具 | 退出码 | 含义 |
| --- | --- | --- |
| hermes_loader --check | 0 | 无漂移 |
| | 1 | 检测到漂移（frontmatter 与 manifest 不一致） |
| | 2 | manifest 结构错误 |
| hermes_loader --apply | 0 | 更新完成（0 或 N 个文件） |
| | 2 | manifest 结构错误，未应用任何更新 |
| openclaw_loader --check | 0 | 无漂移 |
| | 1 | openclaw.yaml 与 manifest 不一致 |
| | 2 | manifest 结构错误 |
| openclaw_loader --apply | 0 | 更新完成 |
| | 2 | manifest 结构错误 |
| validate_skill_manifests | 0 | 全部校验通过 |
| | 1 | 仅警告（如 contract 未在 schemas.md 中声明） |
| | 2 | 存在错误（如重复 skillId / 未知 stage） |

## 集成到 CI

```bash
#!/usr/bin/env bash
# content_os/.github/workflows/validate-skills.yml
set -e

cd content_os/skills/adapters

# 1. 跨仓校验
python3 validate_skill_manifests.py

# 2. 检查 Hermes frontmatter 漂移
python3 hermes_loader.py --check

# 3. 检查 openclaw.yaml 漂移
python3 openclaw_loader.py --check

echo "✓ all skill manifests valid and adapters in sync"
```

## 维护新 Skill

1. **创建 skill 目录 + manifest**：
   ```bash
   mkdir -p skills/<group>/<new-skill-id>
   cp skills/shared/skill_manifest.template.json skills/<group>/<new-skill-id>/skill_manifest.json
   ```

2. **填写 manifest 必填字段**：
   - `skillId`、`skillGroup`、`stage`、`summary`、`version`、`owner`
   - `inputs[]` / `outputs[]`（至少一个 output）
   - `scripts[]`（可空，spec-only skill 不需要）
   - `runtimeHints.hermes` / `runtimeHints.openclaw`

3. **创建 SKILL.md**：
   ```bash
   echo "---" > skills/<group>/<new-skill-id>/SKILL.md
   echo "name: <skillId>" >> skills/<group>/<new-skill-id>/SKILL.md
   echo "---" >> skills/<group>/<new-skill-id>/SKILL.md
   echo "" >> skills/<group>/<new-skill-id>/SKILL.md
   echo "# <Skill Title>" >> skills/<group>/<new-skill-id>/SKILL.md
   ```

4. **派生 frontmatter + openclaw.yaml**：
   ```bash
   python3 hermes_loader.py --skill <new-skill-id> --apply
   python3 openclaw_loader.py --skill <new-skill-id> --apply
   ```

5. **校验**：
   ```bash
   python3 validate_skill_manifests.py
   ```

## 修改 Manifest Schema

1. 更新 `manifest_io.py` 中的 `SCHEMA_VERSIONS_SUPPORTED` / `SKILL_GROUPS` / `STAGES`
2. 更新 `shared/manifest_schema.md` 文档
3. 更新两个 loader 的派生逻辑（如新增 runtimeHints 字段）
4. 回归：`python3 validate_skill_manifests.py`

## 常见问题

**Q：为什么不用 PyYAML？**  
A：content_os 是跨项目仓库，不能假定所有消费者都装 PyYAML。manifest_io 实现了 emit/parse YAML 的子集（scalars、flow lists、block maps、list of maps），足以派生 SKILL.md frontmatter 和 openclaw.yaml。

**Q：hermes_loader --apply 会覆盖我手写的 SKILL.md 内容吗？**  
A：不会。它只更新 frontmatter 中 loader 负责的字段（name/version/tags/related_skills）；body（提示词）和 description/author 若已存在则保留。

**Q：openclaw.yaml 可以手动编辑吗？**  
A：可以，但下次 `openclaw_loader --apply` 会覆盖。如果你需要自定义，应修改 manifest 的 `runtimeHints.openclaw` 或 `scripts[].args`，让 loader 派生正确内容。

**Q：为什么 activation_matrix.md 和 _generated_activation.md 同时存在？**  
A：`activation_matrix.md` 是人工维护的路由叙述（"帮我找机会" → 哪条链路），编排器据此调度；`_generated_activation.md` 是自动汇总的 activation hints 快照，用于审查所有 skill 的元数据是否一致。两者互补，后者不取代前者。

**Q：可以在 manifest 里引用外部脚本吗？**  
A：`scripts[].entry` 必须指向 skill 目录下已存在的文件。如果需要共享逻辑，创建 `skills/<group>/_shared/` 并让各 skill 的 entry 脚本 import；或者把共享脚本复制到各 skill（trade-off：一致性 vs 解耦）。

**Q：为什么 title-optimizer 的 manifest 里有 `(implicit)` argName？**  
A：表示该 input 不从命令行传入，而是脚本自动从 `--artifact-root` 推断路径读取（如 `blueprints/execution_blueprint.json`）。loader 不校验 `(implicit)` 的占位符，因为它不出现在 args[] 中。

**Q：新增 stage 枚举怎么办？**  
A：修改 `manifest_io.py` 的 `STAGES` set，更新 `shared/manifest_schema.md` 文档，然后 `validate_skill_manifests.py` 会立即检测所有 manifest 的 stage 合法性。

**Q：如何批量更新所有 skill 的 runtimeHints？**  
A：写个 Python 脚本 iterate `iter_manifests()`，修改 dict，`json.dump()` 回写即可。manifest 是结构化 JSON，允许程序化批量修改；派生物（frontmatter/openclaw.yaml）由 loader 自动同步。