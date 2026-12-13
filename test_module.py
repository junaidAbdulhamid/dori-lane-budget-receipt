import copy
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from module import compare


HERE = Path(__file__).resolve().parent


class ReceiptTests(unittest.TestCase):
    def setUp(self):
        self.fixture = json.loads((HERE / "demo.json").read_text())

    def test_selected_diff(self):
        report = compare(self.fixture)
        self.assertEqual(report["baseline"]["selected"], ["opening-caption"])
        self.assertEqual(report["proposal"]["selected"], ["opening-caption", "labels"])
        self.assertEqual(report["diff"]["newly_selected"], ["labels"])

    def test_held_reason_changes_without_start(self):
        self.assertIn({"id": "typography", "baseline": "start_budget",
                       "proposal": "lane_capacity"}, compare(self.fixture)["diff"]["changed_reasons"])

    def test_high_priority_held(self):
        for view in ("baseline", "proposal"):
            decisions = compare(self.fixture)[view]["decisions"]
            self.assertEqual(decisions["holiday-hours"], "waiting_review")
            self.assertEqual(decisions["display-icons"], "dependency_pending")

    def test_capacity_below_active(self):
        self.fixture["active_lanes"] = 4
        proposal = compare(self.fixture)["proposal"]
        self.assertEqual((proposal["over_capacity"], proposal["available_lanes"]), (1, 0))
        self.assertEqual(proposal["selected"], [])

    def test_reduction(self):
        self.fixture["proposal"]["max_starts"] = 0
        self.assertEqual(compare(self.fixture)["diff"]["no_longer_selected"], ["opening-caption"])

    def test_tie_and_input_order(self):
        first = compare(self.fixture)
        self.fixture["tasks"].reverse()
        self.assertEqual(compare(self.fixture), first)
        for task in self.fixture["tasks"]:
            task["priority"] = 0
        self.assertEqual(compare(self.fixture)["baseline"]["selected"], ["labels"])

    def test_no_mutation(self):
        original = copy.deepcopy(self.fixture)
        compare(self.fixture)
        self.assertEqual(self.fixture, original)

    def test_empty_task_list(self):
        self.fixture["tasks"] = []
        self.assertEqual(compare(self.fixture)["diff"]["changed_reasons"], [])

    def test_duplicate_task_id(self):
        self.fixture["tasks"].append(dict(self.fixture["tasks"][0]))
        with self.assertRaisesRegex(ValueError, "unique"):
            compare(self.fixture)

    def test_noninteger_budget(self):
        for bad in [-1, True, 2.0, "2"]:
            with self.subTest(bad=bad):
                self.fixture["baseline"]["max_lanes"] = bad
                with self.assertRaisesRegex(ValueError, "nonnegative integer"):
                    compare(self.fixture)

    def test_unknown_fields_and_states(self):
        self.fixture["tasks"][0]["state"] = "finished"
        with self.assertRaisesRegex(ValueError, "unsupported state"):
            compare(self.fixture)
        self.fixture["proposal"]["extra"] = 5
        self.fixture["tasks"][0]["state"] = "ready"
        with self.assertRaisesRegex(ValueError, "expected fields"):
            compare(self.fixture)

    def run_cli(self, fixture_path):
        return subprocess.run([sys.executable, "-B", str(HERE / "module.py"), str(fixture_path)],
                              capture_output=True, text=True, check=False)

    def test_cli_matches_receipt(self):
        run = self.run_cli(HERE / "demo.json")
        self.assertEqual(run.returncode, 0)
        self.assertEqual(json.loads(run.stdout), compare(self.fixture))

    def test_cli_bad_json_exit(self):
        with tempfile.TemporaryDirectory() as folder:
            temp = Path(folder) / "bad.json"
            for payload in ["{", '{"tasks":[],"tasks":[]}']:
                temp.write_text(payload)
                run = self.run_cli(temp)
                self.assertEqual(run.returncode, 2)
                self.assertEqual(run.stdout, "")
                self.assertIn("Invalid fixture:", run.stderr)

    def test_cli_missing_file(self):
        with tempfile.TemporaryDirectory() as folder:
            run = self.run_cli(Path(folder) / "missing.json")
            self.assertEqual(run.returncode, 2)
            self.assertEqual(run.stdout, "")
            self.assertNotIn("Traceback", run.stderr)


if __name__ == "__main__":
    unittest.main()
