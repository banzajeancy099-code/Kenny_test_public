from datetime import UTC, datetime

from kenny.kte.neon_event_adapter import adapt_raw_events, read_neon_raw_events


DECISION = datetime(2026, 12, 16, tzinfo=UTC)


def fixture_certification_validator(reference, provenance):
    return reference == "audit-proof-fixture-001" and provenance.get("source") == "bzzoiro_api"


def canonical_row(**overrides):
    row = {
        "raw_event_id": 1,
        "run_id": 77,
        "league_id": 123,
        "source": "bzzoiro_api",
        "event_id_text": "fixture-001",
        "payload": {
            "synthetic_test": False,
            "training_authorized": True,
            "odds_included": False,
            "season": "2025/26",
            "competition": {"id": 123, "name": "Fixture League", "competition_type": "league"},
            "kte_observations": [{
                "observation_id": "fixture-001:player-minutes",
                "scope_type": "player",
                "scope_id": "player-1",
                "dimension": "player.minutes_per_match",
                "value": 82.5,
                "season_id": "2025/26",
                "season_order": 2,
                "phase": 4,
                "provenance": {
                    "source": "bzzoiro_api",
                    "observed_at": "2025-10-01T12:00:00Z",
                    "available_at": "2025-10-01T13:00:00Z",
                    "certified": True,
                    "certification_ref": "audit-proof-fixture-001",
                    "definition_version": "player-stats-v1",
                },
            }],
        },
    }
    row.update(overrides)
    return row


def test_certified_canonical_event_maps_to_knowledge_observation():
    report = adapt_raw_events([canonical_row()], DECISION, certification_validator=fixture_certification_validator)
    assert report.scanned_events == 1
    assert report.accepted_observations == 1
    assert report.rejected == ()
    observation = report.observations[0]
    assert observation.competition_id == "123"
    assert observation.scope_type == "player"
    assert observation.dimension == "player.minutes_per_match"
    assert observation.season_order == 2
    assert observation.provenance.certified is True


def test_synthetic_player_and_mercato_rows_are_blocked():
    player = canonical_row(
        source="synthetic_test",
        payload={**canonical_row()["payload"], "synthetic_test": True},
    )
    mercato = canonical_row(
        event_id_text="KTE-MKT-2025-26-positive_recruitment",
        source="synthetic_test",
        payload={
            "synthetic_test": True,
            "training_authorized": False,
            "odds_included": False,
            "season": "2025/26",
            "competition": {"id": 123, "competition_type": "league"},
        },
    )
    report = adapt_raw_events([player, mercato], DECISION)
    assert report.accepted_observations == 0
    assert [x.reason for x in report.rejected] == [
        "synthetic_event_forbidden", "synthetic_event_forbidden"
    ]


def test_uncertified_and_late_evidence_are_rejected():
    uncertified = canonical_row()
    uncertified["payload"]["kte_observations"][0]["provenance"]["certified"] = False
    late = canonical_row(event_id_text="late-002")
    late["payload"]["kte_observations"][0]["provenance"]["available_at"] = "2026-12-17T00:00:00Z"
    report = adapt_raw_events([uncertified, late], DECISION, certification_validator=fixture_certification_validator)
    assert report.accepted_observations == 0
    assert [x.reason for x in report.rejected] == [
        "uncertified_provenance", "evidence_not_available_at_decision_time"
    ]


def test_friendly_cup_and_odds_dimensions_are_rejected():
    friendly = canonical_row()
    friendly["payload"]["competition"]["competition_type"] = "friendly"
    cup = canonical_row(event_id_text="cup-003")
    cup["payload"]["competition"]["competition_type"] = "cup"
    odds = canonical_row(event_id_text="odds-004")
    odds["payload"]["kte_observations"][0]["dimension"] = "match.odds_over_under"
    report = adapt_raw_events([friendly, cup, odds], DECISION)
    assert report.accepted_observations == 0
    assert [x.reason for x in report.rejected] == [
        "non_league_event_forbidden",
        "non_league_event_forbidden",
        "odds_dimension_forbidden",
    ]


