"""Evidence-preserving adapter for the Genoa 2023/24 KTE profile.

Consumes the curated match log and extracted Bzzoiro v2 artifact files.
Kickoff instants must be supplied from a verified source; dates are never
converted to invented midnight timestamps. KPE player rows are attached as
evidence only and are not promoted to KTE features without T-3h proof.
"""
from __future__ import annotations

from collections import defaultdict
from datetime import datetime, timezone
from typing import Iterable


class GenoaAdapterError(ValueError):
    """Input evidence is incomplete, ambiguous or inconsistent."""


def _text(value: object) -> str:
    return str(value or "").strip()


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
        key = (_text(item.get("date")), _text(item.get("home_team")), _text(item.get("away_team")))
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
        key = (_text(match.get("date")), _text(match.get("home_team")), _text(match.get("away_team")))
        candidates = by_fixture.get(key, [])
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

        attached_players = players_by_event.get(event_id, [])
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
