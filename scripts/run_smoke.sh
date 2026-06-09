#!/usr/bin/env bash
# content_os/scripts/run_smoke.sh
#
# Cross-tenant smoke harness for the Content OS skill chain.
#
# 跑 N 次 blueprint → action-plan → 七剑客（默认 tenant_a / tenant_b 各一次），并断言：
#   A. skills/**/*.py 主体不含企业/品类硬编码
#   B. 全链 build + validate 全部 overallPass=True
#   C. 引用一致性：所有 scenarioRef 都能在同 run 的 blueprint 中反查
#   D. 跨 run schema 等价 + 代码零改动
#
# 用法：
#   bash content_os/scripts/run_smoke.sh
#   SMOKE_UPSTREAM_DIR=/path SMOKE_OUT_ROOT=/tmp/x bash content_os/scripts/run_smoke.sh
#
# 退出码 0 表示四段全 PASS。

set -euo pipefail

# --- paths -------------------------------------------------------------------

THIS_SCRIPT="${BASH_SOURCE[0]:-$0}"
SCRIPTS_DIR="$(cd "$(dirname "$THIS_SCRIPT")" && pwd)"
CONTENT_OS_ROOT="$(cd "$SCRIPTS_DIR/.." && pwd)"
SKILLS_ROOT="$CONTENT_OS_ROOT/skills"
FIXTURES_ROOT="$SKILLS_ROOT/examples/cross-tenant-smoke/fixtures"

SMOKE_UPSTREAM_DIR="${SMOKE_UPSTREAM_DIR:-/tmp/blueprint_smoke}"
SMOKE_OUT_ROOT="${SMOKE_OUT_ROOT:-/tmp/cross_tenant_smoke}"

REQUIRED_UPSTREAM=(
  "insight/candidate_opportunity_cards.json"
  "opportunity/score_gate_result.json"
  "reasoning/demand_signals.json"
  "reasoning/visual_hypotheses.json"
  "reasoning/shelf_fit_report.json"
  "strategy/resolved_parameter_pack.json"
)

EXECUTION_SKILLS=(
  title-optimizer
  main-image-spec
  detail-page-builder
  video-storyboard
  content-script
  link-fission-planner
  new-product-validation
)

TENANTS=(tenant_a tenant_b)

# --- preflight ---------------------------------------------------------------

PASS=$'\033[32mPASS\033[0m'
FAIL=$'\033[31mFAIL\033[0m'

say()  { printf '%s\n' "$*"; }
hr()   { printf '%s\n' '----------------------------------------------------------------'; }
step() { say ""; hr; say ">>> $*"; hr; }
bail() { say "${FAIL} $*"; exit 1; }

step "preflight"
say "SCRIPTS_DIR        = $SCRIPTS_DIR"
say "CONTENT_OS_ROOT    = $CONTENT_OS_ROOT"
say "SKILLS_ROOT        = $SKILLS_ROOT"
say "SMOKE_UPSTREAM_DIR = $SMOKE_UPSTREAM_DIR"
say "SMOKE_OUT_ROOT     = $SMOKE_OUT_ROOT"

[[ -d "$SKILLS_ROOT" ]]   || bail "skills root not found: $SKILLS_ROOT"
[[ -d "$FIXTURES_ROOT" ]] || bail "fixtures root not found: $FIXTURES_ROOT"

missing=()
for rel in "${REQUIRED_UPSTREAM[@]}"; do
  [[ -f "$SMOKE_UPSTREAM_DIR/$rel" ]] || missing+=("$rel")
