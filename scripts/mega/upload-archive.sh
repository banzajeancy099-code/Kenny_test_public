#!/usr/bin/env bash
set -euo pipefail

: "${MEGA_EMAIL:?MEGA_EMAIL is required}"
: "${MEGA_PASSWORD:?MEGA_PASSWORD is required}"
: "${MEGA_ARCHIVE:?MEGA_ARCHIVE must point to a ZIP archive}"

if [[ ! -f "$MEGA_ARCHIVE" || "$MEGA_ARCHIVE" != *.zip ]]; then
  echo "::error::MEGA_ARCHIVE must be an existing .zip file."
  exit 2
fi

command -v mega-login >/dev/null
command -v mega-put >/dev/null
command -v mega-get >/dev/null
command -v mega-ls >/dev/null

work_dir="$(mktemp -d)"
cleanup() {
  rm -rf "$work_dir"
  mega-logout >/dev/null 2>&1 || true
}
trap cleanup EXIT

# Credentials are supplied only to the isolated runner. Never enable shell tracing.
mega-login "$MEGA_EMAIL" "$MEGA_PASSWORD" >/dev/null
mega-whoami >/dev/null

archive_name="$(basename "$MEGA_ARCHIVE")"
archive_hash="$(sha256sum "$MEGA_ARCHIVE" | awk '{print $1}')"
date_path="$(date -u +%Y/%m/%d)"
run_tag="${GITHUB_RUN_ID:-manual}-${GITHUB_RUN_ATTEMPT:-1}"
remote_dir="/Kenny-Archives/$date_path/$run_tag"
remote_file="$remote_dir/$archive_name"

mega-mkdir -p "$remote_dir" >/dev/null
mega-put "$MEGA_ARCHIVE" "$remote_file" >/dev/null
mega-ls "$remote_file" >/dev/null

# Download the uploaded object back and compare bytes before reporting success.
mega-get "$remote_file" "$work_dir/" >/dev/null
downloaded="$work_dir/$archive_name"
if [[ ! -f "$downloaded" ]]; then
  echo "::error::MEGA upload verification failed: downloaded file is missing."
  exit 1
fi

downloaded_hash="$(sha256sum "$downloaded" | awk '{print $1}')"
if [[ "$archive_hash" != "$downloaded_hash" ]]; then
  echo "::error::MEGA upload verification failed: SHA-256 mismatch."
  exit 1
fi

printf 'MEGA_ARCHIVE_UPLOAD=verified\n'
printf 'MEGA_REMOTE_PATH=%s\n' "$remote_file"
printf 'MEGA_SHA256=%s\n' "$archive_hash"
printf 'MEGA_SIZE_BYTES=%s\n' "$(stat -c '%s' "$MEGA_ARCHIVE")"
