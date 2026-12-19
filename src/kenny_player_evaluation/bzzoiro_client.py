from __future__ import annotations
import json, os, time, urllib.error, urllib.parse, urllib.request
from datetime import datetime, timezone

BASE_URL = "https://sports.bzzoiro.com/api/v2"
PAGE_SIZE = 200
TIMEOUT = 30

class BzzoiroError(RuntimeError):
    pass

class BzzoiroClient:
    """Read-only Bzzoiro v2 client. Never requests odds or prediction endpoints."""
    def __init__(self, api_key=None, backup_key=None, opener=None, sleep=time.sleep):
        self.api_key = api_key or os.environ.get("BZZOIRO_API_KEY_5") or os.environ.get("BZZOIRO_API_KEY")
        self.backup_key = backup_key or os.environ.get("BZZOIRO_API_KEY")
        self.opener = opener or urllib.request.urlopen
        self.sleep = sleep
        if not self.api_key:
            raise BzzoiroError("Clé Bzzoiro absente : BZZOIRO_API_KEY_5 ou BZZOIRO_API_KEY.")

    def get(self, path, params=None):
        query = urllib.parse.urlencode(params or {})
        url = BASE_URL + path + (("?" + query) if query else "")
        keys = [self.api_key]
        if self.backup_key and self.backup_key != self.api_key:
            keys.append(self.backup_key)
        last = None
        for key in keys:
            for attempt in range(5):
                req = urllib.request.Request(url, headers={
                    "Authorization": "Token " + key,
                    "Accept": "application/json",
                    "User-Agent": "Kenny-KPE/0.1",
                })
                try:
                    with self.opener(req, timeout=TIMEOUT) as response:
                        payload = json.loads(response.read().decode("utf-8"))
                    if not isinstance(payload, dict):
                        raise BzzoiroError("Réponse JSON non-objet.")
                    return payload
                except urllib.error.HTTPError as exc:
                    last = exc
                    if exc.code in (401, 403):
                        break
                    if exc.code == 429 or 500 <= exc.code <= 599:
                        if exc.code == 429 and key != keys[-1]:
                            break
                        if attempt < 4:
                            retry = exc.headers.get("Retry-After") if exc.headers else None
                            try: delay = float(retry) if retry else min(30, 2 ** attempt)
                            except (TypeError, ValueError): delay = min(30, 2 ** attempt)
                            self.sleep(max(0.2, min(60, delay)))
                            continue
                    raise BzzoiroError(f"Bzzoiro HTTP {exc.code} sur {path}") from exc
                except (urllib.error.URLError, TimeoutError, json.JSONDecodeError) as exc:
                    last = exc
                    if attempt < 4:
                        self.sleep(min(30, 2 ** attempt))
                        continue
                    break
        if isinstance(last, urllib.error.HTTPError):
            raise BzzoiroError(f"Bzzoiro HTTP {last.code} après tentatives") from last
        raise BzzoiroError("Communication Bzzoiro impossible après tentatives") from last

    def list_all(self, path, params=None):
        rows, seen = [], set()
        offset, expected = 0, None
        while True:
            query = dict(params or {})
            query.update({"limit": PAGE_SIZE, "offset": offset})
            page = self.get(path, query)
            count = page.get("count")
            results = page.get("results")
            if type(count) is not int or count < 0 or not isinstance(results, list):
                raise BzzoiroError(f"Pagination invalide pour {path} à offset={offset}")
            if expected is None: expected = count
            elif count != expected: raise BzzoiroError(f"Le count a changé pendant la pagination de {path}")
            if not results and offset < expected:
                raise BzzoiroError(f"Page vide avant la fin annoncée pour {path}")
            for row in results:
                if not isinstance(row, dict) or row.get("id") is None:
                    raise BzzoiroError(f"Enregistrement invalide dans {path}")
                identity = str(row["id"])
                if identity in seen: raise BzzoiroError(f"Doublon {identity} dans {path}")
                seen.add(identity); rows.append(row)
            if len(rows) > expected: raise BzzoiroError(f"Sur-collecte dans {path}")
            if len(rows) == expected: return rows
            if not results: return rows
            offset += len(results)
            self.sleep(0.05)

    def find_team_candidates(self, team_name):
        rows = self.list_all("/teams/", {"name": team_name, "gender": "M"})
        exact = [r for r in rows if str(r.get("name","")).casefold() == team_name.casefold()]
        return exact or rows

    def find_team(self, team_name):
        matches = self.find_team_candidates(team_name)
        if len(matches) != 1:
            candidates = [
                {"id": row.get("id"), "name": row.get("name"),
                 "country": row.get("country"), "country_name": row.get("country_name")}
                for row in matches
            ]
            raise BzzoiroError(
                f"Équipe non résolue sans ambiguïté pour '{team_name}' : "
                f"{len(matches)} correspondances; candidats={json.dumps(candidates, ensure_ascii=False)}"
            )
        return matches[0]

    def list_team_matches(self, team_id, league_id, date_from, date_to):
        if date_from > date_to: raise ValueError("Période inversée.")
        rows = self.list_all("/events/", {
            "team_id": team_id, "league_id": league_id,
            "date_from": date_from, "date_to": date_to, "status": "finished",
        })
        clean = []
        for row in rows:
            if row.get("status") not in ("finished", "FT", "full_time", None):
                continue
            if team_id not in (row.get("home_team_id"), row.get("away_team_id")):
                raise BzzoiroError(f"Match {row.get('id')} retourné pour une autre équipe.")
            if row.get("league_id") not in (None, league_id):
                raise BzzoiroError(f"Match {row.get('id')} hors compétition demandée.")
            clean.append(row)
        return clean

    def get_match_lineups(self, event_id):
        payload = self.get(f"/events/{event_id}/lineups/")
        if not isinstance(payload, dict):
            raise BzzoiroError(f"Réponse lineups invalide pour événement {event_id}.")
        return payload

    def get_match_player_stats(self, event_id):
        payload = self.get(f"/events/{event_id}/player-stats/")
        for key in ("results", "players", "player_stats"):
            if isinstance(payload.get(key), list):
                return payload[key]
        if isinstance(payload.get("stats"), list):
            return payload["stats"]
        raise BzzoiroError(f"Réponse player-stats non reconnue pour événement {event_id}.")

    def get_player_detail(self, player_id):
        """Resolve a stable player id to its canonical name and position."""
        cache = getattr(self, "_player_detail_cache", None)
        if cache is None:
            self._player_detail_cache = {}
            cache = self._player_detail_cache
        key = str(player_id)
        if key not in cache:
            payload = self.get(f"/players/{key}/")
            detail = payload.get("player") if isinstance(payload.get("player"), dict) else payload
            if not isinstance(detail, dict):
                raise BzzoiroError(f"Profil joueur invalide pour player_id={key}.")
            returned_id = detail.get("id", detail.get("player_id"))
            if returned_id is not None and str(returned_id) != key:
                raise BzzoiroError(
                    f"Identifiant incohérent pour profil joueur demandé {key}: {returned_id}"
                )
            cache[key] = detail
        return cache[key]

