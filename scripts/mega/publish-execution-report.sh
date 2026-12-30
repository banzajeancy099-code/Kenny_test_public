#!/usr/bin/env bash
set -euo pipefail

: "${MEGA_EMAIL:?MEGA_EMAIL is required}"
: "${MEGA_PASSWORD:?MEGA_PASSWORD is required}"
: "${MEGA_ARCHIVE_ROOT:?MEGA_ARCHIVE_ROOT is required}"
: "${MEGA_UPLOAD_MANIFEST:?MEGA_UPLOAD_MANIFEST is required}"
[[ -f "$MEGA_UPLOAD_MANIFEST" ]] || { echo "::error::Verified MEGA upload manifest is missing."; exit 1; }

run_id="${GITHUB_RUN_ID:-0}"
run_attempt="${GITHUB_RUN_ATTEMPT:-1}"
workflow_name="${GITHUB_WORKFLOW:-Kenny MEGA Archive Transfer}"
commit="${GITHUB_SHA:-unknown}"
profile="${ARCHIVE_PROFILE:-all-curated}"
remote_root="/Kenny-Archives"
report_id="github-${run_id}-${run_attempt}"
catalogue="${MEGA_ARCHIVE_ROOT}/00_CATALOGUE"
report_file="${catalogue}/003_RAPPORT_EXECUTION_${run_id}_${run_attempt}.json"
index_file="${catalogue}/001_INDEX_ET_SHA256.txt"

[[ -d "$catalogue" ]] || { echo "::error::Archive catalogue folder missing."; exit 1; }
[[ -f "$index_file" ]] || { echo "::error::Archive checksum index missing."; exit 1; }

file_count="$(wc -l < "$MEGA_UPLOAD_MANIFEST" | tr -d ' ')"
index_sha="$(sha256sum "$index_file" | awk '{print $1}')"
created_utc="$(date -u +%Y-%m-%dT%H:%M:%SZ)"

jq -n \
  --arg reportId "$report_id" \
  --arg workflowName "$workflow_name" \
  --arg profile "$profile" \
  --arg commit "$commit" \
  --arg status "COMPLETED" \
  --arg megaRoot "$remote_root" \
  --arg createdUtc "$created_utc" \
  --arg indexSha256 "$index_sha" \
  --argjson runId "$run_id" \
  --argjson runAttempt "$run_attempt" \
  --argjson fileCount "$file_count" \
  --slurpfile archiveFiles "$MEGA_UPLOAD_MANIFEST" \
  '{reportId:$reportId,workflowName:$workflowName,profile:$profile,commit:$commit,status:$status,megaRoot:$megaRoot,runId:$runId,runAttempt:$runAttempt,fileCount:$fileCount,createdUtc:$createdUtc,indexSha256:$indexSha256,verification:"MEGA_FILES_SHA256_VERIFIED",archiveFiles:$archiveFiles}' \
  > "$report_file"

report_hash="$(sha256sum "$report_file" | awk '{print $1}')"
verify_dir="$(mktemp -d)"
cleanup() { rm -rf "$verify_dir"; mega-logout >/dev/null 2>&1 || true; }
trap cleanup EXIT

mega-login "$MEGA_EMAIL" "$MEGA_PASSWORD" >/dev/null
mega-put "$report_file" "$remote_root/00_CATALOGUE/$(basename "$report_file")" >/dev/null
mega-get "$remote_root/00_CATALOGUE/$(basename "$report_file")" "$verify_dir/" >/dev/null
remote_report="$verify_dir/$(basename "$report_file")"
[[ -f "$remote_report" ]] || { echo "::error::MEGA report download verification failed."; exit 1; }
[[ "$report_hash" == "$(sha256sum "$remote_report" | awk '{print $1}')" ]] || {
  echo "::error::MEGA report SHA-256 mismatch."
  exit 1
}
echo "MEGA_EXECUTION_REPORT=verified"
echo "MEGA_EXECUTION_REPORT_PATH=$remote_root/00_CATALOGUE/$(basename "$report_file")"

