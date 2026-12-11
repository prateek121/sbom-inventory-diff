"""Keep the synthetic negative result runnable without external dependencies."""

import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from research import vex_review_experiment as experiment


class ResearchExperimentTests(unittest.TestCase):
    def test_inventory_limitations_and_recorded_result(self):
        result = experiment.run()
        recorded = json.loads((Path(__file__).parent / "research" /
                               "2026-12-11-results.json").read_text())
        self.assertEqual(result["metrics"]["inventory"],
                         {"missed_reviews": 5, "unnecessary_reviews": 1})
        self.assertEqual(len(result["cases"]), 9)
        self.assertEqual(sum(r["review_required_by_fixture"] for r in result["cases"]), 6)
        for actual, saved in zip(result["cases"], recorded["cases"]):
            self.assertEqual(actual, {key: saved[key] for key in actual})
        # No checker is installed or executed by this test. The upstream
        # comparison in the dated report was run separately on Linux offline.
        self.assertNotIn("triageguard", result["metrics"])

    def test_cli_repeatable_from_another_directory(self):
        script = Path(experiment.__file__).resolve()
        with tempfile.TemporaryDirectory() as cwd:
            command = [sys.executable, "-B", str(script)]
            first = subprocess.run(command, cwd=cwd, capture_output=True, timeout=30)
            second = subprocess.run(command, cwd=cwd, capture_output=True, timeout=30)
        self.assertEqual(first.returncode, 0, first.stderr)
        self.assertEqual(first.stdout, second.stdout)
        self.assertEqual(first.stderr, b"")

    def test_fixture_rejects_unknown_case(self):
        with tempfile.TemporaryDirectory() as directory:
            with self.assertRaises(ValueError):
                experiment.fixture(Path(directory), "typo")
            self.assertEqual(list(Path(directory).iterdir()), [])

    def test_input_mutation_is_not_accepted(self):
        original = experiment.invoke

        def mutating_checker(command, allowed_codes):
            result = original(command, allowed_codes)
            Path(command[-1]).write_text("{}")
            return result

        with patch.object(experiment, "invoke", side_effect=mutating_checker):
            with self.assertRaisesRegex(AssertionError, "modified"):
                experiment.run()


if __name__ == "__main__":
    unittest.main()
