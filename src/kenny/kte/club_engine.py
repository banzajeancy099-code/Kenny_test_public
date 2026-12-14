"""Moteur descriptif longitudinal des clubs, sans entraînement ni accès base.

Il reconstruit l'état sportif après chaque match de championnat. Les labels
tactiques ne sont jamais déduits des scores : ils exigent des observations
certifiées fournies séparément.
"""
from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass, field
from datetime import datetime
from math import isfinite
from typing import Mapping, Sequence

from kenny.domain.models import CompetitionKind, Match

TACTICAL_LABELS = frozenset({
    "low_block", "mid_block", "high_block", "high_press", "mid_press",
    "low_press", "attacking", "possession_build_up", "direct_play",
    "counter_attack", "wide_play", "protective_defending", "balanced",
    "open_game",
})


@dataclass(frozen=True, slots=True)
class ClubMatchRecord:
    match_id: str
    competition_id: str
    season_id: str
    team_id: str
    opponent_id: str
    kickoff: datetime
    venue: str
    goals_for: int
    goals_against: int
    points_earned: int
    result: str
    season_progress: float | None
    season_phase: str | None
    matches_played: int
    points_total: int
    goals_for_total: int
    goals_against_total: int
    goal_difference: int
    points_per_match: float
    goals_for_per_match: float
    goals_against_per_match: float
    wins: int
    draws: int
    losses: int
    home_matches: int
    home_points: int
    away_matches: int
    away_points: int
    form: tuple[str, ...]
    # État strictement antérieur au coup d'envoi : utiliser ces champs pour
    # toute caractéristique destinée à une prédiction pré-match.
    pre_match_matches_played: int = 0
    pre_match_points_total: int = 0
    pre_match_goals_for_total: int = 0
    pre_match_goals_against_total: int = 0
    pre_match_form: tuple[str, ...] = ()


@dataclass(slots=True)
class _TeamState:
    matches: int = 0
    points: int = 0
    gf: int = 0
    ga: int = 0
    wins: int = 0
    draws: int = 0
    losses: int = 0
    home_matches: int = 0
    home_points: int = 0
    away_matches: int = 0
    away_points: int = 0
    form: list[str] = field(default_factory=list)

    def add(self, result: str, gf: int, ga: int, venue: str) -> int:
        earned = 3 if result == "W" else 1 if result == "D" else 0
        self.matches += 1
        self.points += earned
        self.gf += gf
        self.ga += ga
        if result == "W":
            self.wins += 1
        elif result == "D":
            self.draws += 1
        else:
            self.losses += 1
        if venue == "home":
            self.home_matches += 1
            self.home_points += earned
        else:
            self.away_matches += 1
            self.away_points += earned
        self.form.append(result)
        return earned


def _phase(progress: float) -> str:
    if progress < 0.10:
        return "season_start"
    if progress < 0.25:
        return "early_followup"
    if progress < 0.50:
        return "pre_midseason"
    if progress < 0.65:
        return "post_midseason"
    if progress < 0.90:
        return "pre_season_end"
    return "season_end"


def _result(gf: int, ga: int) -> str:
    return "W" if gf > ga else "D" if gf == ga else "L"


