"""Tests d'intégration sur des matchs entièrement fictifs multi-saisons.

Ces événements servent uniquement à vérifier les moteurs KTE. Ils ne sont
ni des résultats réels, ni des preuves certifiées, ni des données d'entraînement.
"""
import json
from datetime import UTC, datetime, timedelta
from pathlib import Path

from kenny.domain.models import CompetitionKind, Match
from kenny.kte.longitudinal_engines import (
    LeagueMatchObservation, PlayerMatchContribution, Provenance,
    build_championship_profiles, build_player_profiles,
)
from kenny.kte.club_engine import build_club_timeline

FIXTURE = Path(__file__).parent / "fixtures" / "kte_synthetic_multiseason_matches.json"
DECISION = datetime(2026, 12, 16, tzinfo=UTC)


def load_events():
    payload = json.loads(FIXTURE.read_text(encoding="utf-8"))
    assert payload["synthetic_only"] is True
    assert len(payload["events"]) == 12
    return payload


def test_synthetic_matches_exercise_club_championship_and_player_engines():
    payload = load_events()
    events = payload["events"]
    all_matches = []
    league_observations = []
    player_rows = []

    for event in events:
        kickoff = datetime.fromisoformat(event["kickoff"].replace("Z", "+00:00"))
        provenance = Provenance(
            "synthetic-fixture",
            kickoff + timedelta(hours=1),
            kickoff + timedelta(hours=2),
            True,
            "synthetic-v1",
        )
        match = Match(
            event["match_id"], event["competition_id"], event["season_id"],
            event["home_team_id"], event["away_team_id"], kickoff,
            CompetitionKind.LEAGUE, event["status"],
            event["home_goals"], event["away_goals"],
        )
        all_matches.append(match)
        league_observations.append(LeagueMatchObservation(
            event["competition_id"], event["season_id"], event["match_id"],
            kickoff, event["home_goals"], event["away_goals"], provenance,
        ))
        player_rows.append(PlayerMatchContribution(
            "SYN-PLAYER-1", event["home_team_id"], event["match_id"], kickoff,
            90, True, 1 if event["home_goals"] > 0 else 0, 0,
            3, 1, 2, 4, 0.25, 0.10, "synthetic-xg", "synthetic-xa",
            provenance, competition_id=event["competition_id"],
            competition_kind="league", season_id=event["season_id"],
        ))

    # Le moteur de club est exécuté séparément par compétition et saison.
    club_rows = []
    for season in payload["seasons"]:
        season_matches = [m for m in all_matches if m.season_id == season]
        timeline = build_club_timeline(
            season_matches, competition_id=payload["competition_id"],
            season_id=season, expected_fixture_count=4,
        )
        club_rows.extend(row for row in timeline if row.team_id == "SYN-CLUB-A")
        assert len([row for row in timeline if row.team_id == "SYN-CLUB-A"]) == 4

    assert len(club_rows) == 12
    for season in payload["seasons"]:
        rows = sorted((r for r in club_rows if r.season_id == season), key=lambda r: r.kickoff)
        assert [r.pre_match_matches_played for r in rows] == [0, 1, 2, 3]
        assert all(r.competition_id == payload["competition_id"] for r in rows)

    championship = build_championship_profiles(league_observations, DECISION)
    assert len(championship) == 3
    assert {row.season_id for row in championship} == set(payload["seasons"])
    assert all(row.matches == 4 for row in championship)
    assert all(row.competition_id == payload["competition_id"] for row in championship)

    players = build_player_profiles(player_rows, DECISION)
    assert len(players) == 3
    assert {row.season_id for row in players} == set(payload["seasons"])
    assert all(row.matches == 4 and row.minutes == 360 for row in players)
    assert all(row.xg_by_provider == {"synthetic-xg": 1.0} for row in players)


def test_synthetic_fixture_cannot_be_mistaken_for_real_source_evidence():
    payload = load_events()
    assert all(event["synthetic"] is True for event in payload["events"])
    assert "not real matches" in payload["warning"].lower()
