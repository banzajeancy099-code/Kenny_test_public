"""Progressive KTE preparation facade.

Team rows are retained in an in-memory, team-scoped event ledger. This is
exploratory profile state only: it never trains, certifies, persists or deploys.
"""
from __future__ import annotations
from typing import Iterable
from .identity import KTEScope, KTEProgressiveRegistry
from .ingestion import build_team_match_rows
from .profile_store import KTEInMemoryProfileStore
from .team_analysis import analyze_team_identity


class KTEProgressiveEngine:
    def __init__(self) -> None:
        self.registry = KTEProgressiveRegistry()
        self.profiles = KTEInMemoryProfileStore()

    def analyze_team_profile(self, scope: KTEScope) -> dict:
        """Return descriptive offensive, defensive and collective summaries."""
        return analyze_team_identity(self.profiles.rows(scope))

    def prepare_team_batch(self, rows: Iterable[dict], scope: KTEScope) -> dict:
        """Prepare and incrementally retain one exact team batch, without training."""
        team_rows = build_team_match_rows(rows, scope, self.registry)
        profile_update = self.profiles.append(scope, team_rows)
        self.registry.register_team(scope)
        return {
            "status": "EXPLORATORY_PREPARATION_ONLY",
            "team_profile_key": scope.team_profile_key,
            "championship_model_key": scope.championship_model_key,
            "season_key": scope.season_key,
            "team_id": scope.team_id,
            "team_name": scope.team_name,
            "competition_type": scope.competition_type,
            "submitted_match_count": len(team_rows),
            "prepared_match_count": len(team_rows),
            "profile_update": profile_update,
            "profile_summary": self.profiles.summary(scope),
            "registered_teams_in_scope": self.registry.team_count(scope),
            "championship_complete_required": False,
            "training_started": False,
            "model_fitted": False,
            "validation_or_certification_performed": False,
            "neon_written": False,
            "deployment": False,
            "rows": team_rows,
        }
