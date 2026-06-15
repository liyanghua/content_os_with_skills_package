# Execution Process

Status: `blocked`

## Planned Commands

```bash
cd /Users/yichen/Desktop/OntologyBrain/content_os

ROOT=projects/entryway-mat/opportunity_tasks/e2e_201829521
ENV_FILE=/Users/yichen/Desktop/OntologyBrain/content_os/content-os/.env
PY=content-os/.venv/bin/python
```

Collect XHS author persona raw:

```bash
PYTHONDONTWRITEBYTECODE=1 $PY \
  skills/core/data-collection/scripts/collect_xhs_persona_tikhub.py \
  --artifact-root $ROOT \
  --env-file $ENV_FILE \
  --keywords 入户地垫 门口地垫 玄关地垫 \
  --max-users 100 \
  --search-pages 3 \
  --search-page-size 20 \
  --posted-notes-max-pages 3 \
  --max-posted-notes-per-user 60 \
  --time-filter 一周内
```

Build and validate persona segments:

```bash
PYTHONDONTWRITEBYTECODE=1 $PY \
  skills/core/social-persona-segments/scripts/build_social_persona_segments.py \
  --artifact-root $ROOT

PYTHONDONTWRITEBYTECODE=1 $PY \
  skills/core/social-persona-segments/scripts/validate_social_persona_segments.py \
  --artifact-root $ROOT
```

Rebuild downstream P1/P2 and brief:

```bash
PYTHONDONTWRITEBYTECODE=1 $PY skills/core/evidence-pack/scripts/build_evidence_pack.py --artifact-root $ROOT
PYTHONDONTWRITEBYTECODE=1 $PY skills/core/evidence-pack/scripts/build_normalized_fact_matrix.py --artifact-root $ROOT
PYTHONDONTWRITEBYTECODE=1 $PY skills/core/opportunity-vector-optimizer/scripts/build_opportunity_vector_optimizer.py --artifact-root $ROOT
PYTHONDONTWRITEBYTECODE=1 $PY skills/core/opportunity-score-gate/scripts/build_score_gate_result.py --artifact-root $ROOT
PYTHONDONTWRITEBYTECODE=1 $PY skills/reasoning/action-evaluation/scripts/build_action_evaluation.py --artifact-root $ROOT
PYTHONDONTWRITEBYTECODE=1 $PY skills/core/opportunity-reasoning-report/scripts/build_business_brief.py --artifact-root $ROOT
PYTHONDONTWRITEBYTECODE=1 $PY skills/shared/eval/scripts/build_run_eval_report.py --artifact-root $ROOT
```

## Planned Verification

```bash
python3 - <<'PY'
import json
from pathlib import Path
root = Path("projects/entryway-mat/opportunity_tasks/e2e_201829521")

pack = json.loads((root/"evidence/evidence_pack.json").read_text())
mat = json.loads((root/"insight/normalized_fact_matrix.json").read_text())
persona = json.loads((root/"insight/social_persona_segments.json").read_text())
opt = json.loads((root/"insight/opportunity_optimization_result.json").read_text())
aq = json.loads((root/"opportunity/action_quality_report.json").read_text())
ev = json.loads((root/"eval/run_eval_report.json").read_text())

blocks = pack["evidenceBlocks"]
persona_blocks = [b for b in blocks if b.get("type") == "socialPersonaEvidence"]
payload = json.dumps(persona_blocks, ensure_ascii=False)

print("socialPersonaSegments:", len(persona.get("segments", [])))
print("sampleUserCount:", persona.get("quality", {}).get("sampleUserCount"))
print("sampledHistoryNoteCount:", persona.get("quality", {}).get("sampledHistoryNoteCount"))
print("socialPersonaEvidence:", len(persona_blocks))
print("personaSignalRoles:", sorted({b.get("signalRole") for b in persona_blocks}))
print("audienceFacts:", len(mat["factGroups"]["audienceFacts"]))
print("scenarioFacts:", len(mat["factGroups"]["scenarioFacts"]))
print("personaDemandStrengthLeakage:", payload.count("demandStrength"))
print("validatedOpportunities:", len(opt["validatedOpportunities"]))
print("candidateOpportunities:", len(opt["candidateOpportunities"]))
print("actionSpecificityRate:", aq["metrics"].get("actionSpecificityRate"))
print("inputFreshnessPass:", ev.get("inputFreshnessPass"))
print("overallPass:", ev.get("overallPass"))
PY
```

## Actual Execution

Executed XHS author persona collection:

```bash
PYTHONDONTWRITEBYTECODE=1 content-os/.venv/bin/python \
  skills/core/data-collection/scripts/collect_xhs_persona_tikhub.py \
  --artifact-root projects/entryway-mat/opportunity_tasks/e2e_201829521 \
  --env-file /Users/yichen/Desktop/OntologyBrain/content_os/content-os/.env \
  --keywords 入户地垫 门口地垫 玄关地垫 \
  --max-users 100 \
  --search-pages 3 \
  --search-page-size 20 \
  --posted-notes-max-pages 3 \
  --max-posted-notes-per-user 60 \
  --time-filter 一周内
```

Result:

```text
status=partial
selectedAuthorCount=0
userInfoSuccessCount=0
postedNotesSuccessCount=0
searchFailureCount=3
```

All three keyword searches failed with:

```text
<urlopen error [Errno 8] nodename nor servname provided, or not known>
```

Attempted to rerun the same command with network escalation. The escalation was rejected by the approval backend with `SETTLEMENT_PRICING_NOT_FOUND`, so this session cannot perform the live TikHub collection.

Downstream rebuild was intentionally not run. Rebuilding from this failed persona manifest would overwrite later artifacts with known-missing persona input and would make the evaluation misleading.