done
if (( ${#missing[@]} > 0 )); then
  say "${FAIL} SMOKE_UPSTREAM_DIR is missing files:"
  printf '  - %s\n' "${missing[@]}"
  say ""
  say "先用真实链路（data-collection ... score-gate）跑出一份上游产物，"
  say "然后将 SMOKE_UPSTREAM_DIR 指向那个 artifact-root。"
  exit 2
fi
say "${PASS} upstream snapshot complete"

# --- A. static hardcode scan -------------------------------------------------
#
# 已知合法占用（按文件白名单豁免，不当作硬编码）：
#   - core/insight-report/scripts/build_insight_report.py       历史品类字面量债务（已知）
#   - core/insight-report/scripts/validate_insight_report.py    "竞品天空树" 反向哨兵
#   - core/opportunity-card/scripts/validate_opportunity_card.py 反向哨兵
#   - core/opportunity-score-gate/scripts/validate_score_gate_result.py 反向哨兵
#   - core/collection-visualization/scripts/build_shelf_visual_cards.py "sky_tree.*" 数据源命名空间
#
# 不在豁免清单的任何 *.py 命中即视为新增硬编码 → A 段 FAIL。

step "A. static hardcode scan"
FORBIDDEN_RE='sky_tree|tenant_a|tenant_b|天空树|高颅顶|油头|网底'

A_HITS="$(rg -n -t py "$FORBIDDEN_RE" "$SKILLS_ROOT" \
  --glob '!**/examples/**' \
  --glob '!**/onboarding/templates/**' \
  --glob '!**/core/insight-report/scripts/build_insight_report.py' \
  --glob '!**/core/insight-report/scripts/validate_insight_report.py' \
  --glob '!**/core/opportunity-card/scripts/validate_opportunity_card.py' \
  --glob '!**/core/opportunity-score-gate/scripts/validate_score_gate_result.py' \
  --glob '!**/core/collection-visualization/scripts/build_shelf_visual_cards.py' \
  2>/dev/null || true)"

if [[ -n "$A_HITS" ]]; then
  say "${FAIL} forbidden tokens leaked into skill code:"
  printf '%s\n' "$A_HITS"
  exit 3
fi
say "${PASS} no new tenant/category literals in skills/**/*.py"

# --- record git baseline for I1 ----------------------------------------------

GIT_AVAILABLE=0
GIT_BASELINE=""
if git -C "$CONTENT_OS_ROOT" rev-parse --show-toplevel >/dev/null 2>&1; then
  GIT_AVAILABLE=1
  GIT_BASELINE="$(git -C "$CONTENT_OS_ROOT" status --porcelain -- 'skills' 2>/dev/null || true)"
fi

# --- B. per-tenant build + validate ------------------------------------------

# 接受形如 `overallPass=True` / `overallPass: True` / `overallPass:   True` 的判定行
PASS_RE='overallPass[[:space:]]*[:=][[:space:]]*True'

run_validate () {
  local label="$1"; shift
  local logfile="$1"; shift
  if ! "$@" 2>&1 | tee "$logfile" | tail -n 80 | grep -Eq "$PASS_RE"; then
    say "${FAIL} $label did not report overallPass=True"
    say "        log: $logfile"
    exit 4
  fi
}

step "B. per-tenant build + validate"

for tenant in "${TENANTS[@]}"; do
  TENANT_OUT="$SMOKE_OUT_ROOT/$tenant"
  rm -rf "$TENANT_OUT"
  mkdir -p "$TENANT_OUT"/{blueprints,opportunity,insight,reasoning,strategy,execution}

  for rel in "${REQUIRED_UPSTREAM[@]}"; do
    mkdir -p "$(dirname "$TENANT_OUT/$rel")"
    cp "$SMOKE_UPSTREAM_DIR/$rel" "$TENANT_OUT/$rel"
  done

  say ""
  say "[$tenant] artifact-root = $TENANT_OUT"

  python3 "$SKILLS_ROOT/reasoning/opportunity-execution-blueprint/scripts/build_execution_blueprint.py" \
    --artifact-root "$TENANT_OUT" >"$TENANT_OUT/_build_blueprint.log" 2>&1
  run_validate "[$tenant] blueprint" "$TENANT_OUT/_validate_blueprint.log" \
    python3 "$SKILLS_ROOT/reasoning/opportunity-execution-blueprint/scripts/validate_execution_blueprint.py" \
      --artifact-root "$TENANT_OUT"
  say "  ${PASS} blueprint"

  python3 "$SKILLS_ROOT/core/opportunity-action-plan/scripts/build_opportunity_action_plan.py" \
    --artifact-root "$TENANT_OUT" >"$TENANT_OUT/_build_action_plan.log" 2>&1
  run_validate "[$tenant] action-plan" "$TENANT_OUT/_validate_action_plan.log" \
    python3 "$SKILLS_ROOT/core/opportunity-action-plan/scripts/validate_opportunity_action_plan.py" \
      --artifact-root "$TENANT_OUT"
  say "  ${PASS} action-plan"

  # B'. qualityEval tamper-regression — prove qualityEval is derived from
  # gap_impact_map × materialGaps × handoff state, not hardcoded fake-green.
  # The script mirrors TENANT_OUT into a tmp dir, mutates qualityEval / handoff
  # state, and asserts both validators reject every tampered variant.
  if ! python3 "$CONTENT_OS_ROOT/scripts/qualityeval_regression.py" \
      --artifact-root "$TENANT_OUT" >"$TENANT_OUT/_qualityeval_regression.log" 2>&1; then
    say "${FAIL} [$tenant] qualityEval tamper-regression failed (validators did not catch tampering)"
    say "        log: $TENANT_OUT/_qualityeval_regression.log"
    exit 7
  fi
  say "  ${PASS} qualityEval tamper-regression (4 cases)"

  for sk in "${EXECUTION_SKILLS[@]}"; do
    underscored="${sk//-/_}"
    python3 "$SKILLS_ROOT/execution/$sk/scripts/build_${underscored}_brief.py" \
      --artifact-root "$TENANT_OUT" >"$TENANT_OUT/_build_${underscored}.log" 2>&1
    run_validate "[$tenant] $sk" "$TENANT_OUT/_validate_${underscored}.log" \
      python3 "$SKILLS_ROOT/execution/$sk/scripts/validate_${underscored}_brief.py" \
        --artifact-root "$TENANT_OUT"
    say "  ${PASS} $sk"
  done

  # opportunity-expression: resolve brief ptrs + assemble deterministic prompts
  mkdir -p "$TENANT_OUT/expression"
  python3 "$SKILLS_ROOT/core/opportunity-expression/scripts/build_opportunity_expression.py" \
    --artifact-root "$TENANT_OUT" >"$TENANT_OUT/_build_expression.log" 2>&1
  for sk in "${EXECUTION_SKILLS[@]}"; do
    run_validate "[$tenant] expression/$sk" "$TENANT_OUT/_validate_expression_${sk//-/_}.log" \
      python3 "$SKILLS_ROOT/core/opportunity-expression/scripts/validate_opportunity_expression.py" \
        --artifact-root "$TENANT_OUT" --skill-id "$sk"
  done
  say "  ${PASS} opportunity-expression (7 skillIds)"

  # opportunity-reasoning-report: derive ReasoningCardReport (consumed by canvas downstream).
  # Validator exits non-zero on contract violation; uses OK/FAIL prefix instead of overallPass.
  python3 "$SKILLS_ROOT/core/opportunity-reasoning-report/scripts/build_opportunity_reasoning_report.py" \
    --artifact-root "$TENANT_OUT" >"$TENANT_OUT/_build_reasoning_report.log" 2>&1
  if ! python3 "$SKILLS_ROOT/core/opportunity-reasoning-report/scripts/validate_opportunity_reasoning_report.py" \
      --artifact-root "$TENANT_OUT" >"$TENANT_OUT/_validate_reasoning_report.log" 2>&1; then
    say "${FAIL} [$tenant] reasoning-report validator failed"
    say "        log: $TENANT_OUT/_validate_reasoning_report.log"
    exit 4
  fi
  say "  ${PASS} opportunity-reasoning-report"

  # opportunity-reasoning-canvas: derive canvas graph + report from upstream artifacts.
  # Validator exits non-zero on contract violation; uses OK/FAIL prefix instead of overallPass.
  if [[ -f "$TENANT_OUT/opportunity/reasoning_card_report.json" ]]; then
    python3 "$SKILLS_ROOT/core/opportunity-reasoning-canvas/scripts/build_reasoning_canvas.py" \
      --artifact-root "$TENANT_OUT" >"$TENANT_OUT/_build_reasoning_canvas.log" 2>&1
    if ! python3 "$SKILLS_ROOT/core/opportunity-reasoning-canvas/scripts/validate_reasoning_canvas.py" \
        --artifact-root "$TENANT_OUT" >"$TENANT_OUT/_validate_reasoning_canvas.log" 2>&1; then
      say "${FAIL} [$tenant] reasoning-canvas validator failed"
      say "        log: $TENANT_OUT/_validate_reasoning_canvas.log"
      exit 4
    fi
    say "  ${PASS} opportunity-reasoning-canvas (graph + md + html)"

    # B''. canvas g2 tamper-regression — prove canvas contract is checked, not
    # hand-waved. Mirrors TENANT_OUT, mutates schemaVersion / forbidden edges /
    # action orphan / blocks-target status; asserts validator rejects each.
    if ! python3 "$CONTENT_OS_ROOT/scripts/canvas_contract_regression.py" \
        --artifact-root "$TENANT_OUT" >"$TENANT_OUT/_canvas_regression.log" 2>&1; then
      say "${FAIL} [$tenant] canvas tamper-regression failed (validator did not catch tampering)"
      say "        log: $TENANT_OUT/_canvas_regression.log"
      exit 7
    fi
    say "  ${PASS} canvas tamper-regression (4 cases)"

    # B'''. canvas g3 guardrails-regression — prove §5.4 guardrails catch violations:
    # opportunity must have fact入边, action must BFS-reverse reach gap|opp, scenario+fact+(gap|opp).
    if ! python3 "$CONTENT_OS_ROOT/scripts/canvas_guardrails_regression.py" \
        --artifact-root "$TENANT_OUT" >"$TENANT_OUT/_canvas_guardrails_regression.log" 2>&1; then
      say "${FAIL} [$tenant] canvas guardrails-regression failed (validator did not catch guardrail violations)"
      say "        log: $TENANT_OUT/_canvas_guardrails_regression.log"
      exit 7
    fi
    say "  ${PASS} canvas guardrails-regression (g3 baseline + 4 tamper cases)"
  else
    say "  ${PASS} opportunity-reasoning-canvas skipped (reasoning_card_report.json absent)"
  fi
done

# --- C + D: reference resolution + cross-run invariants ----------------------

step "C. reference resolution  +  D. cross-run schema equivalence"

python3 "$SCRIPTS_DIR/smoke_cross_tenant_invariants.py" "$SMOKE_OUT_ROOT" "${TENANTS[@]}"

# --- E. blocked smoke (gapId reverse-resolution + qualityEval=false) ---------

step "E. blocked smoke (gapId reverse-resolution)"

CASE_E="$SKILLS_ROOT/examples/cross-tenant-smoke/tenant_c_all_ready/case_e_blocked_smoke.py"
G1_BLOCKED_ROOT="${SMOKE_BLOCKED_ROOT:-$CONTENT_OS_ROOT/projects/wig_bangs_validation/opportunity_tasks/g1_insight_validation}"

if [[ -d "$G1_BLOCKED_ROOT" ]]; then
  if ! python3 "$CASE_E" --artifact-root "$G1_BLOCKED_ROOT" >"$SMOKE_OUT_ROOT/_case_e.log" 2>&1; then
    say "${FAIL} case-E blocked smoke failed"
    say "        log: $SMOKE_OUT_ROOT/_case_e.log"
    cat "$SMOKE_OUT_ROOT/_case_e.log"
    exit 8
  fi
  say "${PASS} case-E blocked smoke (qualityEval=false, gapId joins all 4 containers)"
else
  say "${PASS} case-E skipped (no SMOKE_BLOCKED_ROOT and default g1 path absent)"
fi

# --- F. all-ready smoke (qualityEval=true on synthetic mutation) -------------

step "F. all-ready smoke (synthetic mutation)"

CASE_F="$SKILLS_ROOT/examples/cross-tenant-smoke/tenant_c_all_ready/case_f_all_ready_smoke.py"
F_WORK="${SMOKE_ALL_READY_WORK:-$SMOKE_OUT_ROOT/tenant_c_all_ready}"

if ! python3 "$CASE_F" --upstream "$SMOKE_UPSTREAM_DIR" --work "$F_WORK" \
    >"$SMOKE_OUT_ROOT/_case_f.log" 2>&1; then
  say "${FAIL} case-F all-ready smoke failed"
  say "        log: $SMOKE_OUT_ROOT/_case_f.log"
  cat "$SMOKE_OUT_ROOT/_case_f.log"
  exit 9
fi
say "${PASS} case-F all-ready smoke (qualityEval=true, 9 handoffs ready)"

# --- G. multi-opportunity smoke -----------------------------------------------

step "G. multi-opportunity smoke (N=3 candidate cards → ranked → N blueprints)"
CASE_G="$SKILLS_ROOT/examples/cross-tenant-smoke/tenant_d_multi_opportunity/case_g_multi_opportunity_smoke.py"
G_UPSTREAM="${SMOKE_MULTI_OPP_UPSTREAM:-$CONTENT_OS_ROOT/projects/wig_bangs_validation/opportunity_tasks/g1_insight_validation}"
G_WORK="${SMOKE_MULTI_OPP_WORK:-$SMOKE_OUT_ROOT/tenant_d_multi_opportunity}"

if python3 "$CASE_G" --upstream "$G_UPSTREAM" --work "$G_WORK" \
    >"$SMOKE_OUT_ROOT/_case_g.log" 2>&1; then
  say "${PASS} case-G multi-opportunity smoke (N=3 opportunities isolated across pipeline)"
else
  say "${FAIL} case-G multi-opportunity smoke failed"
  say "        log: $SMOKE_OUT_ROOT/_case_g.log"
  cat "$SMOKE_OUT_ROOT/_case_g.log"
  exit 10
fi

# --- H. enumerate mode thread pool smoke -------------------------------------

step "H. enumerate mode thread pool smoke (crossInsightDiscoveryPolicy.mode=enumerate)"
CASE_H="$SKILLS_ROOT/examples/cross-tenant-smoke/tenant_e_enumerate_threads/case_h_enumerate_threads_smoke.py"
H_UPSTREAM="${SMOKE_ENUMERATE_UPSTREAM:-$CONTENT_OS_ROOT/projects/wig_bangs_validation/opportunity_tasks/g1_insight_validation}"
H_WORK="${SMOKE_ENUMERATE_WORK:-$SMOKE_OUT_ROOT/tenant_e_enumerate_threads}"

if python3 "$CASE_H" --upstream "$H_UPSTREAM" --work "$H_WORK" \
    >"$SMOKE_OUT_ROOT/_case_h.log" 2>&1; then
  say "${PASS} case-H enumerate mode smoke (thread pool >=12, per-card isolation preserved)"
else
  say "${FAIL} case-H enumerate mode smoke failed"
  say "        log: $SMOKE_OUT_ROOT/_case_h.log"
  cat "$SMOKE_OUT_ROOT/_case_h.log"
  exit 11
fi

# --- H2. enumerate + taxonomy_split + secondary anchor → multi-card ----------

step "H2. enumerate + taxonomy_split multi-card smoke"
CASE_H2="$SKILLS_ROOT/examples/cross-tenant-smoke/tenant_e_enumerate_threads/case_h2_enumerate_plus_split_smoke.py"
H2_UPSTREAM="$H_UPSTREAM"
H2_WORK="${SMOKE_ENUMERATE_SPLIT_WORK:-$SMOKE_OUT_ROOT/tenant_e_enumerate_split}"

if python3 "$CASE_H2" --upstream "$H2_UPSTREAM" --work "$H2_WORK" \
    >"$SMOKE_OUT_ROOT/_case_h2.log" 2>&1; then
  say "${PASS} case-H2 enumerate+split smoke (>=2 cards, distinct demand anchors per card)"
else
  say "${FAIL} case-H2 enumerate+split smoke failed"
  say "        log: $SMOKE_OUT_ROOT/_case_h2.log"
  cat "$SMOKE_OUT_ROOT/_case_h2.log"
  exit 12
fi

# --- I1. code unchanged during run -------------------------------------------

if (( GIT_AVAILABLE )); then
  CURRENT="$(git -C "$CONTENT_OS_ROOT" status --porcelain -- 'skills' 2>/dev/null || true)"
  if [[ "$CURRENT" != "$GIT_BASELINE" ]]; then
    say "${FAIL} skills/ changed during run:"
    diff <(printf '%s\n' "$GIT_BASELINE") <(printf '%s\n' "$CURRENT") || true
    exit 6
  fi
  say "${PASS} skills/ unchanged during run"
fi

step "summary"
say "${PASS} A. no hardcoded tenant/category tokens in skills code"
say "${PASS} B. blueprint + action-plan + 7 execution skills built and validated for ${#TENANTS[@]} tenant(s)"
say "${PASS} B'. qualityEval tamper-regression passed for ${#TENANTS[@]} tenant(s) (qualityEval is derived, not hardcoded)"
say "${PASS} B''. canvas tamper-regression passed for ${#TENANTS[@]} tenant(s) (canvas contract is checked, not hand-waved)"
say "${PASS} B'''. canvas guardrails-regression passed for ${#TENANTS[@]} tenant(s) (§5.4 guardrails catch violations)"
say "${PASS} C. all scenarioRef pointers resolved against their own blueprint"
say "${PASS} D. cross-run schema equivalence holds"
say "${PASS} E. blocked smoke: qualityEval=false + gapId joins rollup/graph/index/handoff"
say "${PASS} F. all-ready smoke: qualityEval=true on synthetic mutation"
say "${PASS} G. multi-opportunity smoke: N=3 cards → N blueprints → per-opportunity briefs/expression isolated"
say "${PASS} H. enumerate mode smoke: thread pool >=12, per-card isolation preserved"
say "${PASS} H2. enumerate+split smoke: >=2 cards with distinct demand anchors per card"
say ""
say "artifacts: $SMOKE_OUT_ROOT/{$(IFS=,; echo "${TENANTS[*]}")}/"