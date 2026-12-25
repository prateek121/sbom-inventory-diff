"""Compare two CycloneDX or two SPDX 2.2/2.3 JSON inventories."""

import argparse
from collections import defaultdict
import json
import re
import sys
from urllib.parse import unquote


def _cyclonedx(doc):
    if "components" not in doc:
        raise ValueError("missing components inventory")
    result = set()
    pending = [doc["components"]]
    while pending:
        group = pending.pop()
        if not isinstance(group, list):
            raise ValueError("components must be an array")
        for item in group:
            if not isinstance(item, dict):
                raise ValueError("expected a component object")
            record = []
            for key in ("type", "group", "name", "version", "purl"):
                value = item.get(key, "")
                if not isinstance(value, str) or (key in ("name", "type") and not value.strip()):
                    raise ValueError(f"invalid component {key}")
                record.append(value)
            result.add(tuple(record))
            if "components" in item:
                pending.append(item["components"])
    return result


def _spdx(doc):
    packages = doc.get("packages")
    if not isinstance(packages, list):
        raise ValueError("SPDX packages must be an explicit array")
    result = set()
    for item in packages:
        if not isinstance(item, dict):
            raise ValueError("expected a package object")
        name = item.get("name")
        version = item.get("versionInfo", "")
        if not isinstance(name, str) or not name.strip() or not isinstance(version, str):
            raise ValueError("invalid SPDX package name or versionInfo")
        refs = item.get("externalRefs", [])
        if not isinstance(refs, list):
            raise ValueError("externalRefs must be an array")
        purls = set()
        for ref in refs:
            if not isinstance(ref, dict) or not isinstance(ref.get("referenceType"), str):
                raise ValueError("invalid external reference")
            if ref["referenceType"].lower() == "purl":
                locator = ref.get("referenceLocator")
                if not isinstance(locator, str) or not locator.startswith("pkg:") or not locator[4:].strip():
                    raise ValueError("invalid SPDX package URL")
                purls.add(locator)
        if len(purls) > 1:
            raise ValueError("multiple distinct package URLs on one SPDX package")
        result.add(("package", "", name, version, next(iter(purls), "")))
    return result


def _inventory(doc):
    if not isinstance(doc, dict):
        raise ValueError("expected a JSON object")
    if "bomFormat" in doc:
        if doc["bomFormat"] != "CycloneDX" or "sbom" in doc or "spdxVersion" in doc:
            raise ValueError("unsupported or ambiguous inventory format")
        return "CycloneDX", _cyclonedx(doc)
    if "sbom" in doc:  # GitHub's dependency graph REST response
        if "spdxVersion" in doc or "packages" in doc:
            raise ValueError("ambiguous SPDX envelope")
        doc = doc["sbom"]
    if isinstance(doc, dict) and doc.get("spdxVersion") in ("SPDX-2.2", "SPDX-2.3"):
        if "bomFormat" not in doc and "sbom" not in doc:
            return "SPDX", _spdx(doc)
    raise ValueError("expected CycloneDX or SPDX 2.2/2.3 JSON")


def _difference(before, after):
    old_format, old = before
    new_format, new = after
    if old_format != new_format:
        raise ValueError("compare two inventories from the same format family")
    keys = ("type", "group", "name", "version", "purl")
    return {label: [dict(zip(keys, item)) for item in sorted(items)]
            for label, items in (("added", new - old), ("removed", old - new))}


def compare(before, after):
    """Compare two decoded JSON documents without filesystem or network access."""
    return _difference(_inventory(before), _inventory(after))


def _read(path):
    with open(path, encoding="utf-8-sig") as source:
        try:
            return _inventory(json.load(source))
        except ValueError as error:
            raise ValueError(f"{path}: {error}") from error


def inventory(path):
    return _read(path)[1]


def run(args):
    return _difference(_read(args.before), _read(args.after))


def package_identity(record):
    """Keep namespace, qualifiers and subpath; remove only an exact PURL version."""
    purl = record["purl"]
    if purl:
        base, fragment_mark, fragment = purl.partition("#")
        base, query_mark, query = base.partition("?")
        base, separator, version = base.rpartition("@")
        if not base.startswith("pkg:") or not separator or re.search(r"%(?![0-9A-Fa-f]{2})", version):
            return None
        # Decode the isolated version once. A literal plus stays a plus, and
        # encoded delimiters cannot alter the namespace, qualifiers or subpath.
        try:
            declared = unquote(version, encoding="utf-8", errors="strict")
        except UnicodeDecodeError:
            return None
        if declared != record["version"]:
            return None
        purl = base + query_mark + query + fragment_mark + fragment
    return record["type"], record["group"], record["name"], purl


def cell(value):
    # Encode punctuation before Markdown parses the cell. Represent controls
    # visibly so newlines, bidi overrides and tabs cannot reshape the table.
    if not value:
        return "—"
    safe = []
    for char in value:
        if not char.isprintable():
            safe.append(char.encode("unicode_escape").decode("ascii"))
        elif char.isalnum() or char == " ":
            safe.append(char)
        else:
            safe.append(f"&#{ord(char)};")
    return "<code>" + "".join(safe) + "</code>"


def table(lines, headings, rows):
    if not rows:
        lines.append("None.")
        return
    lines.append("| " + " | ".join(headings) + " |")
    lines.append("| " + " | ".join(["---"] * len(headings)) + " |")
    for row in rows:
        lines.append("| " + " | ".join(cell(value) for value in row) + " |")


def markdown(result):
    groups = {}
    for side, records in result.items():
        groups[side] = defaultdict(list)
        for record in records:
            groups[side][package_identity(record)].append(record)

    changed = []
    for key in sorted((groups["added"].keys() & groups["removed"].keys()) - {None}):
        added, removed = groups["added"][key], groups["removed"][key]
        if len(added) == len(removed) == 1 and added[0]["version"] and removed[0]["version"]:
            if added[0]["version"] != removed[0]["version"]:
                changed.append((removed[0], added[0]))
                del groups["added"][key], groups["removed"][key]

    lines = ["# Release SBOM comparison"]
    for side in ("added", "removed"):
        records = sorted((record for group in groups[side].values() for record in group),
                         key=lambda record: tuple(record.values()))
        lines.extend(["", f"## {side.title()} ({len(records)})", ""])
        columns = ("name", "version", "type", "group", "purl")
        table(lines, ("Component", "Version", "Type", "Group", "Package URL"),
              [[record[key] for key in columns] for record in records])
    lines.extend(["", f"## Changed ({len(changed)})", ""])
    table(lines, ("Component", "Previous version", "New version", "Type", "Group", "Previous PURL", "New PURL"),
          [[old["name"], old["version"], new["version"], old["type"], old["group"], old["purl"], new["purl"]]
           for old, new in changed])
    return "\n".join(lines).rstrip()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("before")
    parser.add_argument("after")
    parser.add_argument("--format", choices=("json", "markdown"), default="json")
    args = parser.parse_args()
    try:
        result = run(args)
    except (OSError, ValueError, RecursionError) as error:
        parser.exit(2, f"error: {error}\n")
    print(markdown(result) if args.format == "markdown" else json.dumps(result, indent=2))
    return int(any(result.values()))


if __name__ == "__main__":
    sys.exit(main())
