import unittest
from unittest.mock import patch

from src.contracts import Intent, Result, State
from src.intent import parse
from src.orchestrator import respond


class IntentParsingTests(unittest.TestCase):
    def test_existing_request_phrasings_map_to_contract_intents(self):
        examples = (
            ("check lot LOT-001", "get_lot", {"lot_id": "LOT-001"}),
            ("show its storage history", "storage_history", {}),
            (
                "is LOT-001 eligible for a viability trial?",
                "check_eligibility",
                {"lot_id": "LOT-001"},
            ),
            ("list trials", "list_trials", {}),
            ("help", "help", {}),
            ("register a new lot LOT-002", "register", {"lot_id": "LOT-002"}),
        )
        for text, expected_name, expected_slots in examples:
            with self.subTest(text=text):
                result = parse(text, State())
                self.assertEqual(result.name, expected_name)
                self.assertEqual(result.slots, expected_slots)

    def test_extracts_labeled_and_unit_based_entities(self):
        result = parse(
            "Record storage reading for lot lot_12: temperature 4.5 C, "
            "humidity 30%, notes: sealed container",
            State(),
        )
        self.assertEqual(
            result,
            Intent(
                "record_storage",
                {
                    "lot_id": "LOT_12",
                    "temperature": 4.5,
                    "humidity": 30,
                    "notes": "sealed container",
                },
            ),
        )

    def test_register_extracts_species_accession_and_quantity(self):
        result = parse(
            "Register lot LOT-003, species: durum wheat, accession: ACC-77, "
            "quantity: 125 seeds",
            State(),
        )
        self.assertEqual(
            result,
            Intent(
                "register",
                {
                    "lot_id": "LOT-003",
                    "accession_id": "ACC-77",
                    "species": "durum wheat",
                    "quantity": 125,
                },
            ),
        )

    def test_status_change_extracts_controlled_status(self):
        result = parse("Mark LOT-010 as compromised", State())
        self.assertEqual(
            result,
            Intent(
                "update_status",
                {"lot_id": "LOT-010", "status": "COMPROMISED"},
            ),
        )

    def test_trial_extracts_sample_size_and_uses_recent_lot_context(self):
        result = parse("Plan a germination trial with 50 seeds", State(lot_id="lot-8"))
        self.assertEqual(
            result, Intent("start_trial", {"sample_size": 50, "lot_id": "LOT-8"})
        )

    def test_cli_lot_format_is_extracted_and_dispatched(self):
        self.assertEqual(
            parse("show lot SL001", State()),
            Intent("get_lot", {"lot_id": "SL001"}),
        )
        self.assertEqual(
            parse(
                "register lot SL001 accession ACC-001 "
                "species Oryza sativa quantity 200",
                State(),
            ),
            Intent(
                "register",
                {
                    "lot_id": "SL001",
                    "accession_id": "ACC-001",
                    "species": "Oryza sativa",
                    "quantity": 200,
                },
            ),
        )

    def test_follow_up_can_supply_missing_sample_size(self):
        state = State(
            lot_id="LOT-009",
            pending=Intent("start_trial", {"lot_id": "LOT-009"}),
        )
        self.assertEqual(
            parse("50", state),
            Intent("start_trial", {"lot_id": "LOT-009", "sample_size": 50}),
        )

    def test_follow_up_can_supply_the_only_missing_unlabeled_slot(self):
        state = State(
            pending=Intent(
                "register",
                {
                    "lot_id": "SL001",
                    "accession_id": "ACC-001",
                    "quantity": 200,
                },
            )
        )
        self.assertEqual(
            parse("Oryza sativa", state),
            Intent(
                "register",
                {
                    "lot_id": "SL001",
                    "accession_id": "ACC-001",
                    "species": "Oryza sativa",
                    "quantity": 200,
                },
            ),
        )

    def test_explicit_new_request_does_not_inherit_other_pending_intent(self):
        state = State(
            lot_id="LOT-001",
            pending=Intent("start_trial", {"sample_size": 20}),
        )
        self.assertEqual(
            parse("check lot LOT-002", state),
            Intent("get_lot", {"lot_id": "LOT-002"}),
        )

    def test_unsupported_request_does_not_consume_pending_intent(self):
        state = State(
            lot_id="LOT-001",
            pending=Intent("storage_history", {"lot_id": "LOT-001"}),
        )
        self.assertEqual(
            parse("make it bloom for LOT-002", state), Intent("unknown")
        )
        self.assertEqual(
            parse("trial report for LOT-002", state), Intent("unknown")
        )

    def test_malformed_lot_and_unsupported_or_negated_requests_are_safe(self):
        self.assertEqual(parse("check lot LOT-", State()), Intent("get_lot"))
        self.assertEqual(
            parse("show storage history", State()), Intent("storage_history")
        )
        self.assertEqual(parse("make it bloom tomorrow", State()), Intent("unknown"))
        self.assertEqual(
            parse("do not record storage readings for LOT-001", State()),
            Intent("unknown"),
        )
        self.assertEqual(parse("trial report for LOT-001", State()), Intent("unknown"))

    def test_orchestrator_dispatches_the_parsed_intent(self):
        database = object()
        state = State()
        expected = Result("success", "Lot found.")
        with patch("src.orchestrator.execute", return_value=expected) as execute:
            response = respond("check lot LOT-001", state, database)
        self.assertEqual(response, "Lot found.")
        execute.assert_called_once_with(
            database, Intent("get_lot", {"lot_id": "LOT-001"})
        )


if __name__ == "__main__":
    unittest.main()
