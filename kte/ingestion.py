"""Team-scoped KTE ingestion. Data preparation only; never trains or certifies."""
from __future__ import annotations
from typing import Iterable
from .identity import IdentityError, KTEScope, KTEProgressiveRegistry

REQUIRED_MATCH_FIELDS = ("event_id", "home_team_id", "away_team_id", "home_team_name", "away_team_name", "home_goals", "away_goals", "kickoff_utc")

def build_team_match_rows(rows: Iterable[dict], scope: KTEScope, registry: KTEProgressiveRegistry) -> list[dict]:
    """Create one team-perspective row per fixture for exactly one team scope.

    Input rows must already be restricted to the declared competition and season
    and include the standard identity fields. Missing values stay missing.
    """
    materialized = list(rows)
    if not materialized:
        raise IdentityError("empty_input_rows")
    # Match-level source rows identify both participants; they do not need an
    # artificial single team_id column. Scope the competition/season first,
    # then select fixtures where the requested team is exactly one participant.
    selected = []
    for index, row in enumerate(materialized):
        missing_scope = [field for field in ("championship_id", "competition_id", "season_id")
                         if field not in row or row[field] in (None, "")]
        if missing_scope:
            raise IdentityError(f"row_{index}_missing_scope_fields:{missing_scope}")
        if any(str(row[field]) != str(getattr(scope, field))
               for field in ("championship_id", "competition_id", "season_id")):
            continue
        home_id, away_id = str(row.get("home_team_id", "")), str(row.get("away_team_id", ""))
        if home_id == scope.team_id and away_id == scope.team_id:
            raise IdentityError(f"row_{index}_team_not_exactly_one_side:{scope.team_id}")
        if (home_id == scope.team_id) != (away_id == scope.team_id):
            selected.append(row)
    if not selected:
        raise IdentityError(f"no_rows_for_team_scope:{scope.team_profile_key}")
    output = []
    for index, row in enumerate(selected):
        missing = [field for field in REQUIRED_MATCH_FIELDS if field not in row or row[field] in (None, "")]
        if missing:
            raise IdentityError(f"row_{index}_missing_match_fields:{missing}")
        home = str(row["home_team_id"]) == scope.team_id
        away = str(row["away_team_id"]) == scope.team_id
        if home == away:
            raise IdentityError(f"row_{index}_team_not_exactly_one_side:{scope.team_id}")
        for field in ("championship_id", "competition_id", "season_id"):
            if str(row[field]) != str(getattr(scope, field)):
                raise IdentityError(f"row_{index}_scope_mismatch:{field}")
        gf = row["home_goals"] if home else row["away_goals"]
        ga = row["away_goals"] if home else row["home_goals"]
        if gf in (None, "") or ga in (None, ""):
            goals_for = goals_against = None
            points = result = None
        else:
            goals_for, goals_against = int(gf), int(ga)
            points = 3 if goals_for > goals_against else 1 if goals_for == goals_against else 0
            result = "W" if points == 3 else "D" if points == 1 else "L"
        normalized = dict(row)
        normalized.update({
            "kte_team_profile_key": scope.team_profile_key,
            "kte_championship_model_key": scope.championship_model_key,
            "kte_team_id": scope.team_id,
            "kte_team_name": scope.team_name,
            "kte_opponent_id": str(row["away_team_id"] if home else row["home_team_id"]),
            "kte_opponent_name": str(row["away_team_name"] if home else row["home_team_name"]),
            "kte_venue": "home" if home else "away",
            "kte_goals_for": goals_for,
            "kte_goals_against": goals_against,
            "kte_points": points,
            "kte_result": result,
        })
        output.append(normalized)
    return sorted(output, key=lambda item: (str(item["kickoff_utc"]), str(item["event_id"])))
