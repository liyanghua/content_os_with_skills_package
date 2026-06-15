"""Shared machine-readable contracts for core opportunity artifacts.

Each contract module exposes a dataclass with:
  from_dict(d)  — tolerant deserialise (unknown keys ignored, missing → default)
  validate()    — returns list[str] of missing-required-field errors
  to_dict()     — dataclasses.asdict round-trip

REGISTRY maps build_run_eval_report.py artifact keys → contract class.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from typing import Any

# Populated lazily to avoid import cost when only one schema is needed.
def get_registry() -> "dict[str, Any]":
    from .evidence_pack import EvidencePack
    from .score_gate_result import ScoreGateResult
    from .opportunity_evaluation_matrix import OpportunityEvaluationMatrix
    from .opportunity_optimization_result import OpportunityOptimizationResult
    from .lane_evidence_matrix import LaneEvidenceMatrix
    from .candidate_opportunity_cards import CandidateOpportunityCards

    return {
        "evidence_pack": EvidencePack,
        "score_gate_result": ScoreGateResult,
        "opportunity_evaluation_matrix": OpportunityEvaluationMatrix,
        "opportunity_optimization_result": OpportunityOptimizationResult,
        "lane_evidence_matrix": LaneEvidenceMatrix,
        "candidate_opportunity_cards": CandidateOpportunityCards,
    }
