from __future__ import annotations

import csv
from pathlib import Path

from kenny.kte.player_evaluation import build_report, ratio
from kenny.kte.player_role_taxonomy import classify_position, normalize_role, normalize_tactical_role, resolve_dominant_role


def _write(path: Path, rows: list[dict[str, str]]) -> None:
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def test_kte_player_engine_preserves_nulls_and_calculates_per90(tmp_path):
    _write(tmp_path / "players.csv", [{"player_id":"p1","name":"Player","position":"centre-back"}])
    _write(tmp_path / "appearances.csv", [
        {"player_id":"p1","match_id":f"m{i}","date":f"2023-08-{i+1:02d}","competition":"Serie A","opponent":"A","minutes":"90","started":"true"}
        for i in range(5)
    ])
    _write(tmp_path / "player_match_stats.csv", [
        {"player_id":"p1","match_id":f"m{i}","interceptions":str(i+1),"passes_completed":"20","passes_attempted":"25"}
        for i in range(4)
    ])
    player = build_report("Genoa", "2023/24", tmp_path)["players"][0]
    assert player["per90"]["interceptions"] == 2.0
    assert player["efficiency_rates"]["passes_completed_pct"] == 80.0
    assert player["data_coverage"]["xg"]["observed_matches"] == 0
    assert "xg" not in player["season_observed_totals"]


def test_kte_player_engine_quality_blocks_duplicate_appearances(tmp_path):
    _write(tmp_path / "players.csv", [{"player_id":"p1","name":"Player","position":"ST"}])
    app = {"player_id":"p1","match_id":"m1","minutes":"90"}
    _write(tmp_path / "appearances.csv", [app, app])
    _write(tmp_path / "player_match_stats.csv", [{"player_id":"p1","match_id":"m1","goals":"1"}])
    report = build_report("Genoa", "2023/24", tmp_path)
    assert report["status"] == "DATA_QUALITY_REVIEW_REQUIRED"
    assert len(report["quality"]["duplicate_player_match_pairs"]) == 1


def test_kte_role_taxonomy_separates_family_specialised_and_tactical():
    assert classify_position("M")["position_family"] == "midfielder"
    assert normalize_role("milieu défensif") == "defensive_midfielder"
    assert normalize_role("regista") == "unclassified"
    assert normalize_tactical_role("regista") == "deep_lying_playmaker"
    resolved = resolve_dominant_role([
        {"role":"central_midfielder","tactical_role":"deep_lying_playmaker","minutes":900}
    ])
    assert resolved["dominant_role"] == "central_midfielder"
    assert resolved["dominant_tactical_role"] == "deep_lying_playmaker"


def test_kte_ratio_requires_valid_denominator():
    assert ratio(2, None) is None
    assert ratio(2, 0) is None
    assert ratio(2, 4) == 50.0

def test_generic_cohort_calibration_uses_leave_one_player_out_peers():
    from kenny.kte.player_cohort_calibration import build_cohort_calibration
    players = []
    for i in range(5):
        players.append({
            "player_id": f"d{i}", "name": f"Defender {i}", "position_family": "defender",
            "matches_played_in_input": 20, "total_minutes_observed": 1800,
            "per90": {"tackles": float(i+1), "interceptions": float(i+2),
                      "tackles_won": float(i+1), "clearances": float(i+3),
                      "blocked_scoring_attempt": float(i), "outfielder_blocks": float(i)},
            "efficiency_rates": {"ground_duels_won_pct": 50.0+i,
                                 "aerial_duels_won_pct": 45.0+i,
                                 "passes_completed_pct": 80.0+i},
            "season_observed_totals": {"xg": 1.0, "xa": 1.0},
            "metric_quality": {m: {"status":"USABLE"} for m in
                ["tackles","interceptions","tackles_won","clearances","blocked_scoring_attempt",
                 "outfielder_blocks","ground_duels_won_pct","aerial_duels_won_pct","passes_completed_pct"]},
        })
    report = build_cohort_calibration({"team":"Genoa","season":"2023/24","players":players})
    assert report["status"] == "EXPERIMENTAL_QUARANTINED_NOT_CERTIFIED"
    assert report["cohorts"]["D"]["players"] == 5
    first = next(p for p in report["players"] if p["player_id"] == "d0")
    assert first["dimension_scores"]["defense"]["score"] is not None
    assert first["dimension_scores"]["defense"]["metrics"]["tackles"]["peer_count"] == 4

