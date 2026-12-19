# KPE — Integration of individual evaluation and collective calibration

Status: `EXPERIMENTAL_INTEGRATION_IMPLEMENTED_NOT_CERTIFIED`

## Integrated pipeline

1. The player-evaluation engine resolves identity, positive-minute appearances, position family, specialised position, match-evidenced tactical role, metric coverage and descriptive per-90 indicators.
2. The existing KPE cohort-training script learns a comparison reference from the available players. It resolves broad position only from positive-minute playing time, requires a unique 60% minutes majority, excludes ambiguous profiles and unused substitutes, and computes leave-one-player-out empirical percentiles.
3. `training_integration.py` joins the resulting dimension scores back to player profiles by stable player ID, then verifies team, season and broad position family before attaching any score.
4. The report includes a short evidence-based profile conclusion only when comparable dimension scores exist.

## Dimensions

- **Défense**: tackles, tackles won, interceptions, clearances, blocks and errors leading to goals where available.
- **Duels**: duel wins and derived win rates, with aerial duel evidence kept separate.
- **Passes**: completed passes, pass-completion percentage and completed long passes.
- **Récupérations**: direct ball-recovery counter only. This is explicitly a single-indicator dimension and carries a warning.
- **Création**: key passes, assists, xA, big chances created, crosses and shot assists where available.
- **Finition** remains a forward-specific dimension; dimensions are position-aware, not forced onto every position.

Each metric is normalized per 90 minutes when it is a count. Completion/win percentages use their explicit denominators. Missing values remain missing. A metric needs at least four other comparable players; multi-indicator dimensions need at least two observed metrics, except recoveries which is transparently single-indicator.

## Meaning of 0–100

A score is an empirical leave-one-player-out percentile against other players in the same broad-position cohort in the training dataset. It is **not** an absolute skill grade, a probability, a supervised model prediction, or a certified league-wide ranking. The current Genoa 2023/24 cohort is small and internal; scores must remain quarantined. The percentile implementation reverses the direction for lower-is-better error/loss indicators.

## Role handling and current limits

The current archived training matrix only supports broad provider position groups G/D/M/F. The detailed individual-evaluation taxonomy remains available, but the collective training process must not pretend it has certified specialised-position or tactical-role cohorts. Tactical-role-specific scores require reliable match-level tactical-role evidence and a sufficiently large multi-team reference cohort.

Provider raw rating and BSD rating remain excluded from predictor features to avoid circular scoring. No odds, H2H, friendlies, imputation, API calls, Neon writes, production training, deployment or PR merge are part of this integration.
