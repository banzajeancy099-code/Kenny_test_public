#!/usr/bin/env python3
"""Run the full archived Genoa 2023/24 season through KPE.\n\nGoalkeeper output is descriptive only when source shot-stopping fields are absent.\n"""
from __future__ import annotations
import argparse, json
from pathlib import Path
from kenny_engines.kpe.engine import build_player_report
from kenny_player_evaluation.engine import write_report

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("--input-dir",required=True)
    ap.add_argument("--training-report",required=True)
    ap.add_argument("--out",required=True)
    args=ap.parse_args()
    report=build_player_report("Genoa","2023/24",args.input_dir,args.training_report)
    out=Path(args.out); out.mkdir(parents=True,exist_ok=True)
    write_report(report["result"],out/"individual_evaluation")
    (out/"kpe_engine_output.json").write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding="utf-8")
    result=report["result"]
    print(json.dumps({
        "engine_id":report["engine_id"],"engine_status":report["engine_status"],
        "analysis_status":report["analysis_status"],
        "players":len(result.get("players",[])),
        "players_with_scores_attached":result.get("collective_calibration",{}).get("players_with_scores_attached",0),
        "safeguards":report["safeguards"],
        "output":"kpe_engine_output.json"
    },ensure_ascii=False,indent=2))
if __name__=="__main__": main()
