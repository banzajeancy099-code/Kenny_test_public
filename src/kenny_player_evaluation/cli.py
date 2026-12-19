import argparse
from pathlib import Path
from .engine import build_report, write_report

def main():
 p=argparse.ArgumentParser(description="KPE — analyse des joueurs par rôle et par match")
 p.add_argument("--team",required=True); p.add_argument("--season",required=True)
 p.add_argument("--input-dir",type=Path,required=True); p.add_argument("--output-dir",type=Path,required=True)
 a=p.parse_args(); report=build_report(a.team,a.season,a.input_dir); write_report(report,a.output_dir)
 print(f"Rapport KPE créé : {a.team} / {a.season}")

if __name__=="__main__": main()
