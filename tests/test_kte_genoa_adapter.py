import unittest

from kte.genoa_adapter import (GenoaAdapterError, build_genoa_2023_24_rows, build_verified_kickoff_map)


class GenoaAdapterTests(unittest.TestCase):
    def fixture_data(self):
        matches, lineups, players, kickoff = [], [], [], {}
        for i in range(38):
            date = f"2023-08-{19 + i:02d}" if i < 12 else f"2023-09-{(i - 11):02d}"
            home = "Genoa" if i % 2 == 0 else f"Opponent {i}"
            away = f"Opponent {i}" if i % 2 == 0 else "Genoa"
            event_id = str(9000 + i)
            matches.append({"date": date, "home_team": home, "away_team": away,
                            "home_goals": 1, "away_goals": 0})
            lineups.append({
                "event_id": event_id, "date": date, "home_team": home, "away_team": away,
                "home_team_id": "59" if home == "Genoa" else str(100 + i),
                "away_team_id": "59" if away == "Genoa" else str(100 + i),
                "payload": {"lineups": {
                    "home": {"formation": "3-5-2"} if home == "Genoa" else {},
                    "away": {"formation": "3-5-2"} if away == "Genoa" else {},
                }},
            })
            players.append({"event_id": event_id, "team_id": "59", "player_id": str(i + 1),
                            "minutes": "90", "passes_completed": "35"})
            kickoff[event_id] = f"{date}T15:00:00Z"
        return matches, lineups, players, kickoff

    def test_joins_all_38_fixtures_and_preserves_player_evidence(self):
        matches, lineups, players, kickoff = self.fixture_data()
        rows = build_genoa_2023_24_rows(matches, lineups, players, kickoff)
        self.assertEqual(len(rows), 38)
        self.assertEqual(rows[0]["kpe_player_match_row_count"], 1)
        self.assertEqual(rows[0]["formation"], "3-5-2")
        self.assertFalse(rows[0]["kpe_publication_verified_before_cutoff"])
        self.assertEqual(rows[0]["kpe_metrics"], {})

    def test_published_local_schedule_maps_to_utc_with_dst(self):
        matches, lineups, players, _ = self.fixture_data()
        schedule = [
            {"date": row["date"], "home_team": row["home_team"], "away_team": row["away_team"],
             "local_time": "20:45", "timezone": "Europe/Rome"}
            for row in lineups
        ]
        kickoff = build_verified_kickoff_map(lineups, schedule)
        self.assertEqual(len(kickoff), 38)
        self.assertEqual(kickoff["9000"], "2023-08-19T18:45:00Z")
        self.assertEqual(kickoff["9012"], "2023-09-01T18:45:00Z")

    def test_missing_kickoff_is_rejected_not_fabricated(self):
        matches, lineups, players, kickoff = self.fixture_data()
        kickoff.pop("9000")
        with self.assertRaisesRegex(GenoaAdapterError, "missing_verified_kickoff_utc"):
            build_genoa_2023_24_rows(matches, lineups, players, kickoff)

    def test_ambiguous_fixture_identity_is_rejected(self):
        matches, lineups, players, kickoff = self.fixture_data()
        lineups[1] = dict(lineups[0])
        with self.assertRaisesRegex(GenoaAdapterError, "fixture_identity_not_unique"):
            build_genoa_2023_24_rows(matches, lineups, players, kickoff)

    def test_preserves_starters_substitutes_and_source_position_codes(self):
        matches, lineups, players, kickoff = self.fixture_data()
        lineups[0]["payload"]["lineups"]["home"]["players"] = [
            {"id": 7, "name": "Starter A", "position": "D", "jersey_number": 4, "captain": True}
        ]
        lineups[0]["payload"]["lineups"]["home"]["substitutes"] = [
            {"id": 8, "name": "Sub B", "position": "M", "jersey_number": 8, "captain": False}
        ]
        players.extend([
            {"event_id": "9000", "team_id": "59", "player_id": "7", "minutes_played": 90},
            {"event_id": "9000", "team_id": "59", "player_id": "8", "minutes_played": 20},
        ])
        rows = build_genoa_2023_24_rows(matches, lineups, players, kickoff)
        evidence = rows[0]["lineup_players"]
        self.assertEqual([x["lineup_status"] for x in evidence], ["starter", "substitute"])
        self.assertEqual(evidence[0]["source_position_code"], "D")
        self.assertTrue(evidence[0]["captain"])
        self.assertEqual(rows[0]["lineup_starters_count"], 1)
        self.assertEqual(rows[0]["lineup_substitutes_count"], 1)


if __name__ == "__main__":
    unittest.main()
