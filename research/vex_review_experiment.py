"""Synthetic decision-review comparison; not a VEX validity checker.

Run from any directory. No downloads or network calls. TriageGuard is optional
and must be prepared separately on Linux. Generated evidence stays temporary.
"""

import argparse
from copy import deepcopy
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile

TOOL = Path(__file__).resolve().parents[1] / "tool.py"
CASES = (
    ("unchanged", False),
    ("timestamp-only", False),
    ("unrelated-component-added", False),
    ("assessed-version-and-artifact-changed", True),
    ("same-version-artifact-changed", True),
    ("declared-config-changed", True),
    ("patch-record-removed", True),
    ("artifact-unavailable", True),
    ("undeclared-deployment-changed", True),
)
ARTIFACT = b"synthetic reviewed artifact; no executable code\n"
PATCH_HASH = hashlib.sha256(b"synthetic patch record\n").hexdigest()


def write_json(path, value):
    path.write_text(json.dumps(value, indent=2) + "\n", encoding="utf-8")


def fixture(root, case):
    """Original fixtures and stipulated review labels, not real CVE claims."""
    if case not in dict(CASES):
        raise ValueError("unknown case")
    component = {"type": "library", "name": "synthetic-lib", "version": "1",
                 "purl": "pkg:generic/synthetic-lib@1"}
    before = {"bomFormat": "CycloneDX", "specVersion": "1.5", "version": 1,
              "metadata": {"timestamp": "2026-12-10T00:00:00Z"},
              "components": [component]}
    after = deepcopy(before)
    config = {"FEATURE_X": "n", "DEPLOYMENT": "isolated"}
    patches = {"synthetic-fix": PATCH_HASH}
    artifact = ARTIFACT
    if case == "timestamp-only":
        after["metadata"]["timestamp"] = "2026-12-11T00:00:00Z"
    elif case == "unrelated-component-added":
        after["components"].append({"type": "library", "name": "unrelated", "version": "1"})
    elif case == "assessed-version-and-artifact-changed":
        after["components"][0].update(version="2", purl="pkg:generic/synthetic-lib@2")
        artifact = b"synthetic replacement artifact\n"
    elif case == "same-version-artifact-changed":
        artifact = b"synthetic replacement artifact\n"
    elif case == "declared-config-changed":
        config["FEATURE_X"] = "y"
    elif case == "patch-record-removed":
        patches.clear()
    elif case == "artifact-unavailable":
        artifact = None
    elif case == "undeclared-deployment-changed":
        config["DEPLOYMENT"] = "exposed"

    evidence = root / "evidence"
    evidence.mkdir()
    write_json(root / "before.json", before)
    write_json(root / "after.json", after)
    write_json(evidence / "config.json", config)
    write_json(evidence / "patches.json", patches)
    if artifact is not None:
        (evidence / "artifact.txt").write_bytes(artifact)
    # JSON is a YAML subset accepted by the upstream manifest loader.
    write_json(root / "decisions.yaml", {
        "schema_version": 1,
        "decisions": [{"id": "synthetic-review", "cve": "CVE-2024-0001",
                       "baseline": "synthetic-release-1",
                       "rationale": "Fictional review requires stable artifact, disabled feature, "
                                    "retained patch record and isolated deployment. Deployment is "
                                    "deliberately NOT encoded as an assumption in this experiment.",
                       "assumptions": [
                           {"id": "artifact", "kind": "file", "path": "artifact.txt",
                            "expected_sha256": hashlib.sha256(ARTIFACT).hexdigest()},
                           {"id": "feature", "kind": "config", "path": "config.json",
                            "key": "FEATURE_X", "expected_present": True, "expected_value": "n"},
                           {"id": "patch", "kind": "patch", "path": "patches.json",
                            "key": "synthetic-fix", "expected_present": True,
                            "expected_sha256": PATCH_HASH}]}]})


def invoke(command, allowed_codes):
    result = subprocess.run(command, capture_output=True, text=True, timeout=30)
    if result.returncode not in allowed_codes:
        raise RuntimeError(f"command failed ({result.returncode}): {result.stderr}")
    return result.returncode, json.loads(result.stdout)


def snapshot(root):
    return {str(p.relative_to(root)): p.read_bytes() for p in root.rglob("*") if p.is_file()}


def run(triageguard=None):
    rows = []
    for name, required in CASES:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            fixture(root, name)
            original = snapshot(root)
            code, report = invoke([sys.executable, str(TOOL), str(root / "before.json"),
                                   str(root / "after.json")], (0, 1))
            if bool(code) != bool(report["added"] or report["removed"]):
                raise AssertionError("inventory exit code and report disagree")
            if snapshot(root) != original:
                raise AssertionError("checker modified synthetic inputs")
            row = {"case": name, "review_required_by_fixture": required,
                   "inventory_alert": bool(code)}
            if triageguard:
                code, report = invoke([triageguard, "check", "--manifest", str(root / "decisions.yaml"),
                                       "--root", str(root / "evidence"), "--format", "json"], (0, 1, 2))
                # Exit 2 is counted as an alert, NOT as a successful assessment.
                # Require the expected decision result so invalid input cannot
                # silently count as a useful detection.
                expected = ("unverifiable" if name == "artifact-unavailable" else
                            "review-required" if required and name != "undeclared-deployment-changed"
                            else "unchanged")
                decisions = report["decisions"]
                if len(decisions) != 1 or decisions[0]["status"] != expected:
                    raise AssertionError(f"unexpected TriageGuard report: {report}")
                expected_code = {"unchanged": 0, "review-required": 1, "unverifiable": 2}[expected]
                if code != expected_code:
                    raise AssertionError("TriageGuard exit code and report disagree")
                row.update(triageguard_status=expected, triageguard_alert=bool(code))
            if snapshot(root) != original:
                raise AssertionError("checker modified synthetic inputs")
            rows.append(row)
    workflows = ["inventory"] + (["triageguard"] if triageguard else [])
    metrics = {}
    for workflow in workflows:
        metrics[workflow] = {
            "missed_reviews": sum(r["review_required_by_fixture"] and not r[workflow + "_alert"] for r in rows),
            "unnecessary_reviews": sum(not r["review_required_by_fixture"] and r[workflow + "_alert"] for r in rows),
        }
    return {"cases": rows, "metrics": metrics}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--triageguard", help="path to a prepared Linux TriageGuard executable")
    args = parser.parse_args()
    print(json.dumps(run(args.triageguard), indent=2))