def test_kte_player_engine_can_build_and_attach_cohort_scores(tmp_path):
    from kenny.kte.player_engine import build_player_report
    players = [{"player_id":f"p{i}","name":f"Player {i}","position":"centre-back"} for i in range(5)]
    appearances = [{"player_id":f"p{i}","match_id":f"m{i}_{j}","date":f"2023-08-{j+1:02d}",
                    "competition":"Serie A","opponent":"A","minutes":"90","started":"true"}
                    for i in range(5) for j in range(3)]
    stats = [{"player_id":f"p{i}","match_id":f"m{i}_{j}","tackles":str(i+j+1),
              "tackles_won":str(i+j),"interceptions":str(i+j+2),"clearances":str(i+j+3),
              "blocked_scoring_attempt":str(i+j),"outfielder_blocks":str(i+j)} for i in range(5) for j in range(3)]
    _write(tmp_path / "players.csv", players)
    _write(tmp_path / "appearances.csv", appearances)
    _write(tmp_path / "player_match_stats.csv", stats)
    wrapped = build_player_report("Genoa","2023/24",tmp_path,build_cohort_scores=True)
    assert wrapped["engine_id"] == "KTE_PLAYER_EVALUATION"
    assert wrapped["result"]["collective_calibration"]["status"] == "EXPERIMENTAL_COHORT_CALIBRATION_ATTACHED"
    assert wrapped["result"]["players"][0]["performance_scoring_status"] == "EXPERIMENTAL_COHORT_PERCENTILES_ATTACHED"


def test_per90_and_efficiency_require_minimum_coverage(tmp_path):
    _write(tmp_path / "players.csv", [{"player_id":"p1","name":"Player","position":"ST"}])
    appearances = [
        {"player_id":"p1","match_id":f"m{i}","date":f"2023-08-{i+1:02d}","minutes":"90"}
        for i in range(5)
    ]
    _write(tmp_path / "appearances.csv", appearances)
    stats = [
        {"player_id":"p1","match_id":"m0","goals":"1","passes_completed":"40","passes_attempted":"50"},
        {"player_id":"p1","match_id":"m1","goals":"0","passes_completed":"30","passes_attempted":"40"},
        {"player_id":"p1","match_id":"m2","passes_completed":"20","passes_attempted":"25"},
        {"player_id":"p1","match_id":"m3","passes_completed":"10","passes_attempted":"15"},
        {"player_id":"p1","match_id":"m4"},
    ]
    _write(tmp_path / "player_match_stats.csv", stats)
    player = build_report("Genoa","2023/24",tmp_path)["players"][0]
    assert player["season_observed_totals"]["goals"] == 1.0
    assert "goals" not in player["per90"]
    assert player["metric_quality"]["goals"]["status"] == "INSUFFICIENT_COVERAGE"
    assert player["per90"]["passes_completed"] == 20.0
    assert player["efficiency_rates"]["passes_completed_pct"] == 76.92


def test_cohort_calibration_rejects_legacy_sparse_metrics():
    from kenny.kte.player_cohort_calibration import _feature
    player = {
        "per90":{"tackles":3.0},
        "data_coverage":{"tackles":{"coverage_pct":40.0,"observed_matches":2}},
    }
    assert _feature(player,"tackles") is None


def test_hierarchical_calibration_prefers_tactical_cohort():
    from kenny.kte.player_cohort_calibration import build_cohort_calibration
    players = []
    for i in range(6):
        players.append({
            "player_id":f"cb{i}", "position_family":"defender",
            "dominant_specialised_position":"centre_back", "dominant_tactical_role":"ball_playing_centre_back",
            "matches_played_in_input":10, "total_minutes_observed":900,
            "per90":{"tackles":float(i+1),"interceptions":float(i+2),"tackles_won":float(i+1),
                     "clearances":float(i+3),"blocked_scoring_attempt":float(i),"outfielder_blocks":float(i)},
            "metric_quality":{m:{"status":"USABLE"} for m in
                ["tackles","interceptions","tackles_won","clearances","blocked_scoring_attempt","outfielder_blocks"]},
        })
    report=build_cohort_calibration({"team":"Test","season":"2023/24","players":players},minimum_peer_count=4)
    first=next(p for p in report["players"] if p["player_id"]=="cb0")
    detail=first["dimension_scores"]["defense"]["metrics"]["tackles"]
    assert detail["comparison_level"]=="TACTICAL_ROLE"
    assert detail["peer_count"]==5


def test_hierarchical_calibration_falls_back_to_specialised_position():
    from kenny.kte.player_cohort_calibration import build_cohort_calibration
    players=[]
    for i in range(5):
        players.append({
            "player_id":f"p{i}", "position_family":"defender",
            "dominant_specialised_position":"centre_back",
            "dominant_tactical_role":"ball_playing_centre_back" if i<2 else "unclassified",
            "total_minutes_observed":900, "per90":{"tackles":float(i+1)},
            "metric_quality":{"tackles":{"status":"USABLE"}},
        })
    report=build_cohort_calibration({"team":"Test","season":"2023/24","players":players},minimum_peer_count=3)
    first=next(p for p in report["players"] if p["player_id"]=="p0")
    assert first["dimension_scores"]["defense"]["metrics"]["tackles"]["comparison_level"]=="SPECIALISED_POSITION"
