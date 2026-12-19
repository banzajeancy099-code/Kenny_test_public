# KPE — Position and tactical-role model

Status: `IMPLEMENTED_EXPERIMENTAL_TAXONOMY_NOT_CERTIFIED`

## Three distinct labels

KPE now keeps three concepts separate:

1. **Position family**: goalkeeper, defender, midfielder, forward. Provider codes G/D/M/F identify only this broad family.
2. **Specialised position**: goalkeeper, centre-back, full-back, wing-back, defensive midfielder, central midfielder, attacking midfielder, winger, second striker, striker (with left/right centre-back variants).
3. **Tactical role**: a match-level function such as ball-playing centre-back, stopper, sweeper, overlapping/inverted full-back, holding or ball-winning midfielder, deep-lying playmaker (regista), box-to-box midfielder, mezzala, advanced/wide playmaker, inside forward, touchline winger, target forward, poacher, pressing forward or false nine.

A player-card position may establish a specialised-position hint. It is never promoted to a match tactical role. Tactical roles are accepted only from the match-level `tactical_role` field. If this evidence is absent, KPE reports `unclassified` for tactical role rather than guessing.

## Resolution rule

- Only positive-minute appearances contribute.
- Role distribution is weighted by minutes, not by number of appearances.
- A dominant label is reported only if it has at least 60% of the player's observed minutes and strictly exceeds the next label.
- The 60% threshold is experimental and must be evaluated on multi-team, multi-season samples before certification.
- Conflicting or insufficient evidence remains ambiguous/unclassified.

## Role-specific metric relevance

The `ROLE_METRICS` templates group indicators by football function (for example, centre-back defending/duels/build-up; defensive-midfielder ball-winning/duels/distribution; winger take-ons/progression/creation/threat; striker finishing/link-play/duels).

These lists are **not numeric weights**, not a score formula, and not validated by outcome data. They determine which indicators are surfaced in the descriptive role profile. Numeric weights must be learned or calibrated only after:
- semantic certification of each metric and denominator;
- enough examples across independent teams, competitions and seasons;
- documented tactical-role labels with provenance;
- an independent evaluation target and chronological validation;
- role-specific error, stability and coverage checks.

## Output fields

- `position_family`
- `dominant_role_group` (legacy field for dominant specialised position)
- `dominant_role_confidence_pct`
- `role_resolution_status`
- `dominant_tactical_role`
- `tactical_role_confidence_pct`
- `tactical_role_resolution_status`
- minute distributions for family, specialised position and tactical role

## Safety and scope

This change is taxonomy and descriptive-profile logic only. It does not train a predictive model, generate a certified 0–100 score, infer tactical roles from G/D/M/F, impute missing values, use odds/H2H/friendlies, call Bzzoiro, write to Neon, deploy, or merge the PR.
