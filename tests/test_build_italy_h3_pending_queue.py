import gzip
import importlib.util
import io
import json
import unittest
import urllib.error
from email.message import Message
from unittest.mock import patch
import zipfile

SPEC = importlib.util.spec_from_file_location(
    "h3_builder", "scripts/build_italy_h3_pending_queue.py"
)
builder = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(builder)


def make_zip(files):
    stream = io.BytesIO()
    with zipfile.ZipFile(stream, "w", zipfile.ZIP_DEFLATED) as archive:
        for name, payload in files.items():
            archive.writestr(name, payload)
    return stream.getvalue()


class H3QueueBuilderTests(unittest.TestCase):
    def test_artifact_redirect_downloads_signed_url_without_forwarding_auth(self):
        headers = Message()
        headers["Location"] = "https://storage.example/signed-artifact"
        redirect = urllib.error.HTTPError(
            "https://api.github.com/artifact.zip", 302, "Found", headers, None
        )

        class RedirectingOpener:
            def open(self, request, timeout=0):
                self.request = request
                raise redirect

        opener = RedirectingOpener()
        with patch.object(builder.urllib.request, "build_opener", return_value=opener):
            with patch.object(builder.urllib.request, "urlopen", return_value=io.BytesIO(b"PK\\x03\\x04archive")) as storage:
                blob = builder.download_artifact("owner/repo", 123, "secret-token")

        self.assertEqual(blob, b"PK\\x03\\x04archive")
        self.assertEqual(storage.call_args.args[0], "https://storage.example/signed-artifact")
        self.assertNotIn("Authorization", storage.call_args.kwargs)

    def test_artifact_16784802194_is_scoped_to_public_repository(self):
        self.assertIn(16784802194, builder.PUBLIC_ARTIFACT_IDS)
        self.assertNotIn(16784802194, builder.PRIVATE_ARTIFACT_IDS)

    def test_forbidden_fields_removed_recursively(self):
        value = {
            "event_id": 7,
            "h2h_prior_goals": 4,
            "odds": {"home": 2.1},
            "team": {"market_value": 100, "goals": 2},
            "transfer_fee": "unknown",
        }
        self.assertEqual(builder.clean(value), {
            "event_id": 7, "team": {"goals": 2}
        })

    def test_json_array_is_expanded_to_individual_records(self):
        inner = make_zip({
            "matches_2023_24.json": json.dumps([
                {"event_id": 1, "h2h_prior_x": 9},
                {"event_id": 2, "odds_home": 1.5},
            ]).encode()
        })
        outer = make_zip({"nested/source.zip": inner})
        output = io.BytesIO()
        count = builder.process_zip(
            output, outer, repo=builder.PUBLIC_REPO, aid=123,
            aname="fixture", runid=456, archive_label="outer.zip"
        )
        rows = [json.loads(line) for line in output.getvalue().splitlines()]
        self.assertEqual(count, 2)
        self.assertEqual([r["payload"]["event_id"] for r in rows], [1, 2])
        self.assertTrue(all(r["temporal_eligibility"] == "NOT_CERTIFIED" for r in rows))
        self.assertTrue(all(r["source_available_at_utc"] is None for r in rows))
        self.assertTrue(all("h2h_prior_x" not in r["payload"] and
                            "odds_home" not in r["payload"] for r in rows))
        self.assertTrue(all(len(r["source_archive_chain"]) >= 1 for r in rows))

    def test_csv_rows_are_separate_and_keep_missing_values(self):
        outer = make_zip({
            "players_2024_25.csv": b"player_id,minutes,goals\n11,90,1\n12,,0\n"
        })
        output = io.BytesIO()
        count = builder.process_zip(
            output, outer, repo=builder.PUBLIC_REPO, aid=123,
            aname="csv", runid=456, archive_label="outer.zip"
        )
        rows = [json.loads(line) for line in output.getvalue().splitlines()]
        self.assertEqual(count, 2)
        self.assertEqual(rows[1]["payload"]["minutes"], "")
        self.assertEqual(rows[0]["season"], "2024/25")

    def test_explicit_source_ids_are_extracted_without_inference(self):
        payload = {"event_id": 501, "player": {"player_id": "p-7"}, "team_id": 22}
        output = io.BytesIO()
        builder.emit(output, repo=builder.PRIVATE_REPO, artifact_id=99,
                     artifact_name="test", run_id=88, path="italy/match.json",
                     fmt="json", payload=payload, ordinal=1,
                     archive_chain=(), member_sha="abc")
        record = json.loads(output.getvalue())
        self.assertEqual(record["source_match_id"], "501")
        self.assertEqual(record["source_player_id"], "p-7")
        self.assertEqual(record["source_team_id"], "22")
        self.assertEqual(record["league"], "Italy")

    def test_no_timestamp_or_temporal_assertion_is_promoted_to_proof(self):
        payload = {
            "event_id": 9,
            "fetched_at": "2026-12-01T12:00:00Z",
            "temporal_cutoff": "prior_results_available_at_least_3h_before_kickoff",
        }
        output = io.BytesIO()
        builder.emit(output, repo=builder.PRIVATE_REPO, artifact_id=99,
                     artifact_name="test", run_id=88, path="match.json",
                     fmt="json", payload=payload, ordinal=1,
                     archive_chain=(), member_sha="abc")
        record = json.loads(output.getvalue())
        self.assertIsNone(record["source_available_at_utc"])
        self.assertIsNone(record["h3_evidence_reference"])
        self.assertEqual(record["temporal_eligibility"], "NOT_CERTIFIED")
        self.assertIn("fetched_at", record["payload"])
        self.assertIn("temporal_cutoff", record["payload"])


if __name__ == "__main__":
    unittest.main()
