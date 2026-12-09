import tempfile
import unittest
from pathlib import Path
from src.app import (
    init_db, register_lot, get_lot, record_storage, create_trial,
    trial_block_reason, set_lot_status, respond, ConversationState,
    storage_history, SeedBankError
)


class SeedBankPhaseITests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.db = Path(self.tmp.name) / "test.db"
        init_db(self.db)
        register_lot("LOT-001", "Wheat", "ACC-001", "2026-12-01",
                     100, 2, 5, 30, db_path=self.db)

    def tearDown(self):
        self.tmp.cleanup()

    # Five project scenarios
    def test_01_register_and_check_accession(self):
        lot = get_lot("LOT-001", self.db)
        self.assertEqual(lot["accession_no"], "ACC-001")
        answer = respond("check lot LOT-001", ConversationState(), self.db)
        self.assertIn("Wheat", answer)

    def test_02_in_range_storage_is_saved(self):
        result = record_storage("LOT-001", 3, 25, db_path=self.db)
        self.assertTrue(result["within_limits"])
        self.assertEqual(len(storage_history("LOT-001", self.db)), 1)

    def test_03_storage_excursion_compromises_lot(self):
        result = record_storage("LOT-001", 8, 25, db_path=self.db)
        self.assertFalse(result["within_limits"])
        self.assertEqual(get_lot("LOT-001", self.db)["status"], "COMPROMISED")

    def test_04_active_lot_trial_can_be_planned(self):
        result = create_trial("LOT-001", "2026-12-10", "Germination", 50,
                              db_path=self.db)
        self.assertEqual(result["status"], "SUCCESS")

    def test_05_superseded_lot_trial_is_blocked(self):
        set_lot_status("LOT-001", "SUPERSEDED", self.db)
        with self.assertRaisesRegex(SeedBankError, "SUPERSEDED"):
            create_trial("LOT-001", "2026-12-10", "Germination", 50,
                         db_path=self.db)

    # Negative / edge cases
    def test_06_invalid_humidity_is_rejected_without_crash(self):
        with self.assertRaisesRegex(SeedBankError, "between 0 and 100"):
            record_storage("LOT-001", 3, 130, db_path=self.db)
        self.assertEqual(len(storage_history("LOT-001", self.db)), 0)

    def test_07_unknown_lot_trial_is_not_created(self):
        with self.assertRaisesRegex(SeedBankError, "not found"):
            create_trial("LOT-404", "2026-12-10", "Germination", 50,
                         db_path=self.db)

    def test_08_multi_turn_context_retains_lot_id(self):
        state = ConversationState()
        first = respond("check lot LOT-001", state, self.db)
        second = respond("show its storage history", state, self.db)
        self.assertIn("LOT-001", first)
        self.assertIn("LOT-001", second)
        self.assertIn("No storage readings", second)

    def test_09_missing_lot_clarification(self):
        answer = respond("show storage history", ConversationState(), self.db)
        self.assertIn("Which lot", answer)

    def test_10_unknown_request_recovers_gracefully(self):
        answer = respond("make it bloom tomorrow", ConversationState(), self.db)
        self.assertIn("couldn't identify", answer)
        self.assertIn("No data was changed", answer)


if __name__ == "__main__":
    unittest.main()
