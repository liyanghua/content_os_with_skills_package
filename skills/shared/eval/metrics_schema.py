"""Run eval report schema.

Pure stdlib dataclasses. Single source of truth for shared/eval/* and any
future contracts/run_eval_report.py. Build/validate/eval scripts must import
from here instead of redefining field names.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Any

SCHEMA_VERSION = "0.1.0"


@dataclass
class L0ProcessMetrics:
    chainExitCodeAllZero: bool = True
    artifactCoverageRate: float = 0.0
    artifactPresence: dict[str, bool] = field(default_factory=dict)
    qualityEvalOverallPassRate: float = 0.0
    qualityEvalDetail: dict[str, Any] = field(default_factory=dict)
    crossTenantInvariantsPass: bool | None = None


@dataclass
class L1ContractMetrics:
    schemaConformanceRate: float = 0.0
    schemaConformanceDetail: dict[str, Any] = field(default_factory=dict)
    crossArtifactRefResolveRate: float = 0.0
    refResolveDetail: dict[str, Any] = field(default_factory=dict)
    neutralityBlacklistHits: int = 0
    neutralityHitsDetail: list[dict[str, Any]] = field(default_factory=list)
    fallbackFlagsConsistency: bool | None = None


@dataclass
class OpportunityQualityMetrics:
    visibleOpportunityCount: int = 0
    validatedOpportunityCount: int = 0
    candidateOpportunityCount: int = 0
    duplicateVariantCount: int = 0
    # sub-buckets (populated without O2; migrate to hypothesisSpace.dormantHypotheses when O2 lands)
    trueDeduplicateCount: int = 0           # missingIndependentLanes is empty → genuinely redundant
    undifferentiatedVariantCount: int = 0   # missingIndependentLanes non-empty → lacks distinguishing evidence
    rejectedOpportunityCount: int = 0
    duplicateOpportunityRate: float = 0.0
    duplicateByLaneOverlapRate: float = 0.0
    validDistinctOpportunityCount: int = 0
    distinctOpportunityRate: float = 0.0
    qualifiedOpportunityRate: float = 0.0
    validatedOpportunityWithCandidateRate: float = 0.0
    legacyCardDerivedCandidateRate: float = 0.0
    laneSpaceDiscoveryCandidateCount: int = 0
    distinctOpportunityIdentityCount: int = 0
    reverseEvidenceCoverageRate: float = 0.0
    reverseEvidenceAttachedRate: float = 0.0
    reverseEvidenceShouldHaveCount: int = 0
    reverseEvidenceAttachedCount: int = 0
    reverseEvidenceMissingCount: int = 0
    reverseCoverageConsistencyPass: bool | None = None
    ownCoverageFalseOpportunityCount: int = 0
    proxyOnlyCandidateCount: int = 0


@dataclass
class HypothesisCoverageMetrics:
    """Populated only when OpportunityHypothesisSpace is wired (优化 2)."""

    available: bool = False
    linkedHypothesisRate: float | None = None
    noveltyRate: float | None = None
    dormantHypothesisCount: int | None = None


@dataclass
class GateRationalityMetrics:
    activeGateAlignment: bool | None = None
    blockedRate: float = 0.0
    scoreExplainabilityRate: float = 0.0
    triggeredGateOutsideActive: list[str] = field(default_factory=list)


@dataclass
class LaneGranularityMetrics:
    laneCoverageRate: float | None = None
    validatedLaneCoverageRate: float | None = None
    laneCandidateCount: int = 0


@dataclass
class ThemeProvenanceMetrics:
    seedHitRate: float = 0.0
    emergentRate: float = 0.0
    mixedRate: float = 0.0
    candidatesWithProvenance: int = 0


@dataclass
class BriefQualityMetrics:
    available: bool = False
    hasConclusionCard: bool = False
    hasPainStatement: bool = False
    hasOpportunityFramework: bool = False
    actionCardCount: int = 0
    allActionsHaveStatus: float = 0.0    # ratio: actions with status-pill / total actions
    allActionsHaveExecBoundary: float = 0.0
    allActionsHaveDataRequirements: float = 0.0
    materialCardCount: int = 0
    productCardCount: int = 0


@dataclass
class ActionExecutabilityMetrics:
    available: bool = False
    actionReadyOpportunityRate: float | None = None
    actionSpecificityRate: float | None = None
    targetObjectSpecificityRate: float | None = None
    validationMetricCoverageRate: float | None = None
    missingDataExplicitRate: float | None = None
    reusedRationaleRate: float | None = None
    standaloneActionLeakageCount: int | None = None
    actionEvidenceOverlapRate: float | None = None
    actionCandidateCount: int | None = None
    visibleActionCardCount: int | None = None
    readinessDistribution: dict[str, int] = field(default_factory=dict)


@dataclass
class L2BusinessQualityMetrics:
    opportunityQuality: OpportunityQualityMetrics = field(
        default_factory=OpportunityQualityMetrics
    )
    hypothesisCoverage: HypothesisCoverageMetrics = field(
        default_factory=HypothesisCoverageMetrics
    )
    gateRationality: GateRationalityMetrics = field(
        default_factory=GateRationalityMetrics
    )
    laneGranularity: LaneGranularityMetrics = field(
        default_factory=LaneGranularityMetrics
    )
    themeProvenance: ThemeProvenanceMetrics = field(
        default_factory=ThemeProvenanceMetrics
    )
    briefQuality: BriefQualityMetrics = field(
        default_factory=BriefQualityMetrics
    )
    actionExecutability: ActionExecutabilityMetrics = field(
        default_factory=ActionExecutabilityMetrics
    )


@dataclass
class LayerVerdict:
    layer: str
    passed: bool
    redFlags: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)


@dataclass
class RunEvalReport:
    schemaVersion: str = SCHEMA_VERSION
    fixtureId: str = ""
    artifactRoot: str = ""
    createdAt: str = ""
    skillVersionsRef: dict[str, str] = field(default_factory=dict)
    inputFreshnessPass: bool = True
    staleArtifactCount: int = 0
    staleArtifacts: list[str] = field(default_factory=list)
    L0: L0ProcessMetrics = field(default_factory=L0ProcessMetrics)
    L1: L1ContractMetrics = field(default_factory=L1ContractMetrics)
    L2: L2BusinessQualityMetrics = field(default_factory=L2BusinessQualityMetrics)
    verdicts: list[LayerVerdict] = field(default_factory=list)
    overallPass: bool = True


# --- thresholds (mirrors eval_layers.md) -----------------------------------

L0_THRESHOLDS = {
    "artifactCoverageRate_min": 1.0,
    "qualityEvalOverallPassRate_min": 1.0,
}

L1_THRESHOLDS = {
    "schemaConformanceRate_min": 1.0,
    "neutralityBlacklistHits_max": 0,
    "crossArtifactRefResolveRate_min": 0.95,
}

L2_THRESHOLDS = {
    "duplicateOpportunityRate_max": 0.30,
    "reverseEvidenceCoverageRate_min": 0.50,
    "reverseEvidenceAttachedRate_min": 0.50,  # legacy alias
    "validatedOpportunityCount_min": 1,
    "ownCoverageFalseOpportunityCount_max": 0,
    "undifferentiatedVariantCount_warn": 2,  # warn only; migrate to hypothesisSpace when O2 lands
    "briefActionCardCount_min": 1,
    "briefAllActionsHaveStatus_min": 1.0,
    "briefProductCardCount_min": 1,
}

L3_THRESHOLDS = {
    "duplicateRateDelta_max": 0.10,
    "validatedRateDelta_min": -0.10,
    "identityRetentionRate_min": 0.95,
}


def to_dict(report: RunEvalReport) -> dict[str, Any]:
    return asdict(report)
