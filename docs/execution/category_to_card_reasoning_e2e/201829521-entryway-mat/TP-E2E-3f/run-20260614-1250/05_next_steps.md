# Next Steps

Status: `blocked`

After executing this task:

1. If `passed`, review whether persona facts changed opportunity candidates, audience/scenario lane support, and business brief wording.
2. If `partial_pass` because persona raw exists but segments are empty, inspect:
   - merchant account filtering,
   - history note time window,
   - category relevance filtering,
   - user id join key coverage.
3. If `blocked`, fix TikHub auth/network/endpoint shape before rerunning.
4. Continue to `TP-E2E-3h` only after deciding whether the visible opportunity issue should be fixed independently from persona ingestion.

## Immediate Next Step

Run the persona collection command outside this blocked sandbox, or approve/run it in a terminal with network access:

```bash
cd /Users/yichen/Desktop/OntologyBrain/content_os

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

Then verify:

```bash
python3 - <<'PY'
import json
from pathlib import Path
root = Path("projects/entryway-mat/opportunity_tasks/e2e_201829521")
manifest = json.loads((root/"collection/raw_data_manifest.json").read_text())
source = manifest["sources"][0]
summary = source["userProfileExecutionSummary"]
print(summary["selectedAuthorCount"], summary["userInfoSuccessCount"], summary["postedNotesSuccessCount"])
print(source["userProfileFiles"])
print(source["userPostedNoteFiles"])
PY
```

If all three counts are greater than `0`, resume this TP from `build_social_persona_segments.py`.
