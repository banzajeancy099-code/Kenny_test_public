#!/usr/bin/env bash
set -euo pipefail

profile="${ARCHIVE_PROFILE:-all-curated}"
root="$(git rev-parse --show-toplevel)"
stage="${RUNNER_TEMP:-/tmp}/kenny-mega-tree"
source_tmp="${RUNNER_TEMP:-/tmp}/kenny-mega-source"
source_zip="$root/data/training/2023-24/kte_2023_24_curated_no_h2h_no_odds.zip"

rm -rf "$stage" "$source_tmp"
mkdir -p "$stage/00_CATALOGUE" "$source_tmp"

case "$profile" in
  all-curated|kte-2023-24|kpe-genoa-2023-24) ;;
  *) echo "::error::Unsupported ARCHIVE_PROFILE."; exit 2 ;;
esac

write_title() {
  local path="$1" title="$2" detail="$3"
  mkdir -p "$path"
  {
    printf '%s\n' "$title"
    printf '%s\n\n' '========================================'
    printf '%s\n' "$detail"
    printf 'created_utc=%s\n' "$(date -u +%Y-%m-%dT%H:%M:%SZ)"
  } > "$path/000_LISEZ_MOI.txt"
}

write_title "$stage" "KENNY - BIBLIOTHEQUE DES CHAMPIONNATS" "Classement par championnat puis saison. Les fichiers portent un préfixe numérique pour conserver leur ordre."
write_title "$stage/00_CATALOGUE" "00 - CATALOGUE GENERAL" "Index et provenance de la bibliothèque MEGA."

if [[ "$profile" != "kpe-genoa-2023-24" ]]; then
  [[ -f "$source_zip" ]] || { echo "::error::Curated KTE ZIP is missing."; exit 1; }
  unzip -q "$source_zip" -d "$source_tmp"
  mapfile -t entries < <(unzip -Z1 "$source_zip" | grep -v '/$' | LC_ALL=C sort)
  declare -A counters=()
  for entry in "${entries[@]}"; do
    lower="${entry,,}"
    [[ "$lower" == "manifest.json" || "$lower" == "manifest.txt" ]] && {
      cp "$source_tmp/$entry" "$stage/00_CATALOGUE/001_MANIFEST_KTE_2023-24.json"
      continue
    }
    if [[ "$lower" == *greece* || "$lower" == *greek* ]]; then
      champ="GRECE_SUPER_LEAGUE"
      title="GRECE - SUPER LEAGUE"
    elif [[ "$lower" == *italy* || "$lower" == *italia* || "$lower" == *serie_a* ]]; then
      champ="ITALIE_SERIE_A"
      title="ITALIE - SERIE A"
    elif [[ "$lower" == *turkey* || "$lower" == *turkiye* || "$lower" == *turquie* ]]; then
      champ="TURQUIE_COMPETITION_A_CONFIRMER"
      title="TURQUIE - COMPETITION A CONFIRMER"
    elif [[ "$lower" == *japan* || "$lower" == *j1* ]]; then
      champ="JAPON_J1_LEAGUE"
      title="JAPON - J1 LEAGUE"
    else
      echo "::error::Unmapped KTE archive entry: $entry"
      printf 'Archive entries:\n%s\n' "${entries[*]}"
      exit 1
    fi
    season="$stage/CHAMPIONNATS/$champ/2023-24"
    write_title "$season" "$title | SAISON 2023-24" "Données KTE historiques 2023/24. Source : archive curatée sans H2H ni cotes."
    key="$champ"
    n=$(( ${counters[$key]:-0} + 1 ))
    counters[$key]=$n
    base="$(basename "$entry")"
    printf -v prefix '%03d' "$n"
    mkdir -p "$season/01_KTE"
    cp "$source_tmp/$entry" "$season/01_KTE/${prefix}_${base}"
  done
fi

if [[ "$profile" != "kte-2023-24" ]]; then
  geno="$stage/CHAMPIONNATS/ITALIE_SERIE_A/2023-24/02_KPE_GENOA"
  write_title "$stage/CHAMPIONNATS/ITALIE_SERIE_A/2023-24" "ITALIE - SERIE A | SAISON 2023-24" "KTE et KPE sont classés dans des catégories distinctes."
  write_title "$geno" "KPE - GENOA | 2023-24" "Audit sémantique Bzzoiro v2, chronologie et recherches vérifiées. Ce lot ne prétend pas contenir les 858 lignes brutes complètes."
  files=(
    "data/player_evaluation/audits/genoa_2023_24/SEMANTIC_AUDIT_BZZOIRO_V2.md"
    "data/player_evaluation/chronology/genoa_2023_24/moteur_chrono.md"
    "data/research/genoa_2023_24_first_appearance_audit.md"
    "data/research/genoa_2023_24_first_serie_a_appearances_verified.csv"
    "data/research/genoa_2023_24_five_match_windows.csv"
    "data/research/genoa_2023_24_five_match_windows_summary.json"
    "data/research/genoa_2023_24_serie_a_match_log.csv"
  )
  n=0
  for rel in "${files[@]}"; do
    [[ -f "$root/$rel" ]] || { echo "::error::Required KPE file missing: $rel"; exit 1; }
    n=$((n+1))
    printf -v prefix '%03d' "$n"
    cp "$root/$rel" "$geno/${prefix}_$(basename "$rel")"
  done
fi

# Keep a top-level chronological index and checksums for every file in this tree.
{
  printf 'KENNY MEGA LIBRARY\n'
  printf 'profile=%s\n' "$profile"
  printf 'repository=%s\n' "${GITHUB_REPOSITORY:-local}"
  printf 'commit=%s\n' "$(git -C "$root" rev-parse HEAD)"
  printf 'created_utc=%s\n\n' "$(date -u +%Y-%m-%dT%H:%M:%SZ)"
  printf 'Folder order: CHAMPIONNATS / championnat / saison / categorie / 000, 001, 002...\n'
  printf '\nFILE CHECKSUMS\n'
  while IFS= read -r -d '' file; do
    rel="${file#"$stage/"}"
    (cd "$stage" && sha256sum "$rel")
  done < <(find "$stage" -type f ! -path "$stage/00_CATALOGUE/001_INDEX_ET_SHA256.txt" -print0 | LC_ALL=C sort -z)
} > "$stage/00_CATALOGUE/001_INDEX_ET_SHA256.txt"

printf 'KENNY_ARCHIVE_BUILD=verified\n'
printf 'KENNY_ARCHIVE_PROFILE=%s\n' "$profile"
printf 'KENNY_ARCHIVE_FILE_COUNT=%s\n' "$(find "$stage" -type f | wc -l)"
printf 'KENNY_ARCHIVE_ROOT=%s\n' "$stage"
if [[ -n "${GITHUB_ENV:-}" ]]; then
  printf 'MEGA_ARCHIVE_ROOT=%s\n' "$stage" >> "$GITHUB_ENV"
fi