def test_missing_normalized_observations_and_competition_mismatch_are_rejected():
    missing = canonical_row(event_id_text="missing-005")
    missing["payload"].pop("kte_observations")
    mismatch = canonical_row(event_id_text="mismatch-006")
    mismatch["payload"]["competition"]["id"] = 999
    report = adapt_raw_events([missing, mismatch], DECISION)
    assert [x.reason for x in report.rejected] == [
        "normalized_kte_observations_missing", "competition_id_mismatch"
    ]


def test_duplicate_observation_ids_are_rejected():
    first = canonical_row()
    second = canonical_row(event_id_text="fixture-002")
    second["payload"]["kte_observations"][0]["observation_id"] = "fixture-001:player-minutes"
    report = adapt_raw_events([first, second], DECISION, certification_validator=fixture_certification_validator)
    assert report.accepted_observations == 1
    assert report.rejected[0].reason == "duplicate_observation_id"


class FakeCursor:
    description = [
        ("raw_event_id",), ("run_id",), ("league_id",), ("archived_at",),
        ("source",), ("event_id_type",), ("event_id_text",), ("payload",),
    ]

    def __init__(self, connection):
        self.connection = connection

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False

    def execute(self, sql, params):
        self.connection.query = sql
        self.connection.params = params

    def fetchall(self):
        return [tuple(canonical_row().get(key) for key in (
            "raw_event_id", "run_id", "league_id", "archived_at",
            "source", "event_id_type", "event_id_text", "payload",
        ))]


class FakeConnection:
    def cursor(self):
        return FakeCursor(self)


def test_neon_reader_is_read_only_and_scoped_to_explicit_runs():
    connection = FakeConnection()
    report = read_neon_raw_events(connection, [77], DECISION, certification_validator=fixture_certification_validator)
    assert report.accepted_observations == 1
    # Reader uses a SELECT only and binds the run IDs, never interpolates them.
    assert "SELECT raw_event_id" in connection.query
    assert "WHERE run_id = ANY(%s)" in connection.query
    assert connection.params == ([77],)


def test_reader_requires_unique_positive_run_ids():
    connection = FakeConnection()
    for ids in ([], [0], [-1], [77, 77]):
        try:
            read_neon_raw_events(connection, ids, DECISION)
        except ValueError:
            pass
        else:
            raise AssertionError(f"expected invalid run IDs to fail: {ids}")


def test_missing_independent_certification_reference_is_rejected():
    row = canonical_row()
    row["payload"]["kte_observations"][0]["provenance"].pop("certification_ref")
    report = adapt_raw_events([row], DECISION)
    assert report.accepted_observations == 0
    assert report.rejected[0].reason == "certification_reference_missing"


def test_provenance_source_must_match_raw_event_source():
    row = canonical_row()
    row["payload"]["kte_observations"][0]["provenance"]["source"] = "another_provider"
    report = adapt_raw_events([row], DECISION, certification_validator=lambda reference, provenance: True)
    assert report.accepted_observations == 0
    assert report.rejected[0].reason == "provenance_source_mismatch"


def test_declared_certification_is_not_trusted_without_independent_validator():
    report = adapt_raw_events([canonical_row()], DECISION)
    assert report.accepted_observations == 0
    assert report.rejected[0].reason == "independent_certification_validator_required"


def test_independent_validator_can_reject_a_forged_reference():
    row = canonical_row()
    row["payload"]["kte_observations"][0]["provenance"]["certification_ref"] = "invented-reference"
    report = adapt_raw_events(
        [row], DECISION, certification_validator=fixture_certification_validator
    )
    assert report.accepted_observations == 0
    assert report.rejected[0].reason == "certification_reference_not_verified"
