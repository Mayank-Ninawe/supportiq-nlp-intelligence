
import unittest

from app.services.extraction_service import extract_information


class RefundRequestContextTests(unittest.TestCase):

    def codes(self, text):
        result = extract_information(text)
        return {
            item["signal_code"]
            for item in result["signals"]
        }

    def test_policy_question_example_938(self):
        text = (
            "can you help me check in which cases "
            "can I request a refund?"
        )
        self.assertNotIn("REFUND_REQUESTED", self.codes(text))

    def test_policy_question_example_1789(self):
        text = (
            "help me to check in what cases "
            "can i request a refund"
        )
        self.assertNotIn("REFUND_REQUESTED", self.codes(text))

    def test_simple_eligibility_question(self):
        self.assertNotIn(
            "REFUND_REQUESTED",
            self.codes("Can I request a refund?")
        )

    def test_conditions_question(self):
        self.assertNotIn(
            "REFUND_REQUESTED",
            self.codes("Under what conditions can I request a refund?")
        )

    def test_explicit_want_refund_is_preserved(self):
        self.assertIn(
            "REFUND_REQUESTED",
            self.codes("I want a refund for my order.")
        )

    def test_explicit_need_refund_is_preserved(self):
        self.assertIn(
            "REFUND_REQUESTED",
            self.codes("I need a refund for this order.")
        )

    def test_polite_refund_request_is_preserved(self):
        self.assertIn(
            "REFUND_REQUESTED",
            self.codes("I would like to request a refund for a damaged item.")
        )

    def test_issue_refund_request_is_preserved(self):
        self.assertIn(
            "REFUND_REQUESTED",
            self.codes("Please issue a refund for my order.")
        )

    def test_request_to_agent_is_preserved(self):
        self.assertIn(
            "REFUND_REQUESTED",
            self.codes("Can you please issue a refund for me?")
        )

    def test_explicit_want_survives_adjacent_policy_question(self):
        self.assertIn(
            "REFUND_REQUESTED",
            self.codes("I want a refund, can I request a refund?")
        )


if __name__ == "__main__":
    unittest.main()
