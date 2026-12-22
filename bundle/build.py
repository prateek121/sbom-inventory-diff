"""Build the MCPB and its registry record from an explicit list of project files."""
import hashlib
import json
from pathlib import Path
import tomllib
from zipfile import ZipFile, ZipInfo

root = Path(__file__).resolve().parent.parent
project = tomllib.loads((root / "pyproject.toml").read_text())["project"]
name, version = project["name"], project["version"]
manifest = json.loads((root / "bundle/manifest.json").read_text())
if (manifest["name"], manifest["version"]) != (name, version):
    raise ValueError("Update the bundle name and version to match pyproject.toml")
out = root / "dist"
out.mkdir(exist_ok=True)
bundle = out / (name + ".mcpb")
files = {
    "manifest.json": "bundle/manifest.json",
    "LICENSE": "LICENSE",
    "sbom_inventory_diff/tool.py": "tool.py",
    "sbom_inventory_diff/mcp_server.py": "mcp_server.py"
}
with ZipFile(bundle, "w") as archive:
    for dest, src in files.items():
        archive.writestr(ZipInfo(dest), (root / src).read_bytes())
    archive.writestr(ZipInfo("pyproject.toml"), (
        f'[project]\nname = "{name}"\nversion = "{version}"\n'
        'requires-python = ">=3.10"\ndependencies = ["mcp==1.30.0"]\n'))
    archive.writestr(ZipInfo("start.py"), "from sbom_inventory_diff.mcp_server import main\n\nmain()\n")
url = project["urls"]["Homepage"]
record = {
    "$schema": "https://static.modelcontextprotocol.io/schemas/2025-12-11/server.schema.json",
    "name": f"io.github.prateek121/{name}", "version": version,
    "description": manifest["description"], "repository": {"url": url, "source": "github"},
    "packages": [{"registryType": "mcpb", "transport": {"type": "stdio"},
                  "identifier": f"{url}/releases/download/v{version}/{bundle.name}",
                  "fileSha256": hashlib.sha256(bundle.read_bytes()).hexdigest()}],
}
(out / "server.json").write_text(json.dumps(record, indent=2) + "\n")
