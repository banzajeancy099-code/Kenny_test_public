#!/usr/bin/env python3
"""Read-only Bzzoiro audit for the 859 undated Serie A 2023/24 Transfermarkt rows.

Uses BZZOIRO_API_KEY_5 only. Never writes to Neon, never trains, never calls odds.
The input must be the complete pass-7 CSV. Existing dates are preserved; only NULL
transfer_date_source rows are audited. No date is inferred or written into the CSV.
"""
from __future__ import annotations
import argparse, csv, json, os, re, sys, time, unicodedata
from collections import Counter, defaultdict
from datetime import date
from urllib.parse import urlencode, urlparse, urljoin
from urllib.request import Request, urlopen
from urllib.error import HTTPError, URLError

BASE = "https://sports.bzzoiro.com/api/v2/"
HOST = urlparse(BASE).netloc
DATE_FROM, DATE_TO = "2023-07-01", "2024-06-30"
PAUSE = float(os.getenv("BZZOIRO_PAUSE_SECONDS", "0.35"))
TIMEOUT = 30
MAX_PAGES = 100

# Known common display-name variants. This is a conservative allow-list, not fuzzy matching.
ALIASES = {
    "ac milan": {"ac milan", "milan"},
    "inter milan": {"inter milan", "internazionale", "fc internazionale milano", "inter"},
    "ssc napoli": {"ssc napoli", "napoli"},
    "as roma": {"as roma", "roma"},
    "juventus fc": {"juventus fc", "juventus"},
    "atalanta bc": {"atalanta bc", "atalanta"},
    "acf fiorentina": {"acf fiorentina", "fiorentina"},
    "ss lazio": {"ss lazio", "lazio"},
    "bologna fc 1909": {"bologna fc 1909", "bologna"},
    "torino fc": {"torino fc", "torino"},
    "genoa cfc": {"genoa cfc", "genoa"},
    "hellas verona": {"hellas verona", "verona"},
    "udinese calcio": {"udinese calcio", "udinese"},
    "us sassuolo": {"us sassuolo", "sassuolo"},
    "us lecce": {"us lecce", "lecce"},
    "cagliari calcio": {"cagliari calcio", "cagliari"},
    "fc empoli": {"fc empoli", "empoli"},
    "ac monza": {"ac monza", "monza"},
    "frosinone calcio": {"frosinone calcio", "frosinone"},
    "us salernitana 1919": {"us salernitana 1919", "salernitana"},
    "without club": {"without club", "no team", "free agent", "without a club"},
    "ac milan primavera": {"ac milan primavera", "milan primavera"},
}


def norm(v):
    s = unicodedata.normalize("NFKD", str(v or ""))
    s = "".join(c for c in s if not unicodedata.combining(c)).lower()
    return re.sub(r"[^a-z0-9]+", " ", s).strip()


def normalize_identifier(value):
    """Normalize integer-like CSV IDs (for example 850.0 -> 850) without
    altering non-numeric identifiers or genuinely fractional values.
    """
    raw = str(value or "").strip()
    if re.fullmatch(r"[0-9]+\.0+", raw):
        return raw.split(".", 1)[0]
    return raw


def aliases(v):
    n = norm(v)
    return {norm(x) for x in ALIASES.get(n, {str(v or "")})}


def same_club(a, b):
    na, nb = norm(a), norm(b)
    if not na or not nb:
        return False
    return bool(aliases(a) & aliases(b))


def unwrap(payload):
    if isinstance(payload, dict) and isinstance(payload.get("data"), dict):
        return payload["data"]
    return payload


def rows_from(payload, keys):
    p = unwrap(payload)
    if isinstance(p, list):
        return [x for x in p if isinstance(x, dict)]
    if not isinstance(p, dict):
        return []
    for k in keys:
        if isinstance(p.get(k), list):
            return [x for x in p[k] if isinstance(x, dict)]
    d = p.get("data")
    if isinstance(d, list):
        return [x for x in d if isinstance(x, dict)]
    if isinstance(d, dict):
        for k in keys:
            if isinstance(d.get(k), list):
                return [x for x in d[k] if isinstance(x, dict)]
    return []


def get_field(row, *keys):
    for k in keys:
        v = row.get(k)
        if isinstance(v, dict):
            v = v.get("name") or v.get("team_name") or v.get("id")
        if v not in (None, ""):
            return v
    return None


