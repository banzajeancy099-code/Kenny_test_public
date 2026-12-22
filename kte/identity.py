"""KTE identity and incremental-ingestion contract.
This module registers data scopes only. It does not validate/certify datasets,
fit models, write to Neon, or deploy anything.
"""
from __future__ import annotations
from dataclasses import asdict, dataclass
from typing import Iterable

class IdentityError(ValueError):
    """Raised when a KTE input has missing or conflicting identity."""

@dataclass(frozen=True)
class KTEScope:
    championship_id: str
    championship_name: str
    competition_id: str
    competition_type: str
    season_id: str
    season_label: str
    team_id: str
    team_name: str
    source: str

    def __post_init__(self) -> None:
        for field in ("championship_id", "championship_name", "competition_id", "competition_type", "season_id", "season_label", "team_id", "team_name", "source"):
            value = getattr(self, field)
            if not isinstance(value, str) or not value.strip():
                raise IdentityError(f"missing_identity:{field}")
        if self.competition_type not in {"league", "cup", "playoff", "other"}:
            raise IdentityError("unsupported_competition_type")

    @property
    def championship_model_key(self) -> str:
        return f"{self.championship_id}:{self.competition_id}:{self.competition_type}"

    @property
    def season_key(self) -> str:
        return f"{self.championship_model_key}:{self.season_id}"

    @property
    def team_profile_key(self) -> str:
        return f"{self.season_key}:{self.team_id}"

    def as_record(self) -> dict[str, str]:
        return asdict(self)

class KTEProgressiveRegistry:
    """In-memory identity registry; intentionally does not fit or certify."""
    def __init__(self) -> None:
        self._teams: dict[str, KTEScope] = {}
        self._events: dict[str, set[str]] = {}

    def register_team(self, scope: KTEScope) -> str:
        key = scope.team_profile_key
        existing = self._teams.get(key)
        if existing is not None and existing != scope:
            raise IdentityError(f"team_identity_conflict:{key}")
        for other_key, other in self._teams.items():
            if other.team_id == scope.team_id and other_key != key:
                if other.championship_id != scope.championship_id and other.source == scope.source:
                    raise IdentityError(f"team_id_reused_across_championships:{scope.team_id}")
        self._teams[key] = scope
        return key

    def register_event(self, scope: KTEScope, event_id: str) -> None:
        if scope.team_profile_key not in self._teams:
            raise IdentityError("team_must_be_registered_before_events")
        if not isinstance(event_id, str) or not event_id.strip():
            raise IdentityError("missing_event_id")
        event_key = f"{scope.season_key}:{event_id}"
        teams_for_event = self._events.setdefault(event_key, set())
        if scope.team_id in teams_for_event:
            raise IdentityError(f"duplicate_event_for_team:{event_id}")
        # One fixture legitimately belongs to both participating team profiles.
        teams_for_event.add(scope.team_id)

    def add_team_batch(self, scope: KTEScope, event_ids: Iterable[str]) -> dict:
        self.register_team(scope)
        added = 0
        for event_id in event_ids:
            self.register_event(scope, event_id)
            added += 1
        return {"status": "EXPLORATORY_REGISTRATION_ONLY", "team_profile_key": scope.team_profile_key,
                "championship_model_key": scope.championship_model_key, "events_registered": added,
                "registered_teams_in_scope": self.team_count(scope), "championship_complete_required": False,
                "training_started": False, "validation_or_certification_performed": False,
                "neon_written": False, "deployment": False}

    def team_count(self, scope: KTEScope) -> int:
        return sum(1 for item in self._teams.values() if item.season_key == scope.season_key)

    def select_team_rows(self, rows: Iterable[dict], scope: KTEScope) -> list[dict]:
        """Select only rows carrying the exact championship/competition/season/team identity."""
        required = ("championship_id", "competition_id", "season_id", "team_id")
        selected = []
        for index, row in enumerate(rows):
            missing = [field for field in required if field not in row or row[field] in (None, "")]
            if missing:
                raise IdentityError(f"row_{index}_missing_scope_fields:{missing}")
            if all(str(row[field]) == str(getattr(scope, field)) for field in required):
                selected.append(row)
        if not selected:
            raise IdentityError(f"no_rows_for_team_scope:{scope.team_profile_key}")
        return selected
    def team_profiles(self) -> list[dict[str, str]]:
        return [scope.as_record() for scope in self._teams.values()]
