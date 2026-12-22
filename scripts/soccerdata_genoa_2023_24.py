#!/usr/bin/env python3
"""Exploratory SoccerData/ESPN collection for Genoa, Serie A 2023/24.

Read-only: writes local CSV/JSON outputs for a GitHub Actions artifact only.
Never writes to Neon, never trains a model, and never merges with Bzzoiro.
"""
from __future__ import annotations

import json
import logging
import re
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd
import soccerdata as sd

OUT = Path("artifacts/soccerdata_genoa_2023_24")
OUT.mkdir(parents=True, exist_ok=True)
logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
errors: list[dict[str, str]] = []

def save_frame(frame: pd.DataFrame, path: Path) -> int:
    safe = frame.reset_index() if any(n is not None for n in frame.index.names) else frame.copy()
    safe.to_csv(path, index=False)
    return len(safe)

def is_genoa(value: object) -> bool:
    return bool(re.search(r"\bgenoa\b", str(value), flags=re.IGNORECASE))

summary = {
    "source": "SoccerData ESPN",
    "league": "ITA-Serie A",
    "season_parameter": "2023",
    "target_team": "Genoa",
    "collected_at_utc": datetime.now(timezone.utc).isoformat(),
    "mode": "exploratory_read_only",
    "neon_write": False,
    "training_started": False,
    "merged_with_bzzoiro": False,
    "status": "FAILED",
}

try:
    espn = sd.ESPN(
        leagues=["ITA-Serie A"],
        seasons=["2023"],
        no_cache=True,
        no_store=True,
    )
    schedule = espn.read_schedule()
    schedule_flat = schedule.reset_index()
    team_columns = [c for c in ("home_team", "away_team") if c in schedule_flat.columns]
    if not team_columns:
        raise RuntimeError(f"Schedule has no home_team/away_team columns: {list(schedule_flat.columns)}")

    mask = pd.Series(False, index=schedule_flat.index)
    for col in team_columns:
        mask |= schedule_flat[col].map(is_genoa)
    genoa_schedule = schedule_flat.loc[mask].copy()
    summary["schedule_total_league_rows"] = int(len(schedule_flat))
    summary["genoa_matches_found"] = int(len(genoa_schedule))
    summary["schedule_columns"] = [str(c) for c in schedule_flat.columns]
    summary["schedule_rows_saved"] = save_frame(genoa_schedule, OUT / "genoa_schedule.csv")

    ids = []
    if "game_id" in genoa_schedule.columns:
        ids = [int(v) for v in genoa_schedule["game_id"].dropna().unique().tolist()]
    summary["match_ids_found"] = len(ids)

    # Compatibility shim: recent ESPN summary payloads can omit boxscore.form,
    # which SoccerData currently indexes in both read_lineup and read_matchsheet.
    # Rebuild only that team-name mapping from the independently collected
    # schedule; never synthesize player or performance data.
    if ids:
        import io
        from urllib.parse import parse_qs, urlparse

        schedule_by_id = {
            int(row["game_id"]): row
            for _, row in genoa_schedule.iterrows()
            if pd.notna(row.get("game_id"))
        }
        original_get = espn.get

        def get_with_form_fallback(url, *args, **kwargs):
            reader = original_get(url, *args, **kwargs)
            if "/summary?event=" not in str(url):
                return reader
            event_values = parse_qs(urlparse(str(url)).query).get("event", [])
            if not event_values:
                return reader
            # Read the response exactly once, then always return a fresh stream.
            # SoccerData consumes file-like responses; returning a stream already
            # consumed by json.load caused the downstream JSONDecodeError.
            try:
                raw_payload = reader.read()
                if isinstance(raw_payload, bytes):
                    raw_payload = raw_payload.decode("utf-8")
                payload = json.loads(raw_payload)
                event_id = int(event_values[0])
                schedule_row = schedule_by_id.get(event_id)
                if schedule_row is not None and isinstance(payload.get("boxscore"), dict):
                    boxscore = payload["boxscore"]
                    form = boxscore.get("form")
                    if not isinstance(form, list) or len(form) == 0:
                        boxscore["form"] = [
                            {"team": {"displayName": str(schedule_row["home_team"])}},
                            {"team": {"displayName": str(schedule_row["away_team"])}},
                        ]
                return io.StringIO(json.dumps(payload))
            except Exception as exc:
                errors.append({
                    "dataset": "espn_payload_compatibility",
                    "match_id": event_values[0],
                    "error": repr(exc),
                })
                # Preserve the original response for SoccerData's own parser.
                return io.StringIO(raw_payload if "raw_payload" in locals() else "")

        espn.get = get_with_form_fallback

    if ids:
        try:
            lineups = espn.read_lineup(match_id=ids)
            summary["lineup_rows_saved"] = save_frame(lineups, OUT / "genoa_lineups.csv")
            summary["lineup_columns"] = [str(c) for c in lineups.columns]
        except Exception as exc:
            errors.append({"dataset": "lineups", "error": repr(exc)})
            summary["lineup_rows_saved"] = 0

        try:
            match_sheets = espn.read_matchsheet(match_id=ids)
            summary["matchsheet_rows_saved"] = save_frame(match_sheets, OUT / "genoa_matchsheets.csv")
            summary["matchsheet_columns"] = [str(c) for c in match_sheets.columns]
        except Exception as exc:
            errors.append({"dataset": "matchsheets", "error": repr(exc)})
            summary["matchsheet_rows_saved"] = 0
    else:
        errors.append({"dataset": "match_details", "error": "No Genoa match IDs found; detail requests skipped."})
        summary["lineup_rows_saved"] = 0
        summary["matchsheet_rows_saved"] = 0

    details_ok = summary.get("lineup_rows_saved", 0) > 0 and summary.get("matchsheet_rows_saved", 0) > 0
    summary["status"] = "EXPLORATORY_COMPLETE" if len(genoa_schedule) == 38 and details_ok and not errors else "EXPLORATORY_PARTIAL"
except Exception as exc:
    errors.append({"dataset": "collection", "error": repr(exc)})

(OUT / "errors.json").write_text(json.dumps(errors, indent=2, ensure_ascii=False), encoding="utf-8")
(OUT / "run_summary.json").write_text(json.dumps(summary, indent=2, ensure_ascii=False), encoding="utf-8")
print(json.dumps(summary, indent=2, ensure_ascii=False))
if summary["status"] == "FAILED":
    raise SystemExit(1)
