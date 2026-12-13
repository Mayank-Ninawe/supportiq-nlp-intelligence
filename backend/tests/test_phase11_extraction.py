import unittest

from fastapi.testclient import TestClient

from app.main import app
from app.services.extraction_service import extract_information


class TestPhase11Extraction(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.client = TestClient(app)

    def test_business_objects_are_canonical_and_keep_exact_spans(self):
        text = "My credit card payment and bank account transaction need help."
        result = extract_information(text)
        pairs = [
            (item["canonical_value"], text[item["start"] : item["end"]])
            for item in result["business_objects"]
        ]
        self.assertIn(("PAYMENT_CARD", "credit card"), pairs)
        self.assertIn(("PAYMENT", "payment"), pairs)
        self.assertIn(("BANK_ACCOUNT", "bank account"), pairs)
        self.assertIn(("TRANSACTION", "transaction"), pairs)

    def test_labelled_ids_are_extracted_with_value_only_offsets(self):
        text = "Order ID: ORD-8821, transaction ref TXN_7733 and invoice #INV-22."
        result = extract_information(text)
        by_type = {
            item["slot_type"]: item
            for item in result["slots"]
            if item["slot_type"] in {"ORDER_ID", "TRANSACTION_ID", "INVOICE_ID"}
        }
        self.assertEqual(by_type["ORDER_ID"]["text"], "ORD-8821")
        self.assertEqual(text[by_type["ORDER_ID"]["start"] : by_type["ORDER_ID"]["end"]], "ORD-8821")
        self.assertEqual(by_type["TRANSACTION_ID"]["normalized_value"], "TXN_7733")
        self.assertEqual(by_type["INVOICE_ID"]["text"], "INV-22")

    def test_amount_prefix_and_suffix_normalize_to_currency_and_two_decimals(self):
        text = "Refund INR 1,250.5 and charge $24."
        amounts = [item for item in extract_information(text)["slots"] if item["slot_type"] == "AMOUNT"]
        self.assertEqual([item["normalized_value"] for item in amounts], ["INR 1250.50", "USD 24.00"])
        for item in amounts:
            self.assertEqual(text[item["start"] : item["end"]], item["text"])

    def test_rupees_abbreviation_with_period_is_supported(self):
        text = "Please refund Rs. 250."
        amounts = [item for item in extract_information(text)["slots"] if item["slot_type"] == "AMOUNT"]
        self.assertEqual(len(amounts), 1)
        self.assertEqual(amounts[0]["normalized_value"], "INR 250.00")

    def test_explicit_dates_normalize_and_invalid_dates_are_ignored(self):
        text = "Please resolve by 13/12/2026 or 2026-12-14, but not 31/02/2026."
        dates = [item for item in extract_information(text)["slots"] if item["slot_type"] == "DATE"]
        self.assertEqual([item["normalized_value"] for item in dates], ["2026-12-13", "2026-12-14"])

    def test_month_name_dates_are_supported(self):
        text = "Invoice raised on 13 Dec 2026 and due January 15, 2027."
        dates = [item["normalized_value"] for item in extract_information(text)["slots"] if item["slot_type"] == "DATE"]
        self.assertEqual(dates, ["2026-12-13", "2027-01-15"])

    def test_signal_detection_returns_evidence_without_priority_or_polarity(self):
        text = "I was charged twice and my refund is still pending; delivery is delayed."
        signals = extract_information(text)["signals"]
        codes = {item["signal_code"] for item in signals}
        self.assertTrue({"DUPLICATE_CHARGE", "REFUND_PENDING", "DELIVERY_DELAY"}.issubset(codes))
        self.assertTrue(all("priority" not in item and "polarity" not in item for item in signals))

    def test_sensitive_long_digit_sequences_are_not_extracted_as_ids(self):
        text = "Order ID 1234567890123456 and card 4111111111111111."
        slots = extract_information(text)["slots"]
        self.assertFalse(any(item["slot_type"] == "ORDER_ID" for item in slots))

    def test_text_offsets_are_preserved_for_unicode_input(self):
        text = "🙂 Pay ₹250 for order ID ORD-44"
        result = extract_information(text)
        amount = next(item for item in result["slots"] if item["slot_type"] == "AMOUNT")
        order = next(item for item in result["slots"] if item["slot_type"] == "ORDER_ID")
        self.assertEqual(text[amount["start"] : amount["end"]], "₹250")
        self.assertEqual(text[order["start"] : order["end"]], "ORD-44")
        self.assertEqual(result["counts"]["structured_slots"], 2)

    def test_all_returned_spans_select_the_exact_original_substring(self):
        text = "🙂 My order ID ORD-992 and payment of Rs. 1,200 are pending; refund requested."
        result = extract_information(text)
        for item in result["business_objects"]:
            self.assertEqual(text[item["start"] : item["end"]], item["matched_text"])
        for item in result["slots"]:
            self.assertEqual(text[item["start"] : item["end"]], item["text"])
        for item in result["signals"]:
            self.assertEqual(text[item["start"] : item["end"]], item["matched_text"])

    def test_separated_long_numeric_card_like_identifier_is_not_extracted(self):
        text = "Order ID 4111-1111-1111-1111"
        slots = extract_information(text)["slots"]
        self.assertFalse(any(item["slot_type"] == "ORDER_ID" for item in slots))

    def test_no_unlabelled_random_identifiers_are_extracted(self):
        text = "Please check ABC-123 and 999999 but I did not provide an order ID."
        result = extract_information(text)
        self.assertFalse(
            any(item["slot_type"] in {"ORDER_ID", "TRANSACTION_ID", "INVOICE_ID"} for item in result["slots"])
        )

    def test_empty_or_whitespace_request_is_rejected_by_api(self):
        response = self.client.post("/api/v1/extract", json={"text": "   "})
        self.assertEqual(response.status_code, 422)
        payload = response.json()
        self.assertEqual(payload["error"]["code"], "VALIDATION_ERROR")
        self.assertNotIn("   ", str(payload))

    def test_extraction_endpoint_returns_request_id_and_scope(self):
        response = self.client.post(
            "/api/v1/extract",
            json={"text": "Order ID: ORD-7788. I was charged twice and need a refund."},
        )
        self.assertEqual(response.status_code, 200)
        payload = response.json()
        self.assertEqual(payload["status"], "success")
        self.assertTrue(payload["request_id"])
        self.assertEqual(response.headers.get("X-Request-ID"), payload["request_id"])
        self.assertEqual(payload["result_scope"], "information_extraction_only")
        self.assertEqual(payload["slots"][0]["normalized_value"], "ORD-7788")
        codes = {item["signal_code"] for item in payload["signals"]}
        self.assertTrue({"DUPLICATE_CHARGE", "REFUND_REQUESTED"}.issubset(codes))

    def test_extraction_endpoint_forbids_unknown_request_fields(self):
        response = self.client.post("/api/v1/extract", json={"text": "track my order", "priority": "P1"})
        self.assertEqual(response.status_code, 422)
        self.assertEqual(response.json()["error"]["code"], "VALIDATION_ERROR")

    def test_existing_analyze_endpoint_is_not_replaced_by_extraction(self):
        schema = app.openapi()
        self.assertIn("/api/v1/analyze", schema["paths"])
        self.assertIn("/api/v1/extract", schema["paths"])


if __name__ == "__main__":
    unittest.main()
