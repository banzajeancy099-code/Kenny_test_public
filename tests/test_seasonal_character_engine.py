from kenny.kte.seasonal_character_engine import build_season_character_memory
import pytest


def row(i, home="A", away="B", hg=2, ag=1, phase=1, date=None):
    return {
        "event_id": str(i), "competition_id": "4", "competition_kind": "league",
        "season": "2023_24", "kickoff_utc": date or f"2023-08-{19+i:02d}T15:00:00+00:00",
        "phase_6": str(phase), "home_team_id": home, "home_team_name": home,
        "away_team_id": away, "away_team_name": away,
        "target_home_goals": str(hg), "target_away_goals": str(ag),
    }


def test_builds_independent_championship_and_club_memories():
    result = build_season_character_memory([
        row(1, hg=2, ag=1, phase=1), row(2, home="B", away="A", hg=0, ag=0, phase=2)
    ])
    assert result["status"] == "EXPERIMENTAL_DESCRIPTIVE_MEMORY_NOT_CERTIFIED"
    assert result["matches_processed"] == 2
    assert result["clubs_processed"] == 2
    assert result["championship_memory"]["season_profile"]["goals_per_match"] == 1.5
    a = next(x for x in result["club_memories"] if x["club_id"] == "A")
    assert a["season_profile"]["matches"] == 2
    assert a["phase_profiles"]["1"]["matches"] == 1
    assert a["phase_profiles"]["2"]["matches"] == 1
    assert len(a["chronological_trajectory"]) == 2


def test_does_not_mix_competitions_or_seasons():
    rows = [row(1), {**row(2), "competition_id": "5"}]
    with pytest.raises(ValueError, match="one_competition_and_one_season"):
        build_season_character_memory(rows)


def test_rejects_cups_friendlies_and_duplicate_ids():
    with pytest.raises(ValueError, match="non_league_fixture"):
        build_season_character_memory([{**row(1), "competition_kind": "cup"}])
    with pytest.raises(ValueError, match="duplicate_event_id"):
        build_season_character_memory([row(1), row(1)])


def test_keeps_empty_phases_explicit_and_does_not_impute():
    result = build_season_character_memory([row(1, phase=1)])
    assert result["championship_memory"]["phase_profiles"]["6"]["matches"] == 0
    assert result["championship_memory"]["phase_profiles"]["6"]["goals_per_match"] is None
    assert result["club_memories"][0]["phase_profiles"]["6"]["matches"] == 0


def test_never_uses_over_under_target_odds_or_h2h():
    result = build_season_character_memory([row(1)])
    assert result["safety"]["over_under_target_used"] is False
    assert result["safety"]["odds_used"] is False
    assert result["safety"]["h2h_used"] is False


def test_requires_phase_and_real_scores():
    with pytest.raises(ValueError):
        build_season_character_memory([{**row(1), "phase_6": ""}])
    with pytest.raises(ValueError):
        build_season_character_memory([{**row(1), "target_home_goals": ""}])