class Client:
    def __init__(self, key):
        self.key = key
        self.calls = 0
        self.statuses = Counter()

    def get(self, path_or_url, params=None):
        if str(path_or_url).startswith("https://"):
            u = urlparse(path_or_url)
            if u.netloc != HOST or not u.path.startswith("/api/v2/"):
                raise RuntimeError("unsafe_pagination_url")
            url = path_or_url
        else:
            url = urljoin(BASE, str(path_or_url).lstrip("/"))
            if params:
                url += "?" + urlencode(params)
        last = None
        for attempt in range(5):
            self.calls += 1
            req = Request(url, headers={
                "Authorization": "Token " + self.key,
                "Accept": "application/json",
                "User-Agent": "Kenny-KTE-Transfer-Audit/1.0",
            })
            try:
                with urlopen(req, timeout=TIMEOUT) as resp:
                    self.statuses[str(resp.status)] += 1
                    data = json.loads(resp.read().decode("utf-8"))
                if not isinstance(data, (dict, list)):
                    raise RuntimeError("unexpected_response_type")
                time.sleep(PAUSE)
                return data
            except HTTPError as e:
                self.statuses[str(e.code)] += 1
                # Preserve API diagnostic detail without exposing headers or credentials.
                try:
                    body = e.read().decode("utf-8", errors="replace")
                    payload = json.loads(body) if body else {}
                    detail = (payload.get("detail") or payload.get("message")) if isinstance(payload, dict) else None
                except Exception:
                    detail = None
                last = f"http_{e.code}" + (f": {str(detail)[:500]}" if detail else "")
                if e.code == 429:
                    retry = e.headers.get("Retry-After")
                    try: wait = min(180, max(2, int(retry))) if retry else min(90, 10 * (attempt + 1))
                    except ValueError: wait = 15
                    time.sleep(wait)
                elif e.code in (500, 502, 503, 504):
                    time.sleep(3 * (attempt + 1))
                else:
                    raise RuntimeError(last) from None
            except (URLError, TimeoutError, json.JSONDecodeError) as e:
                last = "request_failed_" + type(e).__name__
                time.sleep(2 * (attempt + 1))
        raise RuntimeError(last or "request_failed")

    def collect(self, first, keys, max_pages=MAX_PAGES):
        all_rows = rows_from(first, keys)
        p = unwrap(first)
        nxt = p.get("next") if isinstance(p, dict) else None
        seen = set(); pages = 1
        while nxt and pages < max_pages:
            if nxt in seen:
                raise RuntimeError("pagination_loop")
            seen.add(nxt)
            page = self.get(nxt)
            all_rows.extend(rows_from(page, keys))
            p = unwrap(page)
            nxt = p.get("next") if isinstance(p, dict) else None
            pages += 1
        return all_rows, {"pages": pages, "complete": not bool(nxt), "next_remaining": bool(nxt)}


def position_family(v):
    n = norm(v)
    if n in {"g", "goalkeeper", "keeper"} or "goalkeeper" in n: return "GK"
    if n in {"d"} or any(x in n for x in ("defender", "back", "defence", "defense")): return "DEF"
    if n in {"m"} or "midfield" in n: return "MID"
    if n in {"f"} or any(x in n for x in ("forward", "striker", "winger", "attacker")): return "FWD"
    return "UNKNOWN"


def nationality_set(v):
    if not v: return set()
    vals = v if isinstance(v, list) else re.split(r"[,;/|]", str(v))
    return {norm(x) for x in vals if norm(x)}


def transfer_parts(t):
    return {
        "date": str(get_field(t, "transfer_date", "date", "date_of_transfer") or "")[:10],
        "from_id": str(get_field(t, "from_team_id", "from_id") or ""),
        "from_name": str(get_field(t, "from_team_name", "from_team", "from") or ""),
        "to_id": str(get_field(t, "to_team_id", "to_id") or ""),
        "to_name": str(get_field(t, "to_team_name", "to_team", "to") or ""),
        "player_id": str(get_field(t, "player_id", "id_player") or ""),
        "player_name": str(get_field(t, "player_name", "name") or ""),
        "type": get_field(t, "transfer_type", "type", "move_type"),
    }


