from __future__ import annotations

import csv
import io
import json
import hashlib
import zipfile

from scripts.prepare_first_season_inputs import read_artifact


def test_first_season_builder_preserves_raw_nulls_and_does_not_use_model_matrix(tmp_path):
    raw = io.StringIO(newline="")
    fields = ["season_id", "event_id", "phase_6", "target_result",
              "target_over_2_5", "target_home_goals", "target_away_goals",
              "home_form", "h2h_prior_matches"]
    writer = csv.DictWriter(raw, fieldnames=fields)
    writer.writeheader()
    for i in range(240):
        writer.writerow({
            "season_id": "362", "event_id": f"g{i}",
            "phase_6": str(i % 6 + 1), "target_result": ("H", "D", "A")[i % 3],
            "target_over_2_5": str(i % 2), "target_home_goals": "2" if i % 2 else "1",
            "target_away_goals": "1" if i % 2 else "0",
            "home_form": "" if i == 0 else str(i), "h2h_prior_matches": "0",
        })
    summary = {
        "preliminary_training_ready": True, "odds_used": False,
        "database_written": False,
    }
    source = tmp_path / "source.zip"
    with zipfile.ZipFile(source, "w") as archive:
        archive.writestr("training_dataset.csv", raw.getvalue())
        archive.writestr("training_dataset_summary.json", json.dumps(summary))

    csv_bytes, summary_bytes, meta = read_artifact(source, "greece")
    rows = list(csv.DictReader(io.StringIO(csv_bytes.decode("utf-8"))))
    output_summary = json.loads(summary_bytes)

    assert len(rows) == 240
    assert rows[0]["home_form"] == ""
    assert "h2h_prior_matches" not in rows[0]
    assert meta["imputation_applied"] is False
    assert meta["null_counts"]["home_form"] == 1
    assert output_summary["imputation_applied"] is False
    assert output_summary["model_matrix_used"] is False
    assert output_summary["csv_sha256"] == hashlib.sha256(csv_bytes).hexdigest()
