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
from .history import build_timeline, analyze_match_context, analyze_tactical_evidence, build_historical_narrative
from .deep_context import analyze_deep_context
from .profile_archive import export_profile, restore_profile
from pathlib import Path


class KTEProgressiveEngine:
    def __init__(self) -> None:
        self.registry = KTEProgressiveRegistry()
        self.profiles = KTEInMemoryProfileStore()

    def analyze_team_profile(self, scope: KTEScope) -> dict:
        """Return team metrics plus chronology, match context and sourced narrative."""
        rows = self.profiles.rows(scope)
        analysis = analyze_team_identity(rows)
        if not rows:
            return analysis
        timeline = build_timeline(rows)
        match_context = analyze_match_context(rows)
        tactical_evidence = analyze_tactical_evidence(rows)
        deep_context = analyze_deep_context(rows)
        analysis.update({
            "historical_timeline": timeline,
            "match_context": match_context,
            "tactical_evidence": tactical_evidence,
            "deep_context": deep_context,
            "historical_narrative": build_historical_narrative(
                rows, timeline, match_context, tactical_evidence, deep_context
            ),
        })
        return analysis

    def save_profile(self, scope: KTEScope, path: str | Path) -> dict:
        """Explicitly save one exploratory profile to a local versioned JSON archive."""
        destination = Path(path)
        destination.parent.mkdir(parents=True, exist_ok=True)
        payload = export_profile(self.profiles, scope)
        temporary = destination.with_name(destination.name + ".tmp")
        temporary.write_text(payload, encoding="utf-8")
        temporary.replace(destination)
        return {"status": "SAVED_LOCAL_ARCHIVE", "path": str(destination),
                "profile_event_count": len(self.profiles.rows(scope)),
                "persistent_storage": True, "database_written": False,
                "training_started": False, "validation_or_certification_performed": False}

    def restore_profile(self, scope: KTEScope, path: str | Path) -> dict:
        """Explicitly restore a compatible local archive into this process's memory."""
        source = Path(path)
        if not source.is_file():
            raise FileNotFoundError(f"profile_archive_not_found:{source}")
        result = restore_profile(self.profiles, scope, source.read_text(encoding="utf-8"))
        self.registry.register_team(scope)
        return {**result, "path": str(source), "persistent_storage": True,
                "database_written": False}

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
