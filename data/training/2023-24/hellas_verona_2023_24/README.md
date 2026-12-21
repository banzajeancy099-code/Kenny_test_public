# Hellas Verona 2023/24 — source recovery

The workflow `.github/workflows/hellas-verona-official-report-recovery.yml` downloads only URLs explicitly registered in `official_report_source_manifest.csv`. It validates HTTPS and the allowed official domains, checks that Lega final-report sources are PDFs, stores immutable raw downloads, and records byte counts and SHA-256 hashes.

## Run

The workflow starts automatically when the manifest, collector, or workflow changes on `kte-training-engines-test`. It can also be started manually from GitHub Actions.

## Output

The Actions artifact `hellas-verona-2023-24-official-source-evidence` contains raw downloaded reports and `source_download_audit.json`. The audit reports matchdays missing from the source manifest and any failed downloads.

## Important limitations

This is a source acquisition step, not an appearance extractor. It does not infer starters, substitutes, bench-only status, or minutes from PDF text. Those rows must be extracted from final post-match reports and reviewed. The current manifest contains only a subset of the 38 matchdays; missing matchdays are reported as gaps. Matchday 38 remains partial until official minutes are located.

No KPE certification, KTE training, model deployment, or Neon write is performed.

## First GitHub Actions execution — 2026-12-21

Run: https://github.com/banzajeancy099-code/Kenny_test_public/actions/runs/50751851808

The collector processed all 8 manifest rows. The Hellas Verona club HTML report for matchday 38 downloaded successfully (592,170 bytes). All 7 Lega PDF requests failed at DNS resolution for `img.legaseriea.it` on the GitHub runner (`Name or service not known`). The job correctly ended as failed and uploaded the evidence artifact anyway.

Artifact: https://github.com/banzajeancy099-code/Kenny_test_public/actions/runs/50751851808/artifacts/17416359819

This is an infrastructure/source-access failure, not evidence that the Lega reports are missing or invalid. The next recovery step is to establish a reliable official CDN route for the Lega PDFs; do not replace them with unofficial copies or downgrade their provenance. A follow-up collector revision also prints per-row errors into the Actions log for easier diagnosis.

Current result: 1/8 sources downloaded, 7/8 failed, 30 matchdays absent from the manifest. No appearances were auto-extracted, no minutes inferred, no certification or training performed.