def _player_fields(row, detail=None):
    player = row.get("player") if isinstance(row.get("player"), dict) else {}
    detail = detail if isinstance(detail, dict) else {}
    # row["id"] identifies the statistics record, not necessarily the player.
    player_id = row.get("player_id", player.get("id"))
    name = row.get("player_name") or player.get("name") or row.get("name") or detail.get("name") or ""
    position = (
        row.get("position") or row.get("specific_position")
        or player.get("specific_position") or player.get("position")
        or detail.get("specific_position") or detail.get("position") or ""
    )
    return player_id, name, position

def _confirmed_starter_ids(lineup_payload, side, expected_team_id=None):
    """Return starter IDs only from an explicitly confirmed Bzzoiro teamsheet."""
    if lineup_payload.get("lineup_status") != "confirmed":
        return None
    lineups = lineup_payload.get("lineups")
    if not isinstance(lineups, dict):
        raise BzzoiroError("lineup_status=confirmed sans objet lineups exploitable.")
    side_data = lineups.get(side)
    if not isinstance(side_data, dict):
        raise BzzoiroError(f"Composition confirmée sans côté {side}.")
    side_team_id = side_data.get("team_id")
    if expected_team_id is not None and side_team_id is not None and str(side_team_id) != str(expected_team_id):
        raise BzzoiroError(
            f"Équipe de composition incohérente ({side}): {side_team_id}, attendu {expected_team_id}."
        )
    starters = None
    for key in ("starting", "starting_xi", "starting_players", "starting_eleven", "startXI", "startingXI", "xi", "lineup", "players"):
        if isinstance(side_data.get(key), list):
            starters = side_data[key]
            break
    if starters is None:
        raise BzzoiroError(f"Composition confirmée sans liste de titulaires ({side}); clés={sorted(side_data.keys())}; aperçu={json.dumps(side_data, ensure_ascii=False, default=str)[:1800]}")
    ids = set()
    for item in starters:
        if not isinstance(item, dict):
            raise BzzoiroError(f"Entrée titulaire invalide ({side}).")
        player = item.get("player") if isinstance(item.get("player"), dict) else {}
        pid = item.get("player_id", item.get("id", player.get("id")))
        if pid is None:
            raise BzzoiroError(f"Titulaire sans player_id ({side}).")
        ids.add(str(pid))
    return ids


