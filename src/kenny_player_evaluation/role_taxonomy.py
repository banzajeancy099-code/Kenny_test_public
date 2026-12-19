"""KPE position taxonomy: family, specialised position and tactical role are separate."""
from __future__ import annotations
import re, unicodedata
from collections import defaultdict
from typing import Any

ROLE_ALIASES = {
 "goalkeeper":{"goalkeeper","keeper","gk","gardien","gardien de but"},
 "centre_back":{"centre-back","center-back","cb","dc","défenseur central","central defender"},
 "left_centre_back":{"left centre-back","left center-back","lcb","défenseur central gauche"},
 "right_centre_back":{"right centre-back","right center-back","rcb","défenseur central droit"},
 "full_back":{"full-back","fullback","right-back","left-back","rb","lb","latéral","arrière latéral"},
 "wing_back":{"wing-back","right wing-back","left wing-back","rwb","lwb","piston"},
 "defensive_midfielder":{"defensive midfielder","dm","mdf","milieu défensif","holding midfielder","sentinelle","milieu récupérateur"},
 "central_midfielder":{"central midfielder","cm","milieu relayeur","box-to-box","relayeur","milieu central"},
 "attacking_midfielder":{"attacking midfielder","am","cam","moc","milieu offensif","number 10","meneur de jeu"},
 "winger":{"winger","lw","rw","ailier","wide forward"},
 "second_striker":{"second striker","ss","support striker","second attaquant"},
 "striker":{"striker","centre-forward","center-forward","cf","st","avant-centre","forward","attaquant axial"},
}
FAMILY_CODES={"G":"goalkeeper","GK":"goalkeeper","D":"defender","DEF":"defender","M":"midfielder","MID":"midfielder","F":"forward","FW":"forward","ATT":"forward"}
ROLE_FAMILY={"goalkeeper":"goalkeeper","centre_back":"defender","left_centre_back":"defender","right_centre_back":"defender","full_back":"defender","wing_back":"defender","defensive_midfielder":"midfielder","central_midfielder":"midfielder","attacking_midfielder":"midfielder","winger":"forward","second_striker":"forward","striker":"forward"}
# Metric lists are relevance templates, not trained weights or scores.
ROLE_METRICS = {
 "goalkeeper":{"shot_stopping":["saves","save_pct"],"area_control":["claims","sweeper_actions"],"distribution":["passes_completed_pct"]},
 "centre_back":{"defending":["interceptions","clearances","blocked_scoring_attempt","outfielder_blocks"],"duels":["aerial_duels_won_pct","ground_duels_won_pct"],"build_up":["passes_completed_pct","progressive_passes"]},
 "left_centre_back":{"defending":["interceptions","clearances","blocked_scoring_attempt","outfielder_blocks"],"duels":["aerial_duels_won_pct","ground_duels_won_pct"],"build_up":["passes_completed_pct","progressive_passes"]},
 "right_centre_back":{"defending":["interceptions","clearances","blocked_scoring_attempt","outfielder_blocks"],"duels":["aerial_duels_won_pct","ground_duels_won_pct"],"build_up":["passes_completed_pct","progressive_passes"]},
 "full_back":{"defending":["interceptions","tackles_won","ground_duels_won_pct"],"progression":["progressive_carries","progressive_passes"],"width_creation":["crosses","shot_assists","key_passes"]},
 "wing_back":{"defending":["interceptions","tackles_won","ground_duels_won_pct"],"progression":["progressive_carries","progressive_passes"],"width_creation":["crosses","shot_assists","key_passes"]},
 "defensive_midfielder":{"ball_winning":["interceptions","tackles_won","ball_recoveries"],"duels":["ground_duels_won_pct"],"distribution":["passes_completed_pct","progressive_passes"]},
 "central_midfielder":{"progression":["progressive_passes","progressive_carries"],"distribution":["passes_completed_pct","key_passes"],"defensive_work":["interceptions","tackles_won","ball_recoveries"]},
 "attacking_midfielder":{"chance_creation":["key_passes","xa","shot_assists","big_chances_created"],"progression":["progressive_passes","successful_dribbles"],"finishing":["shots","xg"]},
 "winger":{"take_ons_progression":["successful_dribbles","progressive_carries"],"creation":["crosses","key_passes","xa","shot_assists"],"threat":["shots","xg"]},
 "second_striker":{"link_play":["key_passes","xa","shot_assists"],"finishing":["shots","xg","goals"],"progression":["successful_dribbles"]},
 "striker":{"finishing":["shots","shots_on_target","xg","goals"],"link_play":["key_passes","xa","assists"],"duels":["aerial_duels_won_pct"]},
}
def _clean(value: Any) -> str:
 raw=str(value or "").strip().lower().replace("_"," ").replace("-"," ")
 raw=unicodedata.normalize("NFKD",raw)
 raw="".join(c for c in raw if not unicodedata.combining(c))
 return re.sub(r"\s+"," ",raw)
def classify_position(value: Any) -> dict[str,str|None]:
 raw=_clean(value)
 if raw.upper() in FAMILY_CODES:
  return {"position_family":FAMILY_CODES[raw.upper()],"specialised_position":None,"tactical_role":None}
 for role,aliases in ROLE_ALIASES.items():
  if raw==_clean(role) or raw in {_clean(a) for a in aliases}:
   return {"position_family":ROLE_FAMILY[role],"specialised_position":role,"tactical_role":None}
 return {"position_family":None,"specialised_position":None,"tactical_role":None}
def normalize_role(value: Any) -> str:
 return classify_position(value)["specialised_position"] or "unclassified"
def resolve_dominant_role(matches: list[dict[str,Any]], threshold: float=.60) -> dict[str,Any]:
 roles=defaultdict(float); families=defaultdict(float); total=0.0
 for m in matches:
  mins=float(m.get("minutes") or 0)
  if mins<=0: continue
  total+=mins
  if m.get("role") and m["role"]!="unclassified":
   roles[m["role"]]+=mins
   fam=ROLE_FAMILY.get(m["role"])
   if fam: families[fam]+=mins
  elif m.get("position_family"): families[m["position_family"]]+=mins
 ranked=sorted(roles.items(),key=lambda x:(-x[1],x[0]))
 top,mins=ranked[0] if ranked else ("unclassified",0.0)
 share=mins/total if total else 0.0
 ok=bool(top!="unclassified" and share>=threshold and (len(ranked)==1 or mins>ranked[1][1]))
 fr=sorted(families.items(),key=lambda x:(-x[1],x[0]))
 return {"dominant_role":top if ok else "unclassified","dominant_role_confidence_pct":round(share*100,2) if ok else None,
 "role_minutes":{k:round(v,1) for k,v in sorted(roles.items())},"family_minutes":{k:round(v,1) for k,v in sorted(families.items())},
 "position_family":fr[0][0] if fr and total and fr[0][1]/total>=threshold else None,
 "role_resolution_status":"RESOLVED_BY_MINUTES" if ok else ("NO_TACTICAL_ROLE_EVIDENCE" if not ranked else "AMBIGUOUS_ROLE_DISTRIBUTION"),
 "threshold_pct":threshold*100}