if [[ -n "${KENNY_REPORT_API_URL:-}" || -n "${KENNY_RUNNER_REPORT_SECRET:-}" ]]; then
  [[ -n "${KENNY_REPORT_API_URL:-}" && -n "${KENNY_RUNNER_REPORT_SECRET:-}" ]] || {
    echo "::error::Both KENNY_REPORT_API_URL and KENNY_RUNNER_REPORT_SECRET must be configured together."
    exit 1
  }

  # Mirror the Worker catalogue validation locally and identify bad rows
  # without printing credentials or the complete report.
  invalid_entries="$(jq -r '
    .archiveFiles | to_entries[] |
    [
      (if (.value.leagueKey|type) != "string" or (.value.leagueKey|length) == 0 then "leagueKey" else empty end),
      (if (.value.season|type) != "string" or (.value.season|length) == 0 then "season" else empty end),
      (if (.value.category|type) != "string" or (.value.category|length) == 0 then "category" else empty end),
      (if (.value.fileName|type) != "string" or (.value.fileName|length) == 0 then "fileName" else empty end),
      (if (.value.megaObjectRef|type) != "string" or ((.value.megaObjectRef|startswith("/Kenny-Archives/"))|not) or (.value.megaObjectRef|contains("..")) then "megaObjectRef" else empty end),
      (if (.value.sizeBytes|type) != "number" or .value.sizeBytes < 0 or (.value.sizeBytes|floor) != .value.sizeBytes then "sizeBytes" else empty end),
      (if (.value.sha256|type) != "string" or (.value.sha256|test("^[a-fA-F0-9]{64}$")|not) then "sha256" else empty end)
    ] as $bad | select($bad|length > 0) |
    ("archiveFiles[" + (.key|tostring) + "] invalid fields: " + ($bad|join(",")))
  ' "$report_file")"
  if [[ -n "$invalid_entries" ]]; then
    echo "::error::Local catalogue validation found invalid entries:"
    while IFS= read -r invalid_line; do echo "::error::$invalid_line"; done <<< "$invalid_entries"
    exit 1
  fi

  relay_http_code="$(curl --silent --show-error \
    --request POST "$KENNY_REPORT_API_URL/v1/runner/reports" \
    --header "Authorization: Bearer $KENNY_RUNNER_REPORT_SECRET" \
    --header "Content-Type: application/json" \
    --data-binary "@$report_file" \
    --output "$verify_dir/relay-response.json" \
    --write-out '%{http_code}')"
  if [[ "$relay_http_code" != "201" ]]; then
    echo "::error::Cloudflare report relay returned HTTP $relay_http_code."
    if jq -e 'type == "object" and has("error")' "$verify_dir/relay-response.json" >/dev/null 2>&1; then
      relay_error="$(jq -r '.error' "$verify_dir/relay-response.json")"
      echo "::error::Cloudflare relay error code: $relay_error"
    else
      echo "::error::Cloudflare relay response was not a recognized JSON error."
    fi
    exit 1
  fi
  jq -e '.ok == true and .stored == true' "$verify_dir/relay-response.json" >/dev/null
  echo "CLOUDFLARE_REPORT_RELAY=verified"
else
  echo "CLOUDFLARE_REPORT_RELAY=not_configured"
fi

if [[ -n "${GITHUB_STEP_SUMMARY:-}" ]]; then
  {
    echo "## Kenny — rapport d'archivage"
    echo "- Profil : $profile"
    echo "- Exécution : $run_id (tentative $run_attempt)"
    echo "- Fichiers archivés et vérifiés : $file_count"
    echo "- MEGA : $remote_root/00_CATALOGUE/$(basename "$report_file")"
    echo "- SHA-256 du catalogue : $index_sha"
    echo "- Rapport MEGA : vérifié"
    if [[ -n "${KENNY_REPORT_API_URL:-}" && -n "${KENNY_RUNNER_REPORT_SECRET:-}" ]]; then
      echo "- Relais Cloudflare : vérifié"
    else
      echo "- Relais Cloudflare : non configuré"
    fi
  } >> "$GITHUB_STEP_SUMMARY"
fi
