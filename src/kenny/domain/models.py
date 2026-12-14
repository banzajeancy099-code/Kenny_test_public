"""Modèles immuables du domaine football."""

from dataclasses import dataclass
from datetime import datetime
from enum import StrEnum


class CompetitionKind(StrEnum):
    LEAGUE = "league"
    CUP = "cup"
    FRIENDLY = "friendly"
    INTERNATIONAL = "international"


@dataclass(frozen=True, slots=True)
class Match:
    match_id: str
    competition_id: str
    season_id: str
    home_team_id: str
    away_team_id: str
    kickoff: datetime
    competition_kind: CompetitionKind
    status: str
    home_goals: int | None = None
    away_goals: int | None = None

    def __post_init__(self) -> None:
        if self.kickoff.tzinfo is None or self.kickoff.utcoffset() is None:
            raise ValueError("kickoff must be timezone-aware")
        for name in ("match_id", "competition_id", "season_id", "home_team_id", "away_team_id"):
            if not getattr(self, name).strip():
                raise ValueError(f"{name} must not be empty")
        if self.home_team_id == self.away_team_id:
            raise ValueError("a team cannot play against itself")
        for score in (self.home_goals, self.away_goals):
            if score is not None and score < 0:
                raise ValueError("scores must be non-negative")


@dataclass(frozen=True, slots=True)
class MatchContext:
    """Informations disponibles au moment de la décision pré-match."""

    match: Match
    decision_time: datetime

    def __post_init__(self) -> None:
        if self.decision_time.tzinfo is None or self.decision_time.utcoffset() is None:
            raise ValueError("decision_time must be timezone-aware")
        if self.decision_time >= self.match.kickoff:
            raise ValueError("decision_time must be strictly before kickoff")
