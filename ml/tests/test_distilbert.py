import sys
import unittest
from pathlib import Path

SCRIPT_DIRECTORY = Path(__file__).resolve().parents[1] / "scripts"
sys.path.insert(0, str(SCRIPT_DIRECTORY))

from train_distilbert import calculate_metrics, normalize_for_overlap, validate_no_exact_overlap


class TestDistilBERTUtilities(unittest.TestCase):
    def test_normalization_handles_case_and_whitespace(self):
        self.assertEqual(
            normalize_for_overlap("  TRACK   ORDER "),
            normalize_for_overlap("track order"),
        )

    def test_normalization_preserves_punctuation(self):
        self.assertNotEqual(
            normalize_for_overlap("don't cancel"),
            normalize_for_overlap("dont cancel"),
        )

    def test_exact_overlap_across_splits_is_rejected(self):
        with self.assertRaises(ValueError):
            validate_no_exact_overlap({
                "train": ["track my order"],
                "validation": ["TRACK   MY ORDER"],
                "test": ["check refund"],
            })

    def test_non_overlapping_splits_pass(self):
        validate_no_exact_overlap({
            "train": ["track my order"],
            "validation": ["check my refund"],
            "test": ["change shipping address"],
        })

    def test_macro_metrics_are_calculated(self):
        result = calculate_metrics(
            actual=[0, 0, 1, 1],
            predicted=[0, 1, 1, 1],
            label_ids=[0, 1],
        )
        self.assertAlmostEqual(result["accuracy"], 0.75)
        self.assertIn("macro_f1", result)
        self.assertIn("weighted_f1", result)


if __name__ == "__main__":
    unittest.main()
