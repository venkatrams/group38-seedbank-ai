import unittest

from src.database import connect, initialize
from src.contracts import Intent
from src.tools import execute


class BackendTests(unittest.TestCase):

    def setUp(self):
        self.db = connect(":memory:")
        initialize(self.db)

        result = self.run_operation(
            "register",
            lot_id="LOT-001",
            accession_id="ACC-001",
            species="Wheat",
            quantity=500,
        )

        self.assertEqual(result.status, "success")

    def tearDown(self):
        self.db.close()

    def run_operation(self, name, **slots):
        return execute(self.db, Intent(name, slots))

    def quantity(self):
        return self.db.execute(
            "SELECT quantity FROM seed_lots WHERE lot_id='LOT-001'"
        ).fetchone()[0]

    def trial_count(self):
        return self.db.execute(
            "SELECT COUNT(*) FROM viability_trials"
        ).fetchone()[0]

    def lot_status(self):
        return self.db.execute(
            "SELECT status FROM seed_lots WHERE lot_id='LOT-001'"
        ).fetchone()[0]

    def test_01_register_and_retrieve(self):
        result = self.run_operation(
            "get_lot", lot_id="LOT-001"
        )
        self.assertEqual(result.status, "success")
        self.assertEqual(result.data["lot"]["quantity"], 500)

    def test_02_duplicate_registration(self):
        result = self.run_operation(
            "register",
            lot_id="LOT-001",
            accession_id="ACC-002",
            species="Rice",
            quantity=100,
        )
        self.assertEqual(result.status, "failed")
        self.assertEqual(self.quantity(), 500)

    def test_03_valid_storage(self):
        result = self.run_operation(
            "record_storage",
            lot_id="LOT-001",
            temperature=3,
            humidity=25,
        )
        self.assertEqual(result.status, "success")
        self.assertTrue(result.data["within_limits"])
        self.assertEqual(self.lot_status(), "ACTIVE")

    def test_04_storage_history(self):
        self.run_operation(
            "record_storage",
            lot_id="LOT-001",
            temperature=3,
            humidity=25,
        )
        result = self.run_operation(
            "storage_history", lot_id="LOT-001"
        )
        self.assertEqual(result.status, "success")
        self.assertEqual(len(result.data["readings"]), 1)

    def test_05_storage_excursion(self):
        result = self.run_operation(
            "record_storage",
            lot_id="LOT-001",
            temperature=12,
            humidity=60,
        )
        self.assertEqual(result.status, "success")
        self.assertFalse(result.data["within_limits"])
        self.assertEqual(self.lot_status(), "COMPROMISED")

    def test_06_compromised_trial_blocked(self):
        self.run_operation(
            "record_storage",
            lot_id="LOT-001",
            temperature=12,
            humidity=60,
        )
        result = self.run_operation(
            "start_trial",
            lot_id="LOT-001",
            sample_size=100,
        )
        self.assertEqual(result.status, "failed")
        self.assertEqual(self.trial_count(), 0)
        self.assertEqual(self.quantity(), 500)

    def test_07_superseded_trial_blocked(self):
        self.run_operation(
            "update_status",
            lot_id="LOT-001",
            status="SUPERSEDED",
        )
        result = self.run_operation(
            "start_trial",
            lot_id="LOT-001",
            sample_size=100,
        )
        self.assertEqual(result.status, "failed")
        self.assertEqual(self.trial_count(), 0)
        self.assertEqual(self.quantity(), 500)

    def test_08_valid_trial_reserves_inventory(self):
        result = self.run_operation(
            "start_trial",
            lot_id="LOT-001",
            sample_size=100,
        )
        self.assertEqual(result.status, "success")
        self.assertEqual(self.quantity(), 400)
        self.assertEqual(self.trial_count(), 1)

    def test_09_insufficient_inventory(self):
        result = self.run_operation(
            "start_trial",
            lot_id="LOT-001",
            sample_size=600,
        )
        self.assertEqual(result.status, "failed")
        self.assertEqual(self.quantity(), 500)
        self.assertEqual(self.trial_count(), 0)

    def test_10_invalid_humidity(self):
        result = self.run_operation(
            "record_storage",
            lot_id="LOT-001",
            temperature=3,
            humidity=150,
        )
        self.assertEqual(result.status, "failed")

        count = self.db.execute(
            "SELECT COUNT(*) FROM storage_history"
        ).fetchone()[0]

        self.assertEqual(count, 0)

    def test_11_unknown_lot(self):
        result = self.run_operation(
            "get_lot", lot_id="LOT-999"
        )
        self.assertEqual(result.status, "failed")

    def test_12_fractional_sample_rejected(self):
        result = self.run_operation(
            "start_trial",
            lot_id="LOT-001",
            sample_size=10.5,
        )
        self.assertEqual(result.status, "failed")
        self.assertEqual(self.quantity(), 500)
        self.assertEqual(self.trial_count(), 0)

    def test_13_unsafe_reactivation_blocked(self):
        self.run_operation(
            "update_status",
            lot_id="LOT-001",
            status="COMPROMISED",
        )
        result = self.run_operation(
            "update_status",
            lot_id="LOT-001",
            status="ACTIVE",
        )
        self.assertEqual(result.status, "failed")
        self.assertEqual(self.lot_status(), "COMPROMISED")

    def test_14_atomic_transaction_rollback(self):
        self.db.execute("""
            CREATE TRIGGER reject_trial
            BEFORE INSERT ON viability_trials
            BEGIN
                SELECT RAISE(ABORT, 'Forced test failure');
            END;
        """)
        self.db.commit()

        result = self.run_operation(
            "start_trial",
            lot_id="LOT-001",
            sample_size=100,
        )

        self.assertEqual(result.status, "failed")
        self.assertEqual(self.quantity(), 500)
        self.assertEqual(self.trial_count(), 0)

    def test_15_invalid_registration_quantity(self):
        result = self.run_operation(
            "register",
            lot_id="LOT-002",
            accession_id="ACC-002",
            species="Rice",
            quantity=-100,
        )
        self.assertEqual(result.status, "failed")

        count = self.db.execute(
            "SELECT COUNT(*) FROM seed_lots"
        ).fetchone()[0]

        self.assertEqual(count, 1)


if __name__ == "__main__":
    unittest.main()