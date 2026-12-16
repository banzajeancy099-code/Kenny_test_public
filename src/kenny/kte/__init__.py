"""KTE : ingestion, validation et moteurs descriptifs longitudinaux."""

from kenny.kte.memory_layers import (
    CURRENT_SEASON, HISTORICAL_SEASONS, MemoryFact, SeasonProgress,
    adapt_memory_facts, assert_season_track, season_phase, build_championship_phase_facts,
    build_club_season_facts, build_club_evolution_facts,
)

from kenny.kte.memory_store import (FiveMemoryStore, SelectedMemory, StoredMemoryArtifact, MemoryRevisionResult)

from kenny.kte.knowledge_engine import (
    KnowledgeChange, KnowledgeObservation, KnowledgeSnapshot, LearnedKnowledge,
    FiveMemorySnapshot, MemoryRevision, build_five_memory_snapshot,
    build_knowledge_snapshot, ConsolidatedKnowledge, build_consolidated_knowledge,
)

from kenny.kte.club_engine import (
    ClubMatchRecord, TacticalAdmission, TacticalObservation, TrajectoryChange,
    admit_tactical_observations, build_club_timeline, detect_trajectory_changes,
)
from kenny.kte.longitudinal_engines import (
    ChampionshipProfile, ClubFactorObservation, FactorAssessment, InMatchEvent,
    LeagueMatchObservation, PlayerClubProfile, PlayerMatchContribution,
    Provenance, TransferEvent, admissible_before, admissible_for_target_match,\n    prematch_cutoff, admit_in_match_events,
    assess_club_factors, build_championship_profiles, build_player_profiles,
    build_transfer_ledger,
)
from kenny.kte.club_longitudinal_memory import (
    ClubLongitudinalMemory, ClubSeasonDelta, ClubSeasonSnapshot,
    build_club_longitudinal_memory,
)
from kenny.kte.club_evolution import (
    ClubEvolutionReport, CoachTenure, FinancialFact, FinancialSummary,
    PlayerAbsence, PlayerContributionSummary, PlayerRoleMatch, RoleUsage, SquadDepthObservation,
    SquadRegistration, build_club_evolution_report,
)
from kenny.kte.club_report import (
    CompleteClubLongitudinalReport, build_complete_club_longitudinal_report,
)
from kenny.kte.tactical_behavior import (
    ClubTacticalProfile, OpponentBehaviorComparison, TacticalBehaviorObservation,
    TacticalChange, TacticalContextEvent, TacticalAdmissionResult,
    admit_tactical_behavior_observations, build_club_tactical_profile,
    reconstruct_tactical_changes,
)
from kenny.kte.historical_data_audit import (
    AuditFinding, HistoricalFeatureEvidence, HistoricalMatch,
    audit_historical_data, load_audit_inputs,
)
from kenny.kte.trend_revision_store import TrendMemoryRevision, TrendRevisionStore
from kenny.kte.trend_detection import (
    LongitudinalPattern, StructuralChangeMarker, TrendObservation,
    build_memory_trend_patterns, detect_longitudinal_patterns,
)
from kenny.kte.transfer_impact import (
    ClubPerformanceObservation, ClubWindow, PlayerWindow, TransferImpactReport,
    build_transfer_impact_reports,
)

__all__ = [
    "CURRENT_SEASON", "HISTORICAL_SEASONS", "MemoryFact", "SeasonProgress",
    "adapt_memory_facts", "assert_season_track", "season_phase", "build_championship_phase_facts",
    "build_club_season_facts", "build_club_evolution_facts",
    "KnowledgeChange", "KnowledgeObservation", "KnowledgeSnapshot", "LearnedKnowledge",
    "FiveMemorySnapshot", "MemoryRevision", "build_five_memory_snapshot",
    "FiveMemoryStore", "SelectedMemory", "StoredMemoryArtifact", "MemoryRevisionResult",
    "build_knowledge_snapshot", "ConsolidatedKnowledge", "build_consolidated_knowledge",
    "ChampionshipProfile", "ClubFactorObservation", "ClubMatchRecord",
    "ClubEvolutionReport", "CompleteClubLongitudinalReport", "CoachTenure",
    "FinancialFact", "FinancialSummary", "PlayerAbsence", "PlayerContributionSummary", "PlayerRoleMatch",
    "RoleUsage", "SquadDepthObservation", "SquadRegistration",
    "ClubLongitudinalMemory", "ClubSeasonDelta", "ClubSeasonSnapshot",
    "FactorAssessment", "InMatchEvent", "LeagueMatchObservation",
    "PlayerClubProfile", "PlayerMatchContribution", "Provenance",
    "TacticalAdmission", "TacticalObservation", "TrajectoryChange",
    "TransferEvent", "TransferImpactReport", "ClubPerformanceObservation",
    "ClubWindow", "PlayerWindow", "ClubTacticalProfile",
    "OpponentBehaviorComparison", "TacticalBehaviorObservation",
    "TacticalChange", "TacticalContextEvent", "TacticalAdmissionResult",
    "admissible_before", "admissible_for_target_match", "prematch_cutoff", "admit_in_match_events", "admit_tactical_observations",
    "admit_tactical_behavior_observations", "assess_club_factors",
    "build_championship_profiles", "build_club_longitudinal_memory",
    "build_club_timeline", "build_player_profiles", "build_transfer_ledger",
    "build_transfer_impact_reports", "build_club_evolution_report",
    "build_complete_club_longitudinal_report", "build_club_tactical_profile",
    "reconstruct_tactical_changes", "detect_trajectory_changes",
    "LongitudinalPattern", "StructuralChangeMarker", "TrendObservation",
    "detect_longitudinal_patterns", "build_memory_trend_patterns",
    "TrendMemoryRevision", "TrendRevisionStore",
    "AuditFinding", "HistoricalFeatureEvidence", "HistoricalMatch",
    "audit_historical_data", "load_audit_inputs",
]
