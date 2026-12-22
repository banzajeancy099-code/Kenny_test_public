"""Evidence-preserving adapter for the Genoa 2023/24 KTE profile.

Consumes the curated match log and extracted Bzzoiro v2 artifact files.
Kickoff instants must be supplied from a verified source; dates are never
converted to invented midnight timestamps. KPE player rows are attached as
evidence only and are not promoted to KTE features without T-3h proof.
"""
from __future__ import annotations

from collections import defaultdict
from datetime import datetime, timezone
from zoneinfo import ZoneInfo
from typing import Iterable


class GenoaAdapterError(ValueError):
    """Input evidence is incomplete, ambiguous or inconsistent."""


def _text(value: object) -> str:
    return str(value or "").strip()


def _canonical_team(value: object) -> str:
    name = _text(value).casefold()
    aliases = {
        "ssc napoli": "napoli",
        "as roma": "roma",
        "ac milan": "milan",
        "hellas verona": "verona",
        "internazionale": "inter",
    }
    return aliases.get(name, name)


def build_verified_kickoff_map(
    lineup_rows: Iterable[dict], schedule_rows: Iterable[dict]
) -> dict[str, str]:
    """Join a published local-time schedule to Bzzoiro event IDs and convert Europe/Rome to UTC."""
    schedules = list(schedule_rows)
    lineups = list(lineup_rows)
    schedule_by_fixture = {}
    for row in schedules:
        key = (_text(row.get("date")), _canonical_team(row.get("home_team")),
               _canonical_team(row.get("away_team")))
        if key in schedule_by_fixture:
            raise GenoaAdapterError(f"duplicate_schedule_fixture:{key}")
        schedule_by_fixture[key] = row
    result = {}
    for event in lineups:
        key = (_text(event.get("date")), _canonical_team(event.get("home_team")),
               _canonical_team(event.get("away_team")))
        schedule = schedule_by_fixture.get(key)
        if schedule is None:
            raise GenoaAdapterError(f"missing_published_kickoff_schedule:{key}")
        local_time = _text(schedule.get("local_time"))
        timezone_name = _text(schedule.get("timezone"))
        if timezone_name != "Europe/Rome":
            raise GenoaAdapterError(f"unexpected_schedule_timezone:{timezone_name}")
        try:
            local = datetime.fromisoformat(f"{key[0]}T{local_time}").replace(
                tzinfo=ZoneInfo(timezone_name)
            )
        except (ValueError, KeyError) as exc:
            raise GenoaAdapterError(f"invalid_local_kickoff:{key}:{local_time}") from exc
        event_id = _text(event.get("event_id"))
        if not event_id or event_id in result:
            raise GenoaAdapterError(f"missing_or_duplicate_event_id:{event_id}")
        result[event_id] = local.astimezone(timezone.utc).isoformat(
            timespec="seconds"
        ).replace("+00:00", "Z")
    if len(result) != 38 or len(schedules) != 38:
        raise GenoaAdapterError(
            f"expected_38_verified_schedule_matches_got:{len(result)}_events_{len(schedules)}_schedule_rows"
        )
    return result