def build_club_timeline(
    matches: Sequence[Match],
    *,
    competition_id: str,
    season_id: str,
    expected_fixture_count: int | None = None,
) -> list[ClubMatchRecord]:
    """Build chronological per-club records for one league and one season.

    Pass the complete fixture calendar (including not-yet-played fixtures) to
    enable season phases. If the expected count is absent or does not match,
    progress/phase remain None. Simultaneous kickoffs are processed atomically.
    """
    if not competition_id.strip() or not season_id.strip():
        raise ValueError("competition_and_season_required")
    if expected_fixture_count is not None and expected_fixture_count < 1:
        raise ValueError("expected_fixture_count_must_be_positive")

    fixtures = [
        m for m in matches
        if m.competition_id == competition_id
        and m.season_id == season_id
        and m.competition_kind is CompetitionKind.LEAGUE
    ]
    ids = [m.match_id for m in fixtures]
    if len(ids) != len(set(ids)):
        raise ValueError("duplicate_match_id")
    if not fixtures:
        return []

    fixtures.sort(key=lambda m: (m.kickoff, m.match_id))
    schedule_is_certified = (
        expected_fixture_count is not None
        and len(fixtures) == expected_fixture_count
    )
    progress_by_id: dict[str, float] = {}
    if schedule_is_certified:
        by_time: dict[datetime, list[Match]] = defaultdict(list)
        for fixture in fixtures:
            by_time[fixture.kickoff].append(fixture)
        index = 0
        denominator = max(expected_fixture_count - 1, 1)
        for kickoff in sorted(by_time):
            group = by_time[kickoff]
            progress = (index + (len(group) - 1) / 2) / denominator
            for fixture in group:
                progress_by_id[fixture.match_id] = min(1.0, max(0.0, progress))
            index += len(group)

    states: dict[str, _TeamState] = defaultdict(_TeamState)
    records: list[ClubMatchRecord] = []
    by_time = defaultdict(list)
    for fixture in fixtures:
        by_time[fixture.kickoff].append(fixture)

    for kickoff in sorted(by_time):
        group = by_time[kickoff]
        participating: list[str] = []
        for fixture in group:
            participating.extend((fixture.home_team_id, fixture.away_team_id))
        if len(participating) != len(set(participating)):
            raise ValueError("team_has_multiple_simultaneous_fixtures")

        completed = [
            m for m in group
            if m.status.lower() == "finished"
            and m.home_goals is not None
            and m.away_goals is not None
        ]
        pending = [
            m for m in group
            if m.status.lower() == "finished"
            and (m.home_goals is None or m.away_goals is None)
        ]
        if pending:
            raise ValueError("finished_match_missing_final_score")

        # Compute both teams' records from the same pre-kickoff state.
        pending_records: list[tuple[Match, str, str, int, int, str, int, float | None, int, int, int, int, tuple[str, ...]]] = []
        for match in completed:
            progress = progress_by_id.get(match.match_id)
            for team_id, opponent_id, venue, gf, ga in (
                (match.home_team_id, match.away_team_id, "home", match.home_goals, match.away_goals),
                (match.away_team_id, match.home_team_id, "away", match.away_goals, match.home_goals),
            ):
                state = states[team_id]
                result = _result(gf, ga)
                earned = 3 if result == "W" else 1 if result == "D" else 0
                pending_records.append((
                    match, team_id, opponent_id, gf, ga, venue, earned, progress,
                    state.matches, state.points, state.gf, state.ga, tuple(state.form[-5:]),
                ))

        # Apply all simultaneous results only after the group has been observed.
        for match in completed:
            home_result = _result(match.home_goals, match.away_goals)
            away_result = _result(match.away_goals, match.home_goals)
            states[match.home_team_id].add(home_result, match.home_goals, match.away_goals, "home")
            states[match.away_team_id].add(away_result, match.away_goals, match.home_goals, "away")

        for (match, team_id, opponent_id, gf, ga, venue, earned, progress,
             pre_matches, pre_points, pre_gf, pre_ga, pre_form) in pending_records:
            state = states[team_id]
            result = _result(gf, ga)
            records.append(ClubMatchRecord(
                match_id=match.match_id,
                competition_id=competition_id,
                season_id=season_id,
                team_id=team_id,
                opponent_id=opponent_id,
                kickoff=kickoff,
                venue=venue,
                goals_for=gf,
                goals_against=ga,
                points_earned=earned,
                result=result,
                season_progress=progress,
                season_phase=_phase(progress) if progress is not None else None,
                matches_played=state.matches,
                points_total=state.points,
                goals_for_total=state.gf,
                goals_against_total=state.ga,
                goal_difference=state.gf - state.ga,
                points_per_match=state.points / state.matches,
                goals_for_per_match=state.gf / state.matches,
                goals_against_per_match=state.ga / state.matches,
                wins=state.wins,
                draws=state.draws,
                losses=state.losses,
                home_matches=state.home_matches,
                home_points=state.home_points,
                away_matches=state.away_matches,
                away_points=state.away_points,
                form=tuple(state.form[-5:]),
                pre_match_matches_played=pre_matches,
                pre_match_points_total=pre_points,
                pre_match_goals_for_total=pre_gf,
                pre_match_goals_against_total=pre_ga,
                pre_match_form=pre_form,
            ))

    return sorted(records, key=lambda r: (r.kickoff, r.match_id, r.team_id))


