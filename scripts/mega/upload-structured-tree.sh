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
manifest_file="${RUNNER_TEMP:-/tmp}/kenny-mega-upload-manifest.jsonl"
: > "$manifest_file"
cleanup() {
  rm -rf "$verify_dir"
  mega-logout >/dev/null 2>&1 || true
}
trap cleanup EXIT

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
  source_hash="$(sha256sum "$local_file" | awk '{print $1}')"

  # MEGAcmd returns exit code 54 when mega-mkdir targets an existing folder.
  # Check first so repeated runs are safe and folders can grow incrementally.
  if ! mega-ls "$remote_parent" >/dev/null 2>&1; then
    mega-mkdir -p "$remote_parent" >/dev/null
  fi

  downloaded="$verify_parent/$(basename "$local_file")"
  if mega-ls "$remote_file" >/dev/null 2>&1; then
    # Keep immutable history: if the canonical path contains different bytes,
    # publish this revision under a deterministic SHA-256-suffixed filename.
    mega-get "$remote_file" "$verify_parent/" >/dev/null
    remote_hash="$(sha256sum "$downloaded" | awk '{print $1}')"
    if [[ "$source_hash" != "$remote_hash" ]]; then
      filename="$(basename "$local_file")"
      if [[ "$filename" == *.* ]]; then
        stem="${filename%.*}"
        extension=".${filename##*.}"
      else
        stem="$filename"
        extension=""
      fi
      versioned_name="${stem}__sha256_${source_hash:0:12}${extension}"
      remote_file="$remote_parent/$versioned_name"
      downloaded="$verify_parent/$versioned_name"
      if mega-ls "$remote_file" >/dev/null 2>&1; then
        mega-get "$remote_file" "$verify_parent/" >/dev/null
        versioned_hash="$(sha256sum "$downloaded" | awk '{print $1}')"
        [[ "$source_hash" == "$versioned_hash" ]] || {
          echo "::error::Versioned remote file has unexpected content: $rel"
          exit 1
        }
        printf 'MEGA_FILE_ALREADY_VERIFIED=%s (versioned)\n' "$rel"
      else
        mega-put "$local_file" "$remote_file" >/dev/null
        mega-get "$remote_file" "$verify_parent/" >/dev/null
        versioned_hash="$(sha256sum "$downloaded" | awk '{print $1}')"
        [[ "$source_hash" == "$versioned_hash" ]] || {
          echo "::error::SHA-256 mismatch for versioned file: $rel"
          exit 1
        }
        printf 'MEGA_FILE_VERSIONED=%s -> %s\n' "$rel" "$versioned_name"
      fi
    else
      printf 'MEGA_FILE_ALREADY_VERIFIED=%s\n' "$rel"
    fi
  else
    mega-put "$local_file" "$remote_file" >/dev/null
    mega-ls "$remote_file" >/dev/null
    mega-get "$remote_file" "$verify_parent/" >/dev/null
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
    printf 'MEGA_FILE_VERIFIED=%s\n' "$rel"
  fi

  if [[ "$rel" == CHAMPIONNATS/* ]]; then
    # Season-level README files have no category directory. Classify them
    # explicitly instead of treating the filename as a category.
    IFS='/' read -r _ league_key season category <<< "$(dirname "$rel")"
    file_name="$(basename "$rel")"
    if [[ -z "$category" ]]; then
      category="00_PRESENTATION"
    fi
    [[ -n "$league_key" && -n "$season" && -n "$file_name" ]] || {
      echo "::error::Invalid championship archive path: $rel"
      exit 1
    }
  else
    league_key="CATALOGUE"
    season="GLOBAL"
    category="CATALOGUE"
    file_name="$(basename "$rel")"
  fi
  size_bytes="$(stat -c '%s' "$local_file")"
  jq -cn --arg leagueKey "$league_key" --arg season "$season" --arg category "$category" \
    --arg fileName "$file_name" --arg megaObjectRef "$remote_file" \
    --arg sha256 "$source_hash" --argjson sizeBytes "$size_bytes" \
    '{leagueKey:$leagueKey,season:$season,category:$category,fileName:$fileName,megaObjectRef:$megaObjectRef,sizeBytes:$sizeBytes,sha256:$sha256}' \
    >> "$manifest_file"

  count=$((count+1))
done < <(find "$MEGA_ARCHIVE_ROOT" -type f -print0 | LC_ALL=C sort -z)
printf 'MEGA_UPLOAD_MANIFEST=%s\n' "$manifest_file"
if [[ -n "${GITHUB_ENV:-}" ]]; then
  printf 'MEGA_UPLOAD_MANIFEST=%s\n' "$manifest_file" >> "$GITHUB_ENV"
fi

[[ "$count" -gt 0 ]] || { echo "::error::No files found to upload."; exit 1; }
printf 'MEGA_TREE_UPLOAD=verified\n'
printf 'MEGA_REMOTE_ROOT=%s\n' "$remote_root"
printf 'MEGA_FILE_COUNT=%s\n' "$count"
