# Kenny Football — KTE public test repository

This repository is an experimental test workspace for Kenny's KTE (Kenny Training Engine) components. It is not the private source repository and is not a production deployment.

## Scope and safeguards
- KTE builds descriptive knowledge about championship behavior and club/player evolution. Passing unit tests does not certify a predictive model or authorize historical training.
- Historical seasons (2023/24, 2024/25, 2025/26) and current-season tracking (2026/27) are separate tracks.
- Observations must carry provenance and be available before the relevant decision time. Uncertified or post-match information must not become pre-match input.
- No betting odds, bookmaker or market data are permitted in the KTE data path.
- Friendlies, cups and league competitions must not be mixed.
- Missing or unverified values remain missing; no causal explanation is inferred without evidence.
- This public test repository must not contain credentials, private datasets, production database URLs or secret values.

## Repository layout
- `src/kenny/kte/` — KTE descriptive and longitudinal engines.
- `src/kenny/domain/` — shared domain models.
- `tests/` — isolated unit tests.
- `scripts/validate_first_season_bundle.py` — structural and content checks for the curated 2023/24 archive.
- `data/training/2023-24/` — exploratory archive; its temporal availability is not certified.
- `docs/` — architecture, data preparation and audit notes.
- `.github/workflows/` — controlled CI and validation workflows.

## Local unit tests
Python 3.12 is used by the KTE unit-test workflow. Install the exact test dependency set:

```bash
python -m pip install pip==25.0.1
python -m pip install --requirement requirements-test.lock
PYTHONPATH=src python -m pytest -q
```

The lock file pins pytest and its runtime dependencies. CI also pins the pip bootstrap version and GitHub Actions to immutable commit SHAs.

## Curated 2023/24 archive validation
The validation workflow checks ZIP integrity, expected archive members, row counts, IDs, phase coverage, target fields, forbidden H2H/odds columns and CSV hashes. It only creates a validation report.

Validation is not model training. A successful structural validation does not certify temporal availability, prove that every field was knowable before kickoff, or authorize training. The current curated archive covers Greece, Italy and Turkey only.

Run the validator locally:

```bash
python scripts/validate_first_season_bundle.py \
  --archive data/training/2023-24/kte_2023_24_curated_no_h2h_no_odds.zip \
  --output validation/kte_2023_24_validation_report.json
```

## Secrets and external services
- Store credentials only in GitHub Actions Secrets or a local ignored `.env` file.
- Never print secrets, place them in workflow artifacts, commit them, or paste them into issues.
- Do not expose Neon credentials or connect a public test workflow to a production database.
- API-collection workflows are separate from the KTE unit-test and archive-validation workflows. Do not dispatch them as part of routine CI.

## Current status
The KTE unit-test workflow and archive-validation workflow are separate. Their results must be reviewed independently. Neither passing workflow certifies the dataset's temporal availability or grants approval for model training, database writes or deployment.
