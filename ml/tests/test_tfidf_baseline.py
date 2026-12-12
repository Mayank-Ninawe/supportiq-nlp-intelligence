
import sys
import unittest

from pathlib import Path

SCRIPT_DIRECTORY = (
    Path(__file__).resolve().parents[1] / "scripts"
)

sys.path.insert(0, str(SCRIPT_DIRECTORY))

from train_tfidf_baseline import (
    build_pipeline,
    normalize_instruction_for_overlap,
    validate_no_cross_split_duplicates,
)


class TestTfidfBaseline(unittest.TestCase):

    def test_normalization_handles_case_and_whitespace(self):
        first = "  TRACK   ORDER "
        second = "track order"

        self.assertEqual(
            normalize_instruction_for_overlap(first),
            normalize_instruction_for_overlap(second),
        )

    def test_normalization_preserves_punctuation(self):
        first = "don't cancel"
        second = "dont cancel"

        self.assertNotEqual(
            normalize_instruction_for_overlap(first),
            normalize_instruction_for_overlap(second),
        )

    def test_cross_split_exact_duplicate_is_rejected(self):
        splits = {
            "train": ["track my order"],
            "validation": ["TRACK   MY ORDER"],
            "test": ["check payment"],
        }

        with self.assertRaises(ValueError):
            validate_no_cross_split_duplicates(splits)

    def test_non_overlapping_splits_pass(self):
        splits = {
            "train": ["track my order", "cancel my order"],
            "validation": ["check my refund"],
            "test": ["update shipping address"],
        }

        validate_no_cross_split_duplicates(splits)

    def test_pipeline_fits_and_predicts(self):
        texts = [
            "track my order",
            "where is my package",
            "cancel my order",
            "please cancel this order",
            "check my delivery",
            "delivery is late",
        ]

        labels = [
            "track_order",
            "track_order",
            "cancel_order",
            "cancel_order",
            "delivery_issue",
            "delivery_issue",
        ]

        pipeline = build_pipeline(
            C=1.0,
            ngram_range=(1, 2),
            max_features=5000,
            max_iter=500,
            seed=42,
        )

        pipeline.fit(texts, labels)

        predictions = pipeline.predict([
            "track my package",
            "cancel this order",
        ])

        self.assertEqual(len(predictions), 2)

        self.assertEqual(
            set(pipeline.classes_),
            {"track_order", "cancel_order", "delivery_issue"},
        )


if __name__ == "__main__":
    unittest.main()
