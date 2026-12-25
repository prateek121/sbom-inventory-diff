import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from tool import compare, markdown

ROOT = Path(__file__).resolve().parent


def spdx(*packages):
    return {"spdxVersion": "SPDX-2.3", "packages": list(packages)}


def package(version, *urls):
    return {"name": "sample", "versionInfo": version, "externalRefs": [
        {"referenceType": "purl", "referenceLocator": url} for url in urls
    ]}


class SpdxTests(unittest.TestCase):
    def test_github_envelope_and_raw_export(self):
        before = json.loads((ROOT / "examples/github-before.json").read_text())
        after = json.loads((ROOT / "examples/github-after.json").read_text())
        self.assertEqual(compare(before, before["sbom"]), {"added": [], "removed": []})
        diff = compare(before["sbom"], after)
        self.assertEqual(diff["removed"][0]["purl"], "pkg:pypi/sample-lib@1.0.0")
        self.assertEqual(diff["added"][0]["purl"], "pkg:npm/sample-lib@1.0.0")
        self.assertIn("## Changed (0)", markdown(diff))

    def test_spdx_versions_and_repeated_references(self):
        old = package("1", "pkg:npm/sample@1", "pkg:npm/sample@1")
        old["externalRefs"].insert(0, {"referenceType": "cpe23Type", "referenceLocator": "ignored"})
        before = {"spdxVersion": "SPDX-2.2", "packages": [old, old]}
        diff = compare(before, spdx(package("2", "pkg:npm/sample@2")))
        self.assertEqual(len(diff["removed"]), 1)
        self.assertIn("## Changed (1)", markdown(diff))

    def test_optional_fields(self):
        self.assertEqual(compare(spdx(), spdx({"name": "sample"}))["added"], [
            {"type": "package", "group": "", "name": "sample", "version": "", "purl": ""}
        ])

    def test_debian_update_groups_versions_but_preserves_original_urls(self):
        old = "pkg:deb/debian/sample@1.0%2Bdeb12u1?arch=amd64"
        new = "pkg:deb/debian/sample@1.0%2bdeb12u2?arch=amd64"
        before = spdx(package("1.0+deb12u1", old))
        after = spdx(package("1.0+deb12u2", new))
        diff = compare(before, after)
        report = markdown(diff)
        for heading in ("Added (0)", "Removed (0)", "Changed (1)"):
            self.assertIn("## " + heading, report)
        self.assertEqual([item["purl"] for item in diff["removed"]], [old])
        self.assertEqual([item["purl"] for item in diff["added"]], [new])

    def test_bad_inputs(self):
        for bad in [{"spdxVersion": "SPDX-2.3"}, {"spdxVersion": "SPDX-3.0", "packages": []},
                    {"sbom": None}, dict(spdx(), sbom=spdx()), spdx(None), spdx({}),
                    spdx({"name": "x", "versionInfo": 1}), spdx({"name": "x", "externalRefs": {}}),
                    spdx({"name": "x", "externalRefs": [None]}), spdx(package("1", None)),
                    spdx(package("1", "bad")), spdx(package("1", "pkg:npm/x@1", "pkg:pypi/x@1"))]:
            with self.subTest(document=bad), self.assertRaises(ValueError):
                compare(bad, spdx())

    def test_mixed_formats_fail_without_report(self):
        result = subprocess.run([sys.executable, str(ROOT / "tool.py"), str(ROOT / "examples/before.json"),
                                 str(ROOT / "examples/github-after.json")], capture_output=True, timeout=10)
        self.assertEqual(result.returncode, 2)
        self.assertEqual(result.stdout, b"")

    def test_benchmark(self):
        with tempfile.TemporaryDirectory() as tmp:
            output = subprocess.check_output([sys.executable, str(ROOT / "research/benchmark_spdx.py")],
                                             cwd=tmp, timeout=30)
        run = json.loads(output)
        self.assertEqual(len(run["decisions"]), 6)
        self.assertEqual(run["totals"], {
            "whole_document": {"false_alarms": 2, "missed": 0},
            "name_version": {"false_alarms": 0, "missed": 1},
            "cli": {"false_alarms": 0, "missed": 0},
        })
