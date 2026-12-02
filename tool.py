"""Compare component inventories in two CycloneDX JSON files."""

import argparse
from collections import defaultdict
import json
import sys


def inventory(path):
    with open(path, encoding="utf-8-sig") as source:
        doc = json.load(source)
    if not isinstance(doc, dict) or doc.get("bomFormat") != "CycloneDX":
        raise ValueError(f"{path}: expected CycloneDX JSON")
    if "components" not in doc:
        raise ValueError(f"{path}: missing components inventory")
    result = set()
    pending = [doc["components"]]
    while pending:
        group = pending.pop()
        if not isinstance(group, list):
            raise ValueError(f"{path}: components must be an array")
        for item in group:
            if not isinstance(item, dict):
                raise ValueError(f"{path}: expected a component object")
            record = []
            for key in ("type", "group", "name", "version", "purl"):
                value = item.get(key, "")
                if not isinstance(value, str) or (key in ("name", "type") and not value.strip()):
                    raise ValueError(f"{path}: invalid component {key}")
                record.append(value)
            result.add(tuple(record))
            if "components" in item:
                pending.append(item["components"])
    return result


def run(args):
    old, new = inventory(args.before), inventory(args.after)
    keys = ("type", "group", "name", "version", "purl")
    return {label: [dict(zip(keys, item)) for item in sorted(items)]
            for label, items in (("added", new - old), ("removed", old - new))}


def package_identity(record):
    """Keep namespace, qualifiers and subpath; remove only an exact PURL version."""
    purl = record["purl"]
    if purl:
        base, fragment_mark, fragment = purl.partition("#")
        base, query_mark, query = base.partition("?")
        base, separator, version = base.rpartition("@")
        if not base.startswith("pkg:") or not separator or version != record["version"]:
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
