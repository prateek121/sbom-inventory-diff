"""Compare component inventories in two CycloneDX JSON files."""

import argparse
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


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("before")
    parser.add_argument("after")
    args = parser.parse_args()
    try:
        result = run(args)
    except (OSError, ValueError, RecursionError) as error:
        parser.exit(2, f"error: {error}\n")
    print(json.dumps(result, indent=2))
    return int(any(result.values()))


if __name__ == "__main__":
    sys.exit(main())
