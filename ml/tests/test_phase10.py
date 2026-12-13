from __future__ import annotations

import sys
import unittest
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
sys.path.insert(0, str(SCRIPTS))

import compare_models
import audit_near_duplicates
import benchmark_inference


class TestPhase10Comparison(unittest.TestCase):
    def test_parse_bool_accepts_csv_boolean_values(self):
        self.assertTrue(compare_models.parse_bool("True", field="correct"))
        self.assertFalse(compare_models.parse_bool("false", field="correct"))

    def test_parse_bool_rejects_unknown_value(self):
        with self.assertRaises(ValueError):
            compare_models.parse_bool("maybe", field="correct")

    def test_metrics_include_all_supplied_labels(self):
        actual = ["a", "a", "b", "b"]
        predicted = ["a", "b", "b", "b"]
        metrics = compare_models.calculate_metrics(actual, predicted, ["a", "b", "c"])
        self.assertEqual(metrics["test_rows"], 4)
        self.assertEqual(metrics["intent_classes"], 3)
        self.assertAlmostEqual(metrics["accuracy"], 0.75)
        self.assertEqual(metrics["per_class"]["c"]["support"], 0)

    def test_bootstrap_is_reproducible(self):
        actual = ["a", "a", "b", "b", "c", "c"]
        tfidf = ["a", "b", "b", "b", "c", "a"]
        distil = ["a", "a", "b", "b", "c", "c"]
        one = compare_models.paired_bootstrap(actual, tfidf, distil, ["a", "b", "c"], 100, 42)
        two = compare_models.paired_bootstrap(actual, tfidf, distil, ["a", "b", "c"], 100, 42)
        self.assertEqual(one, two)


class TestPhase10NearDuplicateAudit(unittest.TestCase):
    def test_normalization_matches_phase7_style(self):
        self.assertEqual(
            audit_near_duplicates.normalize_text("  Hello\tWORLD  "),
            "hello world",
        )

    def test_normalization_preserves_punctuation(self):
        self.assertNotEqual(
            audit_near_duplicates.normalize_text("where is my order?"),
            audit_near_duplicates.normalize_text("where is my order"),
        )

    def test_exact_overlap_finds_only_cross_split_matches(self):
        splits = {
            "train": {"texts": ["same text", "train only"], "labels": ["a", "b"]},
            "validation": {"texts": [" SAME   TEXT ", "validation only"], "labels": ["a", "c"]},
            "test": {"texts": ["test only"], "labels": ["d"]},
        }
        pairs = audit_near_duplicates.exact_overlap_pairs(splits)
        self.assertEqual(len(pairs), 1)
        self.assertTrue(pairs[0]["same_intent"])


class TestPhase10BenchmarkHelpers(unittest.TestCase):
    def test_percentiles_are_ordered(self):
        result = benchmark_inference.percentile_summary([1.0, 2.0, 3.0, 4.0, 5.0])
        self.assertLessEqual(result["p50_ms"], result["p95_ms"])
        self.assertLessEqual(result["p95_ms"], result["p99_ms"])

    def test_empty_percentile_input_rejected(self):
        with self.assertRaises(ValueError):
            benchmark_inference.percentile_summary([])

    def test_artifact_size_for_missing_path_is_zero(self):
        self.assertEqual(benchmark_inference.artifact_size_bytes(Path("missing-phase10-artifact")), 0)


if __name__ == "__main__":
    unittest.main()