def _parse_instant(value: object, event_id: str) -> str:
    raw = _text(value)
    if not raw:
        raise GenoaAdapterError(f"missing_verified_kickoff_utc:{event_id}")
    candidate = raw[:-1] + "+00:00" if raw.endswith("Z") else raw
    try:
        parsed = datetime.fromisoformat(candidate)
    except ValueError as exc:
        raise GenoaAdapterError(f"invalid_kickoff_utc:{event_id}:{raw}") from exc
    if parsed.tzinfo is None or parsed.utcoffset() is None:
        raise GenoaAdapterError(f"kickoff_timezone_required:{event_id}")
    return parsed.astimezone(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")


def build_genoa_2023_24_rows(
    match_log_rows: Iterable[dict],
    lineup_rows: Iterable[dict],
    player_match_rows: Iterable[dict],
    kickoff_utc_by_event: dict[str, str],
    *,
    publication_proof_by_event: dict[str, bool] | None = None,
) -> list[dict]:
    """Join 38 fixtures, Bzzoiro event IDs/formations and player-match evidence.

    publication_proof_by_event must contain explicit True for eligible KPE
    evidence. Missing proof is treated as False. This function does not train.
    """
    matches = list(match_log_rows)
    lineups = list(lineup_rows)
    player_rows = list(player_match_rows)
    if len(matches) != 38:
        raise GenoaAdapterError(f"expected_38_match_log_rows_got:{len(matches)}")
    if len(lineups) != 38:
        raise GenoaAdapterError(f"expected_38_bzzoiro_lineups_got:{len(lineups)}")

    by_fixture: dict[tuple[str, str, str], list[dict]] = defaultdict(list)
    for item in lineups:
        key = (_text(item.get("date")), _canonical_team(item.get("home_team")), _canonical_team(item.get("away_team")))
        by_fixture[key].append(item)

    players_by_event: dict[str, list[dict]] = defaultdict(list)
    for player in player_rows:
        if _text(player.get("team_id")) != "59":
            continue
        event_id = _text(player.get("event_id"))
        if event_id:
            players_by_event[event_id].append(dict(player))

    proof = publication_proof_by_event or {}
    output = []
    used_events: set[str] = set()
    for match in matches:
        key = (_text(match.get("date")), _canonical_team(match.get("home_team")), _canonical_team(match.get("away_team")))
        candidates = [item for item in lineups if (_text(item.get("date")), _canonical_team(item.get("home_team")), _canonical_team(item.get("away_team"))) == key]
        if len(candidates) != 1:
            raise GenoaAdapterError(f"fixture_identity_not_unique:{key}:{len(candidates)}")
        event = candidates[0]
        event_id = _text(event.get("event_id"))
        if not event_id or event_id in used_events:
            raise GenoaAdapterError(f"missing_or_duplicate_event_id:{event_id}")
        used_events.add(event_id)
        home_id, away_id = _text(event.get("home_team_id")), _text(event.get("away_team_id"))
        if "59" not in (home_id, away_id) or home_id == away_id:
            raise GenoaAdapterError(f"genoa_not_exactly_one_side:{event_id}")

        payload = event.get("payload") or {}
        lineups_payload = payload.get("lineups") or {}
        side = "home" if home_id == "59" else "away"
        team_lineup = lineups_payload.get(side) or {}
        formation = _text(team_lineup.get("formation")) or None
        starters = team_lineup.get("players") or []
        substitutes = team_lineup.get("substitutes") or []
        def lineup_player(player: dict, status: str) -> dict:
            return {
                "player_id": _text(player.get("id")) or None,
                "name": _text(player.get("name")) or None,
                "short_name": _text(player.get("short_name")) or None,
                "source_position_code": _text(player.get("position")) or None,
                "jersey_number": player.get("jersey_number"),
                "captain": player.get("captain") is True,
                "lineup_status": status,
                "source": "Bzzoiro API v2 confirmed lineup",
            }
        lineup_evidence = (
            [lineup_player(player, "starter") for player in starters]
            + [lineup_player(player, "substitute") for player in substitutes]
        )

        attached_players = players_by_event.get(event_id, [])
        attached_players = [
            {key: (None if value == "" else value) for key, value in player.items()}
            for player in attached_players
        ]
        for player in attached_players:
            if _text(player.get("team_id")) != "59":
                raise GenoaAdapterError(f"foreign_player_team:{event_id}")
        verified = proof.get(event_id) is True
        output.append({
            "championship_id": "IT1",
            "competition_id": "SERIE_A",
            "season_id": "2023-24",
            "event_id": event_id,
            "home_team_id": home_id,
            "away_team_id": away_id,
            "home_team_name": _text(event.get("home_team")),
            "away_team_name": _text(event.get("away_team")),
            "home_goals": int(match["home_goals"]),
            "away_goals": int(match["away_goals"]),
            "kickoff_utc": _parse_instant(kickoff_utc_by_event.get(event_id), event_id),
            "formation": formation,
            "formation_source": "Bzzoiro API v2 lineup",
            "lineup_players": lineup_evidence,
            "lineup_starters_count": len(starters),
            "lineup_substitutes_count": len(substitutes),
            "lineup_status": _text(team_lineup.get("lineup_status")) or _text(payload.get("lineup_status")) or None,
            "kpe_player_match_rows": attached_players,
            "kpe_player_match_row_count": len(attached_players),
            "kpe_publication_verified_before_cutoff": verified,
            "kpe_evidence_source": "Bzzoiro API v2",
            "kpe_metrics": {},
        })

    if len(used_events) != 38:
        raise GenoaAdapterError(f"expected_38_unique_event_ids_got:{len(used_events)}")
    missing_player_events = sorted(event_id for event_id in used_events if event_id not in players_by_event)
    if missing_player_events:
        raise GenoaAdapterError(f"missing_genoa_player_rows_for_events:{missing_player_events}")
    return sorted(output, key=lambda row: (row["kickoff_utc"], row["event_id"]))
