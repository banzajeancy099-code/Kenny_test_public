#!/usr/bin/env bash
set -euo pipefail

: "${MEGA_EMAIL:?MEGA_EMAIL is required}"
: "${MEGA_PASSWORD:?MEGA_PASSWORD is required}"
: "${MEGA_ARCHIVE_ROOT:?MEGA_ARCHIVE_ROOT must point to the structured archive root}"

if [[ ! -d "$MEGA_ARCHIVE_ROOT" ]]; then
  echo "::error::MEGA_ARCHIVE_ROOT is not a directory."
  exit 2
fi

command -v mega-login >/dev/null
command -v mega-put >/dev/null
command -v mega-get >/dev/null
command -v mega-ls >/dev/null
command -v mega-mkdir >/dev/null

verify_dir="$(mktemp -d)"
cleanup() {
  rm -rf "$verify_dir"
  mega-logout >/dev/null 2>&1 || true
}
trap cleanup EXIT

# Login is scoped to this ephemeral runner only.
mega-login "$MEGA_EMAIL" "$MEGA_PASSWORD" >/dev/null
mega-whoami >/dev/null

remote_root="/Kenny-Archives"
count=0
while IFS= read -r -d '' local_file; do
  rel="${local_file#"$MEGA_ARCHIVE_ROOT"/}"
  remote_file="$remote_root/$rel"
  remote_parent="${remote_file%/*}"
  verify_parent="$verify_dir/$(dirname "$rel")"
  mkdir -p "$verify_parent"

  mega-mkdir -p "$remote_parent" >/dev/null
  mega-put "$local_file" "$remote_file" >/dev/null
  mega-ls "$remote_file" >/dev/null

  mega-get "$remote_file" "$verify_parent/" >/dev/null
  downloaded="$verify_parent/$(basename "$local_file")"
  [[ -f "$downloaded" ]] || {
    echo "::error::Missing downloaded verification file: $rel"
    exit 1
  }

  source_hash="$(sha256sum "$local_file" | awk '{print $1}')"
  remote_hash="$(sha256sum "$downloaded" | awk '{print $1}')"
  [[ "$source_hash" == "$remote_hash" ]] || {
    echo "::error::SHA-256 mismatch for $rel"
    exit 1
  }

  count=$((count+1))
  printf 'MEGA_FILE_VERIFIED=%s\n' "$rel"
done < <(find "$MEGA_ARCHIVE_ROOT" -type f -print0 | LC_ALL=C sort -z)

[[ "$count" -gt 0 ]] || { echo "::error::No files found to upload."; exit 1; }
printf 'MEGA_TREE_UPLOAD=verified\n'
printf 'MEGA_REMOTE_ROOT=%s\n' "$remote_root"
printf 'MEGA_FILE_COUNT=%s\n' "$count"
