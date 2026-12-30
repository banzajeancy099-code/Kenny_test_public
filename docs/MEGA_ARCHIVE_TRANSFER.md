# Kenny MEGA championship library

## Folder model

MEGA is organized as a titled folder library, not as one ZIP per run:

```text
/Kenny-Archives/
  000_LISEZ_MOI.txt
  00_CATALOGUE/
    000_LISEZ_MOI.txt
    001_MANIFEST_KTE_2023-24.json
    001_INDEX_ET_SHA256.txt
  CHAMPIONNATS/
    ITALIE_SERIE_A/
      2023-24/
        000_LISEZ_MOI.txt
        01_KTE/
          001_...
        02_KPE_GENOA/
          000_LISEZ_MOI.txt
          001_...
    GRECE_SUPER_LEAGUE/
      2023-24/
        000_LISEZ_MOI.txt
        01_KTE/
          001_...
    TURQUIE_COMPETITION_A_CONFIRMER/
      2023-24/
        000_LISEZ_MOI.txt
        01_KTE/
          001_...
```

The exact championship folder names are generated from the source paths. Turkey's exact competition identity must be confirmed before renaming it. Only seasons with source data are populated; future seasons must not be represented as containing data until validated files exist.

## Ordering rules

- Championship folders use stable names.
- Season folders use chronological `YYYY-YY` names.
- Category folders separate KTE, KPE, KME and other future engines.
- Files inside each category are prefixed `001_`, `002_`, `003_` in deterministic source-path order.
- Each folder has a `000_LISEZ_MOI.txt` title/description.
- The global catalogue contains source provenance and SHA-256 checksums.
- Files are uploaded individually to their final MEGA folder. The workflow downloads each uploaded file back and compares SHA-256 before declaring success.

## Current data scope

- KTE: the curated 2023/24 archive named `kte_2023_24_curated_no_h2h_no_odds.zip`, split into championship folders based on source path.
- KPE: Genoa 2023/24 semantic audit, chronology and selected research files under Italy Serie A / 2023-24 / KPE.
- The KPE folder does not claim to contain the complete 858 player-match Bzzoiro v2 raw dataset.
- Japan J1 and future seasons are not populated unless matching validated source files are added.

## Security and boundaries

- GitHub Actions secrets: `MEGA_EMAIL` and `MEGA_PASSWORD`.
- MEGA credentials, recovery keys, passkeys, cookies and session files never go to Android, D1, Git or workflow artifacts.
- The runner is ephemeral; this is not a permanent 24/7 worker.
- The workflow does not delete or publicly share existing MEGA files.
- Cloudflare Worker and D1 are not modified by this archive workflow.
- No automatic task-queue trigger, Android archive browser, durable retry queue or resumable transfer is implemented yet.

## Workflow

Run `.github/workflows/kenny-mega-archive-transfer.yml` and choose:
- `all-curated`
- `kte-2023-24`
- `kpe-genoa-2023-24`

A run is certified only when it emits `MEGA_TREE_UPLOAD=verified` and every file passes SHA-256 round-trip verification.
