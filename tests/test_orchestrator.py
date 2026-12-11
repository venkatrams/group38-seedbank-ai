import unittest
from unittest.mock import patch

from src.contracts import Intent, State, Result
from src.orchestrator import respond


class TestOrchestrator(unittest.TestCase):

    @patch("src.orchestrator.execute")
    @patch("src.orchestrator.parse")
    def test_successful_request(self, mock_parse, mock_execute):

        state = State()

        mock_parse.return_value = Intent(
            "get_lot", {"lot_id": "LOT-001"}
        )

        mock_execute.return_value = Result(
            "success", "Lot found."
        )

        response = respond("Show LOT-001", state, None)

        self.assertEqual(response, "Lot found.")
        self.assertEqual(state.lot_id, "LOT-001")
        mock_execute.assert_called_once()

    @patch("src.orchestrator.execute")
    @patch("src.orchestrator.parse")
    def test_missing_slot(self, mock_parse, mock_execute):

        state = State()

        mock_parse.return_value = Intent(
            "start_trial", {"lot_id": "LOT-001"}
        )

        response = respond("Start trial for LOT-001", state, None)

        self.assertEqual(response, "Please provide: sample_size")
        self.assertIsNotNone(state.pending)
        mock_execute.assert_not_called()

    @patch("src.orchestrator.execute")
    @patch("src.orchestrator.parse")
    def test_context_reuse(self, mock_parse, mock_execute):

        state = State(lot_id="LOT-001")

        mock_parse.return_value = Intent("storage_history")

        mock_execute.return_value = Result(
            "success", "Storage history retrieved."
        )

        response = respond("Show its storage history", state, None)

        self.assertEqual(response, "Storage history retrieved.")

        mock_execute.assert_called_once_with(
            None,
            Intent("storage_history", {"lot_id": "LOT-001"})
        )

    @patch("src.orchestrator.execute")
    @patch("src.orchestrator.parse")
    def test_multi_turn(self, mock_parse, mock_execute):
        state = State()

        mock_parse.side_effect = [
            Intent("start_trial", {"lot_id": "LOT-001"}),
            Intent("unknown", {"sample_size": 100})
        ]

        mock_execute.return_value = Result(
            "success", "Trial created."
        )

        first = respond("Start trial for LOT-001", state, None)
        self.assertEqual(first, "Please provide: sample_size")
        mock_execute.assert_not_called()

        second = respond("100 seeds", state, None)
        self.assertEqual(second, "Trial created.")
        self.assertIsNone(state.pending)

        mock_execute.assert_called_once_with(
            None,
            Intent("start_trial", {
                "lot_id": "LOT-001",
                "sample_size": 100
            })
        )

    @patch("src.orchestrator.execute")
    @patch("src.orchestrator.parse")
    def test_backend_failure(self, mock_parse, mock_execute):
        state = State(lot_id="LOT-001")

        mock_parse.return_value = Intent(
            "start_trial",
            {"lot_id": "LOT-002", "sample_size": 100}
        )

        mock_execute.return_value = Result(
            "failed", "Lot is compromised."
        )

        response = respond("Start trial", state, None)

        self.assertEqual(response, "Lot is compromised.")
        self.assertEqual(state.lot_id, "LOT-001")

    @patch("src.orchestrator.execute")
    @patch("src.orchestrator.parse")
    def test_unknown_request(self, mock_parse, mock_execute):
        state = State()
        mock_parse.return_value = Intent("unknown")

        response = respond("Tell me a joke", state, None)

        self.assertEqual(
            response,
            "Sorry, I could not understand your request."
        )
        mock_execute.assert_not_called()

    @patch("src.orchestrator.execute")
    @patch("src.orchestrator.parse")
    def test_exception_handling(self, mock_parse, mock_execute):
        state = State()

        mock_parse.return_value = Intent(
            "get_lot", {"lot_id": "LOT-001"}
        )

        mock_execute.side_effect = RuntimeError(
            "Database unavailable"
        )

        response = respond("Show LOT-001", state, None)

        self.assertEqual(
            response,
            "Unable to process the request. Please try again."
        )
        self.assertIsNone(state.lot_id)

    @patch("src.orchestrator.execute")
    @patch("src.orchestrator.parse")
    def test_new_request_override(self, mock_parse, mock_execute):
        state = State(
            pending=Intent(
                "start_trial", {"lot_id": "LOT-001"}
            )
        )

        mock_parse.return_value = Intent(
            "get_lot", {"lot_id": "LOT-002"}
        )

        mock_execute.return_value = Result(
            "success", "Lot found."
        )

        response = respond("Show LOT-002", state, None)

        self.assertEqual(response, "Lot found.")
        self.assertIsNone(state.pending)
        self.assertEqual(state.lot_id, "LOT-002")

        mock_execute.assert_called_once_with(
            None,
            Intent("get_lot", {"lot_id": "LOT-002"})
        )

    @patch("src.orchestrator.execute")
    @patch("src.orchestrator.parse")
    def test_unrelated_input_safety(self, mock_parse, mock_execute):
        state = State(
            pending=Intent(
                "start_trial", {"lot_id": "LOT-001"}
            )
        )

        mock_parse.return_value = Intent("unknown")

        response = respond("Hello", state, None)

        self.assertEqual(response, "Please provide: sample_size")
        self.assertIsNotNone(state.pending)
        mock_execute.assert_not_called()

if __name__ == "__main__":
    unittest.main()