def collect_genoa_season(client, team_name="Genoa", league_id=4):
    """Collect Serie A match-by-match minutes for the 2023/24 season."""
    candidates = client.find_team_candidates(team_name)
    if not candidates:
        raise BzzoiroError(f"Aucune équipe trouvée pour '{team_name}'.")
    if len(candidates) == 1:
        team = candidates[0]
        matches = None
    else:
        # Resolve duplicate names only through actual participation in the
        # requested competition and season. Never select the first API result.
        eligible = []
        for candidate in candidates:
            candidate_id = candidate.get("id")
            if not isinstance(candidate_id, int):
                continue
            candidate_matches = client.list_team_matches(
                candidate_id, league_id, "2023-08-01", "2024-06-30"
            )
            if candidate_matches:
                eligible.append((candidate, candidate_matches))
        if len(eligible) != 1:
            details = [
                {"id": row.get("id"), "name": row.get("name"),
                 "matches_in_requested_competition": len(rows)}
                for row, rows in eligible
            ]
            raise BzzoiroError(
                f"Impossible de départager '{team_name}' pour league_id={league_id}, "
                f"saison 2023/24 : {len(eligible)} candidat(s) avec matchs. "
                f"Détails={json.dumps(details, ensure_ascii=False)}"
            )
        team, matches = eligible[0]
    team_id = team.get("id")
    if not isinstance(team_id, int):
        raise BzzoiroError("Identifiant équipe invalide.")
    if matches is None:
        matches = client.list_team_matches(team_id, league_id, "2023-08-01", "2024-06-30")
    players, appearances, stats = {}, [], []
    observed_at = datetime.now(timezone.utc).isoformat()
    event_ids = set()
    for event in matches:
        event_id = event["id"]
        if str(event_id) in event_ids:
            raise BzzoiroError(f"Match dupliqué dans la collecte: {event_id}")
        event_ids.add(str(event_id))
        if event.get("league_id") != league_id:
            raise BzzoiroError(f"Match {event_id} sans preuve de league_id={league_id}.")
        event_date_full = str(event.get("event_date", event.get("date", "")))
        event_date = event_date_full[:10]
        if not ("2023-08-01" <= event_date <= "2024-06-30"):
            raise BzzoiroError(f"Match {event_id} hors période 2023/24: {event_date_full}")
        if event.get("status") not in ("finished", "FT", "full_time"):
            raise BzzoiroError(f"Match {event_id} non terminé: {event.get('status')}")
        home_id, away_id = event.get("home_team_id"), event.get("away_team_id")
        if team_id not in (home_id, away_id):
            raise BzzoiroError(f"Match {event_id} ne contient pas le Genoa {team_id}.")
        team_side = "home" if home_id == team_id else "away"
        lineup_payload = client.get_match_lineups(event_id)
        starter_ids = _confirmed_starter_ids(lineup_payload, team_side, team_id)
        rows = client.get_match_player_stats(event_id)
        home = event.get("home_team_name", event.get("home_team", ""))
        away = event.get("away_team_name", event.get("away_team", ""))
        opponent = away if event.get("home_team_id") == team_id else home
        for row in rows:
            if not isinstance(row, dict): raise BzzoiroError(f"Joueur invalide dans événement {event_id}")
            # Bzzoiro returns the whole matchday squad, including unused
            # substitutes (minutes_played == 0). They are not appearances and
            # must be filtered before requiring an evaluable player identity.
            minutes = row.get("minutes_played")
            if minutes is None:
                raise BzzoiroError(
                    f"minutes_played absent dans une ligne player-stats de l'événement {event_id}; "
                    f"clés={sorted(row.keys())}"
                )
            try: minutes = float(minutes)
            except (TypeError, ValueError):
                raise BzzoiroError(f"minutes_played invalide dans événement {event_id}")
            if minutes < 0 or minutes > 140:
                raise BzzoiroError(f"minutes_played hors plage dans événement {event_id}")
            if minutes == 0:
                continue
            row_team_id = row.get("team_id")
            if row_team_id is None:
                raise BzzoiroError(
                    f"team_id absent pour une participation de {minutes} minutes "
                    f"dans événement {event_id}; filtrage d'équipe impossible."
                )
            if str(row_team_id) != str(team_id):
                continue
            pid, name, position = _player_fields(row)
            if pid is not None and not name:
                detail = client.get_player_detail(pid)
                pid, name, position = _player_fields(row, detail)
            if pid is None or not name:
                raise BzzoiroError(
                    f"Identité joueur absente pour une participation de {minutes} minutes "
                    f"dans événement {event_id}; player_id={pid}; "
                    f"clés={sorted(row.keys())}; "
                    f"player={json.dumps(row.get('player'), ensure_ascii=False, default=str)[:500]}"
                )
            pid = str(pid)
            players.setdefault(pid, {"player_id": pid, "name": name, "position": position or ""})
            if not players[pid]["position"] and position: players[pid]["position"] = position
            appearances.append({
                "player_id": pid, "match_id": str(event_id), "date": event_date,
                "competition": "Serie A", "team_id": team_id, "opponent": opponent, "minutes": minutes,
                "started": (pid in starter_ids) if starter_ids is not None else None,
                "started_source": "bzzoiro_confirmed_lineup" if starter_ids is not None else "",
                "source_url": f"{BASE_URL}/events/{event_id}/player-stats/",
                "observed_at": observed_at,
            })
            stat = {"player_id": pid, "match_id": str(event_id), "team_id": team_id}
            aliases = {
                "goals":("goals",), "assists":("assists",), "shots":("shots", "total_shots"),
                "interceptions":("interceptions",), "successful_dribbles":("successful_dribbles","dribbles_successful"),
                "progressive_carries":("progressive_carries","ball_carries_progressive"),
                "progressive_passes":("progressive_passes",), "line_breaking_passes":("line_breaking_passes",),
                "shot_assists":("shot_assists","key_passes"), "crosses":("crosses",),
                "aerial_duels_won":("aerial_duels_won",), "aerial_duels_total":("aerial_duels_total",),
                "ground_duels_won":("ground_duels_won",), "ground_duels_total":("ground_duels_total",),
                "passes_completed":("passes_completed",), "passes_attempted":("passes_attempted",),
                "xg":("xg",), "xg_assisted":("xg_assisted","xa"),
            }
            for target, keys in aliases.items():
                for key in keys:
                    if key in row and row[key] is not None:
                        stat[target] = row[key]; break
            stats.append(stat)
    if not matches: raise BzzoiroError("Aucun match Serie A trouvé pour Genoa entre les dates demandées.")
    if not appearances: raise BzzoiroError("Aucune participation avec minutes positives trouvée; collecte refusée.")
    return team, matches, list(players.values()), appearances, stats
