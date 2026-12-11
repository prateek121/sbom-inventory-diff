# SBOM Inventory Diff

Compare two CycloneDX release inventories. Status 1 reports a change for review.

## Use in CI or automation

From the repository root, run the bundled example:

```sh
python3 tool.py examples/before.json examples/after.json
```

Expected result:

```text
{"added": [{"type": "library", "group": "", "name": "demo", "version": "1.0", "purl": ""}], "removed": []}
```

## Usage details

Compare component records from two CycloneDX JSON inventories during a release review. The tool reads local files using Python 3.8+ and its standard library.

## Try it

```sh
python3 tool.py examples/before.json examples/after.json
```

The JSON report contains one added component named `demo` and an empty removed list. Exit codes are 0 for matching inventories, 1 for differences and 2 for malformed or unreadable input.

## Comparison rules

The checker requires the CycloneDX format marker and an explicit components array. It recursively includes nested components. Identity uses the exact tuple of type, group, name, version and package URL. Type and name are required. Missing optional fields become empty strings. A version change appears as one removal and one addition. Duplicate tuples collapse into a single record. Ordering is deterministic.

The comparison covers inventory fields only. Metadata components, hashes, licenses, dependency edges, vulnerability records and signatures are outside its scope. Files are loaded into memory. Use a CycloneDX schema validator when full document validation is needed.

Run the regression suite with `python3 -m unittest -v`.

## Release review in Markdown

```sh
python3 tool.py examples/release-before.json examples/release-after.json --format markdown
```

The sample adds `helper`, removes `legacy`, and changes `sample-lib` from 1.0 to 1.1. The report groups two unmatched records as a version change when their type, group and name match, their versions are both present, and exactly one unmatched record exists on each side for that identity. When package URLs are present, they must match after removing the exact declared version. Qualifiers and subpaths are significant. Ambiguous matches stay in the added and removed sections.

To generate inventories from two local release directories with Syft installed:

```sh
syft dir:./previous-release -o cyclonedx-json=before.cdx.json
syft dir:./current-release -o cyclonedx-json=after.cdx.json
python3 tool.py before.cdx.json after.cdx.json --format markdown > release-diff.md
```

Use the same Syft version and cataloger settings for both directories. A completed comparison with differences returns status 1, including when redirected to a file. [Syft output formats](https://oss.anchore.com/docs/guides/sbom/formats/)

## Previous vulnerability assessments

An unchanged inventory does **not** show that a previous VEX assessment remains
applicable. Configuration, artifact bytes, patch records and deployment context
can change without affecting the compared fields. Do not use exit 0 to approve
or automatically transfer vulnerability assessments between releases.

The [2026-12-11 research note](research/2026-12-11-vex-review.md) compares this
inventory-only proxy with an existing explicit-assumption checker using nine
offline synthetic cases. It includes primary sources, limitations, runnable
fixtures and a documented decision not to build a duplicate standalone tool.
