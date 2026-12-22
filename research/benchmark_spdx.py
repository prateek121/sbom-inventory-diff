"""Measure review decisions on synthetic SPDX exports using the real CLI."""

from copy import deepcopy
import json
from pathlib import Path
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]


def cases(original):
    """Declare expected package changes independently of the CLI."""
    yield "identical", False, original
    edited = deepcopy(original)
    edited["sbom"]["creationInfo"]["created"] = "2026-01-01T01:00:00Z"
    yield "regenerated", False, edited
    edited = deepcopy(original)
    edited["sbom"]["packages"].reverse()
    yield "reordered", False, edited
    edited = deepcopy(original)
    edited["sbom"]["packages"].pop()
    edited["sbom"]["relationships"].pop()
    yield "removed", True, edited
    edited = deepcopy(original)
    dependency = edited["sbom"]["packages"][1]
    dependency["versionInfo"] = "1.1.0"
    dependency["externalRefs"][0]["referenceLocator"] = "pkg:pypi/sample-lib@1.1.0"
    yield "upgraded", True, edited
    yield "different ecosystem", True, json.loads((ROOT / "examples/github-after.json").read_text())


def names(doc):
    return {(p["name"], p["versionInfo"]) for p in doc["sbom"]["packages"]}


def main():
    before = ROOT / "examples/github-before.json"
    original = json.loads(before.read_text())
    scores = {key: {"false_alarms": 0, "missed": 0} for key in ("whole_document", "name_version", "cli")}
    trials = []
    with tempfile.TemporaryDirectory() as directory:
        path = Path(directory) / "after.json"
        for case, expected, after in cases(original):
            path.write_text(json.dumps(after))
            run = subprocess.run([sys.executable, str(ROOT / "tool.py"), str(before), str(path)],
                                 capture_output=True, text=True, timeout=10)
            if run.returncode not in (0, 1):
                raise RuntimeError(run.stderr)
            decisions = {"whole_document": original != after, "name_version": names(original) != names(after),
                         "cli": run.returncode == 1}
            for method, decision in decisions.items():
                if decision != expected:
                    scores[method]["missed" if expected else "false_alarms"] += 1
            trials.append({"case": case, "expected": expected, **decisions})
    print(json.dumps({"decisions": trials, "totals": scores}, indent=2))
    return int(any(scores["cli"].values()))


if __name__ == "__main__":
    sys.exit(main())
