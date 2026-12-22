"""Progressive KTE preparation facade.

This facade scopes and prepares one team's batch at a time. It does not call
the legacy championship-wide trainer, fit a model, certify data, or persist
anything. A prepared team profile is not a claim about the whole championship.
"""
from __future__ import annotations
from typing import Iterable
from .identity import KTEScope, KTEProgressiveRegistry
from .ingestion import build_team_match_rows

class KTEProgressiveEngine:
    def __init__(self) -> None:
        self.registry = KTEProgressiveRegistry()

    def prepare_team_batch(self, rows: Iterable[dict], scope: KTEScope) -> dict:
        """Prepare one exact team/competition/season batch, without training."""
        self.registry.register_team(scope)
        team_rows = build_team_match_rows(rows, scope, self.registry)
        for row in team_rows:
            self.registry.register_event(scope, str(row["event_id"]))
        return {
            "status": "EXPLORATORY_PREPARATION_ONLY",
            "team_profile_key": scope.team_profile_key,
            "championship_model_key": scope.championship_model_key,
            "season_key": scope.season_key,
            "team_id": scope.team_id,
            "team_name": scope.team_name,
            "competition_type": scope.competition_type,
            "prepared_match_count": len(team_rows),
            "registered_teams_in_scope": self.registry.team_count(scope),
            "championship_complete_required": False,
            "training_started": False,
            "model_fitted": False,
            "validation_or_certification_performed": False,
            "neon_written": False,
            "deployment": False,
            "rows": team_rows,
        }
