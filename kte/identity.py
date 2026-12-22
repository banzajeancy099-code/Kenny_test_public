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
        self._events: dict[str, str] = {}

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
        previous_team = self._events.get(event_key)
        if previous_team is not None:
            if previous_team != scope.team_id:
                raise IdentityError(f"event_team_conflict:{event_id}")
            raise IdentityError(f"duplicate_event_for_team:{event_id}")
        self._events[event_key] = scope.team_id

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

    def team_profiles(self) -> list[dict[str, str]]:
        return [scope.as_record() for scope in self._teams.values()]