@dataclass(frozen=True, slots=True)
class TrajectoryChange:
    team_id: str
    match_id: str
    kickoff: datetime
    previous_matches: int
    recent_matches: int
    previous_points_per_match: float
    recent_points_per_match: float
    points_per_match_delta: float
    previous_goals_for_per_match: float
    recent_goals_for_per_match: float
    goals_for_per_match_delta: float
    previous_goals_against_per_match: float
    recent_goals_against_per_match: float
    goals_against_per_match_delta: float
    direction: str


def detect_trajectory_changes(
    timeline: Sequence[ClubMatchRecord],
    *,
    window_size: int = 5,
    minimum_ppm_delta: float = 0.4,
) -> list[TrajectoryChange]:
    """Compare two adjacent windows; output descriptive shifts, not causes."""
    if window_size < 2:
        raise ValueError("window_size_must_be_at_least_two")
    if not isfinite(minimum_ppm_delta) or minimum_ppm_delta < 0:
        raise ValueError("minimum_ppm_delta_must_be_nonnegative")
    by_team: dict[str, list[ClubMatchRecord]] = defaultdict(list)
    for row in timeline:
        by_team[row.team_id].append(row)

    changes: list[TrajectoryChange] = []
    for team_id, rows in by_team.items():
        rows.sort(key=lambda r: (r.kickoff, r.match_id))
        for index in range(2 * window_size, len(rows) + 1):
            previous = rows[index - 2 * window_size:index - window_size]
            recent = rows[index - window_size:index]

            def mean(items: Sequence[ClubMatchRecord], field_name: str) -> float:
                return sum(getattr(x, field_name) for x in items) / len(items)

            previous_ppm = mean(previous, "points_earned")
            recent_ppm = mean(recent, "points_earned")
            delta = recent_ppm - previous_ppm
            if abs(delta) < minimum_ppm_delta:
                continue
            previous_gf = mean(previous, "goals_for")
            recent_gf = mean(recent, "goals_for")
            previous_ga = mean(previous, "goals_against")
            recent_ga = mean(recent, "goals_against")
            changes.append(TrajectoryChange(
                team_id=team_id,
                match_id=recent[-1].match_id,
                kickoff=recent[-1].kickoff,
                previous_matches=len(previous),
                recent_matches=len(recent),
                previous_points_per_match=previous_ppm,
                recent_points_per_match=recent_ppm,
                points_per_match_delta=delta,
                previous_goals_for_per_match=previous_gf,
                recent_goals_for_per_match=recent_gf,
                goals_for_per_match_delta=recent_gf - previous_gf,
                previous_goals_against_per_match=previous_ga,
                recent_goals_against_per_match=recent_ga,
                goals_against_per_match_delta=recent_ga - previous_ga,
                direction="improving" if delta > 0 else "declining",
            ))
    return sorted(changes, key=lambda x: (x.kickoff, x.team_id, x.match_id))


@dataclass(frozen=True, slots=True)
class TacticalObservation:
    match_id: str
    team_id: str
    labels: tuple[str, ...]
    evidence: Mapping[str, float | str]
    source: str
    observed_at: datetime
    certified: bool = False


@dataclass(frozen=True, slots=True)
class TacticalAdmission:
    accepted: tuple[TacticalObservation, ...]
    rejected: tuple[tuple[TacticalObservation, str], ...]


def admit_tactical_observations(
    observations: Sequence[TacticalObservation],
) -> TacticalAdmission:
    """Admit explicit sourced labels only; never infer tactics from FT scores."""
    accepted: list[TacticalObservation] = []
    rejected: list[tuple[TacticalObservation, str]] = []
    for item in observations:
        reason = None
        if not item.match_id.strip() or not item.team_id.strip():
            reason = "match_and_team_required"
        elif not item.source.strip():
            reason = "source_required"
        elif item.observed_at.tzinfo is None or item.observed_at.utcoffset() is None:
            reason = "observed_at_must_be_timezone_aware"
        elif not item.certified:
            reason = "tactical_source_not_certified"
        elif not item.labels or any(label not in TACTICAL_LABELS for label in item.labels):
            reason = "unknown_or_missing_tactical_label"
        elif len(item.evidence) < 2:
            reason = "at_least_two_evidence_fields_required"
        elif any(
            value is None
            or (isinstance(value, float) and not isfinite(value))
            or (isinstance(value, str) and not value.strip())
            for value in item.evidence.values()
        ):
            reason = "invalid_evidence_value"
        if reason:
            rejected.append((item, reason))
        else:
            accepted.append(item)
    return TacticalAdmission(tuple(accepted), tuple(rejected))
