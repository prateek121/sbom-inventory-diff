import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


class CommandTests(unittest.TestCase):
    def invoke(self, *files):
        with tempfile.TemporaryDirectory() as temp:
            paths = []
            for index, content in enumerate(files):
                path = Path(temp) / str(index)
                path.write_text(content, encoding="utf-8")
                paths.append(str(path))
            return subprocess.run([sys.executable, str(Path(__file__).with_name("tool.py")),
                                   *paths, *self.flags], capture_output=True, text=True, timeout=10)

    def result(self, code, *files):
        run = self.invoke(*files)
        self.assertEqual(run.returncode, code, run.stderr + run.stdout)
        if code == 2:
            self.assertTrue(run.stderr)
            self.assertFalse(run.stdout)
        else:
            return json.loads(run.stdout)

    flags = []

    def bom(self, *items):
        return json.dumps({"bomFormat": "CycloneDX", "specVersion": "1.5", "components": items})

    def test_version_and_nested_components(self):
        old = {"type": "library", "name": "alpha", "version": "1"}
        new = dict(old, version="2")
        child = {"type": "library", "name": "beta"}
        result = self.result(1, self.bom(old), self.bom(dict(new, components=[child])))
        self.assertEqual([r["name"] for r in result["added"]], ["alpha", "beta"])
        self.assertEqual(result["added"][0]["version"], "2")
        self.assertEqual(result["removed"][0]["version"], "1")

    def test_order_and_duplicates(self):
        a = {"type": "library", "name": "alpha"}
        b = dict(a, name="beta")
        self.result(0, self.bom(a, b, a), self.bom(b, a))

    def release(self, old, new, code=1):
        self.flags = ["--format", "markdown"]
        run = self.invoke(self.bom(*old), self.bom(*new))
        self.assertEqual(run.returncode, code, run.stderr)
        return run.stdout

    def test_release_fixture(self):
        examples = Path(__file__).with_name("examples")
        before = json.loads((examples / "release-before.json").read_text())
        after = json.loads((examples / "release-after.json").read_text())
        report = self.release(before["components"], after["components"])
        for heading in ("Added (1)", "Removed (1)", "Changed (1)"):
            self.assertIn("## " + heading, report)
        self.assertIn("| Component | Previous version | New version |", report)
        self.assertIn("<code>1&#46;0</code> | <code>1&#46;1</code>", report)

    def test_multiple_matches_or_different_ecosystems(self):
        item = {"type": "library", "name": "alpha", "version": "1"}
        report = self.release([item, dict(item, version="2")], [dict(item, version="3")])
        self.assertIn("## Changed (0)", report)
        report = self.release([dict(item, purl="pkg:npm/alpha@1")],
                              [dict(item, version="2", purl="pkg:pypi/alpha@2")])
        self.assertIn("## Changed (0)", report)

    def test_encoded_version_changes(self):
        old = {"type": "library", "name": "alpha", "version": "1+build",
               "purl": "pkg:generic/alpha@1%2Bbuild?channel=stable#lib"}
        for version, encoded in (("2+build", "2%2Bbuild"), ("beta@2", "beta%402"),
                                 ("2%2B", "2%252B"), ("2β", "2%CE%B2")):
            with self.subTest(version=version):
                new = dict(old, version=version, purl=f"pkg:generic/alpha@{encoded}?channel=stable#lib")
                self.assertIn("## Changed (1)", self.release([old], [new]))

    def test_do_not_group_mismatched_or_ambiguous_version_urls(self):
        old = {"type": "library", "name": "alpha", "version": "1",
               "purl": "pkg:generic/alpha@1?channel=stable#lib"}
        for version, encoded, suffix in (
            ("2+build", "2%252Bbuild", "?channel=stable#lib"),
            ("2 build", "2+build", "?channel=stable#lib"),
            ("2%XZ", "2%XZ", "?channel=stable#lib"),
            ("2\ufffd", "2%FF", "?channel=stable#lib"),
            ("2+build", "2%2Bbuild", "?channel=dev#lib"),
            ("2+build", "2%2Bbuild", "?channel=stable#bin"),
        ):
            with self.subTest(encoded=encoded, suffix=suffix):
                new = dict(old, version=version, purl=f"pkg:generic/alpha@{encoded}{suffix}")
                report = self.release([old], [new])
                for heading in ("Added (1)", "Removed (1)", "Changed (0)"):
                    self.assertIn("## " + heading, report)

    def test_hostile_component_stays_on_literal_line(self):
        item = {"type": "library", "name": "bad|\n## Forged\n``` <b>@user</b>\u202e"}
        report = self.release([], [item])
        self.assertNotIn("\n## Forged", report)
        self.assertNotIn("\u202e", report)
        row = next(line for line in report.splitlines() if "Forged" in line)
        self.assertEqual(row.count("|"), 6)
        self.assertIn("&#124;", row)
        self.assertNotIn("<b>", row)
        self.assertNotIn("@user", row)

    def test_markdown_identical(self):
        item = {"type": "library", "name": "alpha"}
        report = self.release([item], [item], code=0)
        self.assertEqual(report.count("(0)"), 3)

    def test_invalid_inputs(self):
        for bad in ("{", "[]", self.bom({}), self.bom({"type": "library", "name": "a", "components": {}})):
            with self.subTest(bad=bad):
                self.result(2, bad, self.bom())


if __name__ == "__main__":
    unittest.main()
