import importlib.util
import pathlib
import unittest

SCRIPT = pathlib.Path(__file__).resolve().parents[1] / "scripts" / "audit_bzzoiro_serie_a_mercato_2023_24.py"
SPEC = importlib.util.spec_from_file_location("bzzoiro_audit", SCRIPT)
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)


class IdentifierNormalizationTests(unittest.TestCase):
    def test_integer_like_csv_ids(self):
        self.assertEqual(MODULE.normalize_identifier("850.0"), "850")
        self.assertEqual(MODULE.normalize_identifier("63.000"), "63")
        self.assertEqual(MODULE.normalize_identifier(850.0), "850")

    def test_preserves_non_integer_identifiers(self):
        self.assertEqual(MODULE.normalize_identifier("player-850"), "player-850")
        self.assertEqual(MODULE.normalize_identifier("850.5"), "850.5")
        self.assertEqual(MODULE.normalize_identifier(""), "")

    def test_transfer_player_id_comparison_uses_normalized_values(self):
        self.assertEqual(
            {MODULE.normalize_identifier("850.0")},
            {MODULE.normalize_identifier("850")}
        )


if __name__ == "__main__":
    unittest.main()

# Dedicated offline preflight coverage; intentionally makes no network requests.
