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

    def test_invalid_inputs(self):
        for bad in ("{", "[]", self.bom({}), self.bom({"type": "library", "name": "a", "components": {}})):
            with self.subTest(bad=bad):
                self.result(2, bad, self.bom())


if __name__ == "__main__":
    unittest.main()
