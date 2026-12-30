#!/usr/bin/env bash
set -euo pipefail

profile="${ARCHIVE_PROFILE:-all-curated}"
root="$(git rev-parse --show-toplevel)"
stage="${RUNNER_TEMP:-/tmp}/kenny-archive-stage"
archive="${RUNNER_TEMP:-/tmp}/kenny-curated-${profile}.zip"

rm -rf "$stage" "$archive"
mkdir -p "$stage"

files=()
case "$profile" in
  kte-2023-24)
    files+=(
      "data/training/2023-24/kte_2023_24_curated_no_h2h_no_odds.zip"
    )
    ;;
  kpe-genoa-2023-24)
    files+=(
      "data/player_evaluation/audits/genoa_2023_24/SEMANTIC_AUDIT_BZZOIRO_V2.md"
      "data/player_evaluation/chronology/genoa_2023_24/moteur_chrono.md"
      "data/research/genoa_2023_24_first_appearance_audit.md"
      "data/research/genoa_2023_24_first_serie_a_appearances_verified.csv"
      "data/research/genoa_2023_24_five_match_windows.csv"
      "data/research/genoa_2023_24_five_match_windows_summary.json"
      "data/research/genoa_2023_24_serie_a_match_log.csv"
    )
    ;;
  all-curated)
    files+=(
      "data/training/2023-24/kte_2023_24_curated_no_h2h_no_odds.zip"
      "data/player_evaluation/audits/genoa_2023_24/SEMANTIC_AUDIT_BZZOIRO_V2.md"
      "data/player_evaluation/chronology/genoa_2023_24/moteur_chrono.md"
      "data/research/genoa_2023_24_first_appearance_audit.md"
      "data/research/genoa_2023_24_first_serie_a_appearances_verified.csv"
      "data/research/genoa_2023_24_five_match_windows.csv"
      "data/research/genoa_2023_24_five_match_windows_summary.json"
      "data/research/genoa_2023_24_serie_a_match_log.csv"
    )
    ;;
  *)
    echo "::error::Unsupported ARCHIVE_PROFILE. Use all-curated, kte-2023-24, or kpe-genoa-2023-24."
    exit 2
    ;;
esac

for rel in "${files[@]}"; do
  if [[ ! -f "$root/$rel" ]]; then
    echo "::error::Required curated archive source is missing: $rel"
    exit 1
  fi
  mkdir -p "$stage/$(dirname "$rel")"
  cp -- "$root/$rel" "$stage/$rel"
done

{
  printf 'archive_profile=%s\n' "$profile"
  printf 'repository=%s\n' "${GITHUB_REPOSITORY:-local}"
  printf 'commit=%s\n' "$(git -C "$root" rev-parse HEAD)"
  printf 'created_utc=%s\n' "$(date -u +%Y-%m-%dT%H:%M:%SZ)"
  printf 'contents:\n'
  printf ' - %s\n' "${files[@]}"
  printf '\nsha256:\n'
  for rel in "${files[@]}"; do
    (cd "$root" && sha256sum "$rel")
  done
} > "$stage/MANIFEST.txt"

mkdir -p "$(dirname "$archive")"
(cd "$stage" && zip -q -r "$archive" .)
unzip -tq "$archive"
printf 'KENNY_ARCHIVE_BUILD=verified\n'
printf 'KENNY_ARCHIVE_PROFILE=%s\n' "$profile"
printf 'KENNY_ARCHIVE_FILE_COUNT=%s\n' "${#files[@]}"
printf 'KENNY_ARCHIVE_PATH=%s\n' "$archive"
printf 'KENNY_ARCHIVE_SIZE_BYTES=%s\n' "$(stat -c '%s' "$archive")"

if [[ -n "${GITHUB_ENV:-}" ]]; then
  printf 'MEGA_ARCHIVE=%s\n' "$archive" >> "$GITHUB_ENV"
fi
