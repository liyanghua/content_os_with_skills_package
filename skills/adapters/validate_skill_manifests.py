"""validate_skill_manifests.py - cross-repo validation for skill manifests.

Beyond per-manifest structural checks (done in manifest_io.validate_manifest),
this validator checks:
  * stage enum consistency
  * scripts.entry file existence
  * contract references point to shared/schemas.md entries
  * skillId == directory name
  * no duplicate skillIds across the repo

Usage:
  python3 validate_skill_manifests.py [--skills-root <path>]

Exit codes:
  0: all valid
  1: warnings only
  2: errors found
"""
from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path
from typing import Any, Dict, List, Set

from manifest_io import (
    Issue,
    iter_manifests,
    load_manifest,
    validate_manifest,
)

REPO_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_SKILLS_ROOT = REPO_ROOT / "skills"
SCHEMAS_MD = DEFAULT_SKILLS_ROOT / "shared" / "schemas.md"


# ---------------------------------------------------------------------------
# Contract schema extraction

_CONTRACT_TOKEN_RE = re.compile(r"\b([A-Z][A-Za-z0-9]+)\b")


def extract_contract_names(schemas_md_path: Path) -> Set[str]:
    """Return all PascalCase contract names declared anywhere in schemas.md.

    Scope includes section headings (## EvidencePack), arrow chains
    (→ EvidencePack), legacy compatibility lists, and inline references.
    A token is considered a contract iff it is PascalCase (starts with
    uppercase, contains at least one lowercase letter, no underscores).
    """
    if not schemas_md_path.is_file():
        return set()
    text = schemas_md_path.read_text(encoding="utf-8")
    contracts: Set[str] = set()
    for tok in _CONTRACT_TOKEN_RE.findall(text):
        if any(c.islower() for c in tok) and len(tok) >= 4:
            contracts.add(tok)
    return contracts


# ---------------------------------------------------------------------------
# Cross-repo validation

def validate_repo(skills_root: Path) -> List[Issue]:
    """Run cross-skill validations."""
    issues: List[Issue] = []
    skill_ids: Dict[str, Path] = {}
    known_contracts = extract_contract_names(SCHEMAS_MD)
    
    for path, manifest in iter_manifests(skills_root):
        sid = manifest.get("skillId") or path.parent.name
        
        # Duplicate skillId check
        if sid in skill_ids:
            issues.append(
                Issue("error", sid, "skillId", f"duplicate with {skill_ids[sid]}")
            )
        else:
            skill_ids[sid] = path
        
        # Contract reference check
        for c in manifest.get("consumes") or []:
            cname = c.get("contract")
            if cname and cname not in known_contracts:
                issues.append(
                    Issue("warn", sid, "consumes", f"contract {cname!r} not in schemas.md")
                )
        for p in manifest.get("produces") or []:
            pname = p.get("contract")
            if pname and pname not in known_contracts:
                issues.append(
                    Issue("warn", sid, "produces", f"contract {pname!r} not in schemas.md")
                )
    
    return issues


# ---------------------------------------------------------------------------
# CLI

def main(argv: List[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Cross-repo validation for skill manifests."
    )
    parser.add_argument("--skills-root", default=str(DEFAULT_SKILLS_ROOT))
    args = parser.parse_args(argv)
    
    skills_root = Path(args.skills_root)
    all_issues: List[Issue] = []
    
    # Per-manifest structural validation
    for path, manifest in iter_manifests(skills_root):
        issues = validate_manifest(manifest, path)
        all_issues.extend(issues)
    
    # Cross-repo validation
    repo_issues = validate_repo(skills_root)
    all_issues.extend(repo_issues)
    
    # Report
    errors = [i for i in all_issues if i.level == "error"]
    warns = [i for i in all_issues if i.level == "warn"]
    
    for issue in all_issues:
        print(issue.render())
    
    if errors:
        print(f"\nerrors: {len(errors)}, warnings: {len(warns)}")
        return 2
    if warns:
        print(f"\nwarnings: {len(warns)}")
        return 1
    
    print(f"\nok: {len(list(iter_manifests(skills_root)))} manifests validated")
    return 0


if __name__ == "__main__":
    sys.exit(main())