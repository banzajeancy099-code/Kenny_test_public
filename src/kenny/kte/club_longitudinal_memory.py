"""Mémoire longitudinale des clubs sur plusieurs saisons KTE.

Mémoire descriptive en mémoire vive / fichiers d'entraînement uniquement :
aucun client Neon, SQL, réseau ou mécanisme de persistance externe.
Les saisons restent séparées par championnat et ordonnées explicitement.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from typing import Sequence

from .longitudinal_engines import Provenance, admissible_before


@dataclass(frozen=True, slots=True)
class ClubSeasonSnapshot:
    competition_id: str
    club_id: str
    season_id: str
    season_order: int
    matches_played: int
    points: int | None
    goals_for: int | None
    goals_against: int | None
    league_position: int | None
    provenance: Provenance

    def __post_init__(self) -> None:
        for name in ("competition_id", "club_id", "season_id"):
            if not getattr(self, name).strip():
                raise ValueError(f"{name}_required")
        if self.season_order < 0 or self.matches_played < 0:
            raise ValueError("negative_season_order_or_matches")
        for name in ("points", "goals_for", "goals_against", "league_position"):
            value = getattr(self, name)
            if value is not None and value < 0:
                raise ValueError(f"{name}_must_be_nonnegative")


@dataclass(frozen=True, slots=True)
class ClubSeasonDelta:
    from_season: str
    to_season: str
    points_per_match_change: float | None
    goals_for_per_match_change: float | None
    goals_against_per_match_change: float | None
    position_change: int | None
    status: str


@dataclass(frozen=True, slots=True)
class ClubLongitudinalMemory:
    competition_id: str
    club_id: str
    snapshots: tuple[ClubSeasonSnapshot, ...]
    transitions: tuple[ClubSeasonDelta, ...]
    seasons_missing: tuple[str, ...]
    interpretation: str


def _rate(total: int | None, matches: int) -> float | None:
    if total is None or matches == 0:
        return None
    return total / matches


def build_club_longitudinal_memory(
    snapshots: Sequence[ClubSeasonSnapshot],
    decision_time: datetime,
    expected_seasons: Sequence[str] = ("2023/24", "2024/25", "2025/26"),
) -> tuple[ClubLongitudinalMemory, ...]:
    """Construit une mémoire par club+championnat, sans fusionner les compétitions.

    Les snapshots incomplets restent incomplets. Les deltas comparent uniquement
    deux saisons consécutives présentes dans la séquence attendue.
    """
    if decision_time.tzinfo is None or decision_time.utcoffset() is None:
        raise ValueError("decision_time_must_be_timezone_aware")
    if len(set(expected_seasons)) != len(expected_seasons):
        raise ValueError("duplicate_expected_season")
    if not expected_seasons or any(not season.strip() for season in expected_seasons):
        raise ValueError("expected_seasons_required")

    groups: dict[tuple[str, str], list[ClubSeasonSnapshot]] = {}
    unique: set[tuple[str, str, str]] = set()
    expected_set = set(expected_seasons)
    for row in snapshots:
        # La mémoire historique conserve uniquement les saisons explicitement demandées.
        # La saison courante (ex. 2026/27) reste dans un bloc de suivi séparé.
        if row.season_id not in expected_set:
            continue
        key = (row.competition_id, row.club_id, row.season_id)
        if key in unique:
            raise ValueError("duplicate_club_competition_season")
        unique.add(key)
        if admissible_before(row.provenance, decision_time):
            groups.setdefault((row.competition_id, row.club_id), []).append(row)

    memories: list[ClubLongitudinalMemory] = []
    for (competition, club), rows in sorted(groups.items()):
        rows.sort(key=lambda item: (item.season_order, item.season_id))
        if len({row.season_order for row in rows}) != len(rows):
            raise ValueError("duplicate_season_order_for_club")
        by_season = {row.season_id: row for row in rows}
        missing = tuple(season for season in expected_seasons if season not in by_season)
        transitions: list[ClubSeasonDelta] = []
        for index in range(1, len(expected_seasons)):
            previous_id, current_id = expected_seasons[index - 1:index + 1]
            previous, current = by_season.get(previous_id), by_season.get(current_id)
            if previous is None or current is None:
                continue
            p0, p1 = _rate(previous.points, previous.matches_played), _rate(current.points, current.matches_played)
            gf0, gf1 = _rate(previous.goals_for, previous.matches_played), _rate(current.goals_for, current.matches_played)
            ga0, ga1 = _rate(previous.goals_against, previous.matches_played), _rate(current.goals_against, current.matches_played)
            transitions.append(ClubSeasonDelta(
                previous_id, current_id,
                None if p0 is None or p1 is None else p1 - p0,
                None if gf0 is None or gf1 is None else gf1 - gf0,
                None if ga0 is None or ga1 is None else ga1 - ga0,
                None if previous.league_position is None or current.league_position is None
                     else previous.league_position - current.league_position,
                "descriptive_change_not_causal",
            ))
        memories.append(ClubLongitudinalMemory(
            competition, club, tuple(rows), tuple(transitions), missing,
            "observed_trajectory_only; no causal attribution",
        ))
    return tuple(memories)