def row_matches_move(row, t):
    p = transfer_parts(t)
    target, counterparty = row.get("transfermarkt_club", ""), row.get("other_club", "")
    if row.get("movement_direction") == "arrival":
        club_ok = same_club(p["to_name"], target)
        other_ok = same_club(p["from_name"], counterparty)
    else:
        club_ok = same_club(p["from_name"], target)
        other_ok = same_club(p["to_name"], counterparty)
    return p, club_ok, other_ok


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--input", required=True)
    ap.add_argument("--out", default="bzzoiro_serie_a_2023_24_859_audit.json")
    ap.add_argument("--rows-out", default="bzzoiro_serie_a_2023_24_859_rows.csv")
    ap.add_argument("--preflight-only", action="store_true",
                    help="Validate input and print counts without making any API request.")
    args = ap.parse_args()
    with open(args.input, newline="", encoding="utf-8-sig") as f:
        all_rows = list(csv.DictReader(f))
    if not all_rows or "transfer_date_source" not in all_rows[0]:
        print(json.dumps({"fatal": "invalid_input_csv_schema"})); return 2
    pending = [r for r in all_rows if not (r.get("transfer_date_source") or "").strip()]
    known = defaultdict(list)
    unknown = {}
    for r in pending:
        bid = normalize_identifier(r.get("bzzoiro_player_id"))
        if bid:
            known[bid].append(r)
        else:
            unknown[(r.get("transfermarkt_player_id") or "", norm(r.get("transfermarkt_player_name"))) ] = r

    if args.preflight_only:
        print(json.dumps({
            "status": "PRE_API_PREFLIGHT_OK",
            "api_requests": 0,
            "input_rows": len(all_rows),
            "undated_rows": len(pending),
            "undated_rows_with_bzzoiro_id": sum(len(v) for v in known.values()),
            "unique_normalized_bzzoiro_ids": len(known),
            "undated_rows_without_bzzoiro_id": sum(
                1 for r in pending if not normalize_identifier(r.get("bzzoiro_player_id"))
            ),
            "sample_normalized_ids": sorted(known)[:10],
        }, ensure_ascii=False, indent=2))
        return 0

    key = os.getenv("BZZOIRO_API_KEY_5", "").strip()
    if not key:
        print(json.dumps({"fatal": "missing_BZZOIRO_API_KEY_5"})); return 2

    report = {
        "scope": {"league": "Italy Serie A", "date_from": DATE_FROM, "date_to": DATE_TO,
                  "input_rows": len(all_rows), "undated_rows": len(pending),
                  "undated_rows_with_bzzoiro_id": sum(len(v) for v in known.values()),
                  "unique_known_bzzoiro_players": len(known),
                  "undated_rows_without_bzzoiro_id": sum(1 for r in pending if not (r.get("bzzoiro_player_id") or "").strip()),
                  "unique_unmatched_transfermarkt_players": len(unknown)},
        "credential_used": "BZZOIRO_API_KEY_5 only", "read_only": True,
        "database_writes": False, "training": False, "odds": False,
        "status": "RUNNING", "results": [], "limitations": [
            "No transfer date is inferred, estimated, or written back to the source CSV.",
            "A Transfermarkt ID is not treated as a Bzzoiro ID; direct ID equivalence must be evidenced.",
            "Name-only matches cannot receive CONFIRMED status.",
            "Bzzoiro transfer_type values are retained raw; semantics are not guessed."
        ]
    }
    client = Client(key)

    # BSD v2 documents country-name filtering on /leagues/; country_code is rejected.
    league_rows, league_page = client.collect(client.get("leagues/", {"country": "Italy", "limit": 200}), ("results", "leagues"))
    league_hits = [x for x in league_rows if norm(x.get("name")) in {"serie a", "italy serie a", "serie a italy"}]
    if len(league_hits) != 1:
        report["status"] = "BLOCKED_LEAGUE_ID_UNRESOLVED"
        report["league_resolution"] = {"candidate_count": len(league_hits), "candidate_names": [x.get("name") for x in league_hits], "pagination": league_page}
        write_outputs(report, pending, args)
        return 1
    league = league_hits[0]
    league_id = league.get("id")
    report["league_resolution"] = {"id": league_id, "name": league.get("name"), "pagination": league_page}
    feed_first = client.get("transfers/", {"league_id": league_id, "date_from": DATE_FROM, "date_to": DATE_TO, "limit": 200})
    feed, feed_page = client.collect(feed_first, ("transfers", "results", "data"))
    feed = [t for t in feed if DATE_FROM <= transfer_parts(t)["date"] <= DATE_TO]
    report["global_transfer_feed"] = {"rows_in_window": len(feed), "pagination": feed_page,
        "raw_type_counts": dict(Counter(str(transfer_parts(t)["type"]) for t in feed))}

    # Histories for every already-linked Bzzoiro player, once per unique Bzzoiro ID.
    histories = {}
    for i, bid in enumerate(sorted(known), 1):
        try:
            profile_payload = client.get(f"players/{bid}/")
            profile = unwrap(profile_payload)
            if not isinstance(profile, dict): profile = {}
            first = client.get(f"players/{bid}/transfers/")
            hist, pg = client.collect(first, ("transfers", "results", "data"))
            # Only accept an explicit external Transfermarkt identifier. A name match
            # or an internal Bzzoiro ID is not an ID-to-ID crosswalk.
            tm_ids = set()
            def scan_ids(obj):
                if isinstance(obj, dict):
                    for k, v in obj.items():
                        if "transfermarkt" in str(k).lower() and isinstance(v, (str, int, float)):
                            tm_ids.add(normalize_identifier(v))
                        elif isinstance(v, (dict, list)):
                            scan_ids(v)
                elif isinstance(obj, list):
                    for v in obj: scan_ids(v)
            scan_ids(profile)
            histories[bid] = {"rows": hist, "pagination": pg, "error": None,
                "profile": {"name": get_field(profile, "name", "full_name"),
                    "nationality": profile.get("nationality"),
                    "position": get_field(profile, "position", "specific_position"),
                    "date_of_birth": profile.get("date_of_birth"),
                    "transfermarkt_ids": sorted(tm_ids)},
                "transfermarkt_id_match": None}
        except RuntimeError as e:
            histories[bid] = {"rows": [], "pagination": {"complete": False}, "error": str(e),
                              "profile": {}, "transfermarkt_id_match": None}

    # Reconcile all undated rows. Global feed is a discovery source; player histories are primary.
    for ix, row in enumerate(pending, 1):
        tm_id = str(row.get("transfermarkt_player_id") or "")
        bid = normalize_identifier(row.get("bzzoiro_player_id"))
        candidates = []
        source = "global_feed"
        history_error = None
        history_complete = None
        identity_ok = False
        explicit_tm_id_match = False
        if bid:
            h = histories.get(bid, {"rows": [], "pagination": {"complete": False}, "error": "history_not_loaded", "profile": {}})
            candidates = h["rows"]
            history_complete = h["pagination"].get("complete")
            history_error = h["error"]
            profile = h.get("profile") or {}
            profile_name_ok = norm(profile.get("name")) == norm(row.get("transfermarkt_player_name"))
            tm_nats = nationality_set(row.get("transfermarkt_nationalities"))
            bz_nats = nationality_set(profile.get("nationality"))
            nat_ok = bool(tm_nats and bz_nats and tm_nats & bz_nats)
            tm_pos = position_family(row.get("transfermarkt_position"))
            bz_pos = position_family(profile.get("position"))
            pos_ok = tm_pos != "UNKNOWN" and bz_pos != "UNKNOWN" and tm_pos == bz_pos
            identity_ok = profile_name_ok and nat_ok and pos_ok
            explicit_tm_id_match = tm_id in set(profile.get("transfermarkt_ids") or [])
            source = "player_history"
        else:
            # Exact-name global feed discovery only; this is never identity proof.
            candidates = [t for t in feed if norm(transfer_parts(t)["player_name"]) == norm(row.get("transfermarkt_player_name"))]

        exact = []
        partial = []
        conflicts = []
        for t in candidates:
            p, club_ok, other_ok = row_matches_move(row, t)
            if not club_ok:
                continue
            if not (DATE_FROM <= p["date"] <= DATE_TO):
                continue
            if other_ok:
                exact.append((p, t))
            else:
                partial.append((p, t))
        # Compare against existing transfer-date source only if present (not expected for pending rows).
        if exact:
            dates = sorted({p["date"] for p, _ in exact if re.fullmatch(r"\d{4}-\d{2}-\d{2}", p["date"])})
            api_player_ids = {normalize_identifier(p["player_id"]) for p, _ in exact if p["player_id"]}
            id_match = bool(bid and api_player_ids and api_player_ids == {bid})
            type_complete = all(p["type"] not in (None, "") for p, _ in exact)
            if len(dates) > 1:
                status = "CONFLICT"
                reason = "multiple_distinct_api_dates_for_same_player_club_counterparty"
            elif not dates:
                status = "PARTIAL"
                reason = "matching_clubs_but_api_date_missing_or_invalid"
            elif bid and id_match and explicit_tm_id_match and identity_ok and type_complete and history_complete:
                status = "CONFIRMED"
                reason = "bzzoiro_player_id_plus_explicit_transfermarkt_id_crosswalk_identity_clubs_date_and_type_match"
            else:
                status = "PARTIAL"
                reason = "move_match_found_but_explicit_transfermarkt_id_crosswalk_or_identity_or_type_not_fully_proven"
        elif partial:
            status = "PARTIAL"
            dates = sorted({p["date"] for p, _ in partial if re.fullmatch(r"\d{4}-\d{2}-\d{2}", p["date"])})
            reason = "target_club_matches_but_counterparty_does_not"
        elif history_error:
            status = "PARTIAL"
            dates = []
            reason = "player_history_request_failed:" + history_error
        else:
            status = "NOT_FOUND"
            dates = []
            reason = "no_matching_player_transfer_in_available_bzzoiro_records"

        chosen = None
        if status == "CONFIRMED" and len(dates) == 1:
            chosen = dates[0]
        out = dict(row)
        out.update({
            "bzzoiro_audit_status": status,
            "bzzoiro_audit_reason": reason,
            "bzzoiro_audit_date_candidate": dates[0] if len(dates) == 1 else None,
            "bzzoiro_audit_confirmed_date": chosen,
            "bzzoiro_audit_bzzoiro_player_id": bid or None,
            "bzzoiro_audit_source": source,
            "bzzoiro_audit_history_complete": history_complete,
            "bzzoiro_audit_transfer_type_codes": sorted({str(p["type"]) for p, _ in exact + partial if p["type"] is not None}),
            "bzzoiro_audit_api_evidence_count": len(exact) + len(partial),
            "bzzoiro_audit_transfermarkt_id_equivalence": ("EXPLICIT_PROFILE_ID_MATCH" if explicit_tm_id_match else "NOT_PROVEN"),
            "bzzoiro_audit_identity_checks": ("PASS" if identity_ok else "NOT_FULLY_VERIFIED") if bid else "NOT_CHECKED_NAME_ONLY_FEED_MATCH",
        })
        report["results"].append(out)
        if ix % 100 == 0:
            print(json.dumps({"progress_rows": ix, "total": len(pending), "api_calls": client.calls}), flush=True)

    counts = Counter(x["bzzoiro_audit_status"] for x in report["results"])
    report["summary"] = {"rows_audited": len(report["results"]), "status_counts": dict(counts),
                         "confirmed_dates": sum(bool(x.get("bzzoiro_audit_confirmed_date")) for x in report["results"]),
                         "partial_date_candidates": sum(bool(x.get("bzzoiro_audit_date_candidate")) and x["bzzoiro_audit_status"] == "PARTIAL" for x in report["results"]),
                         "not_found": counts.get("NOT_FOUND", 0), "conflicts": counts.get("CONFLICT", 0),
                         "api_calls": client.calls, "http_status_counts": dict(client.statuses)}
    report["status"] = "COMPLETED_READ_ONLY_AUDIT"
    write_outputs(report, pending, args)
    return 0


def write_outputs(report, pending, args):
    with open(args.out, "w", encoding="utf-8") as f:
        json.dump(report, f, ensure_ascii=False, indent=2)
    results = report.get("results", [])
    fields = list(pending[0].keys()) if pending else []
    extra = ["bzzoiro_audit_status", "bzzoiro_audit_reason", "bzzoiro_audit_date_candidate",
             "bzzoiro_audit_confirmed_date", "bzzoiro_audit_bzzoiro_player_id", "bzzoiro_audit_source",
             "bzzoiro_audit_history_complete", "bzzoiro_audit_transfer_type_codes", "bzzoiro_audit_api_evidence_count",
             "bzzoiro_audit_transfermarkt_id_equivalence", "bzzoiro_audit_identity_checks"]
    with open(args.rows_out, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fields + extra, extrasaction="ignore")
        w.writeheader()
        for row in results:
            row = dict(row)
            if isinstance(row.get("bzzoiro_audit_transfer_type_codes"), list):
                row["bzzoiro_audit_transfer_type_codes"] = ";".join(row["bzzoiro_audit_transfer_type_codes"])
            w.writerow(row)

if __name__ == "__main__":
    raise SystemExit(main())
