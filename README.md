# SBOM Inventory Diff

Review added, removed and upgraded packages between two CycloneDX or SPDX JSON snapshots. Compare saved GitHub dependency graph exports or Syft inventories offline.

## Quickstart

From the repository root, run the bundled example. Exit 1 indicates a change.

```sh
python3 tool.py examples/before.json examples/after.json
```

Expected result:

```text
{"added": [{"type": "library", "group": "", "name": "demo", "version": "1.0", "purl": ""}], "removed": []}
```

## Install

Run the following in a Python 3.9+ virtual environment on Linux or macOS.

```bash
python3 -m pip install "git+https://github.com/prateek121/sbom-inventory-diff.git@v1.0.0"
sbom-inventory-diff --help
```

## GitHub Actions

Save this as `.github/workflows/sbom-inventory-diff.yml`. Replace the example paths with files from your checkout.

```yaml
name: Compare two SBOM inventories
on: workflow_dispatch
permissions:
  contents: read
jobs:
  check:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v5
        with:
          persist-credentials: false
      - uses: prateek121/sbom-inventory-diff@v1.0.0
        id: review
        with:
          before: "examples/before.json"
          after: "examples/after.json"
          fail_on_findings: "false"
      - name: Read report
        env:
          REPORT: ${{ steps.review.outputs.report }}
        run: python3 -m json.tool "$REPORT" > /dev/null
```

The action runs locally on the runner. Read `steps.review.outputs.report` in a later step in the same job for the JSON file path. Status `0` means clean and `1` means findings. Findings fail the step by default. Set `fail_on_findings: "false"` to continue and inspect `steps.review.outputs.status`. Invalid inputs still fail.

## GitHub dependency graph exports

Save the [GitHub SBOM response](https://docs.github.com/en/rest/dependency-graph/sboms) at each review point. The following offline example compares two saved, synthetic responses.

```sh
python3 tool.py examples/github-before.json examples/github-after.json --format markdown
```

Both snapshots list `sample-lib` version `1.0.0`. The package URL changed from PyPI to npm, so the report shows a removal and an addition. To use your own exports, pass the same two paths to the CLI or the action’s `before` and `after` inputs.

Exit codes are 0 for matching inventories, 1 for differences and 2 for malformed, unsupported or unreadable inputs.

## Reproduce the comparison

Run `python3 research/benchmark_spdx.py` to compare six synthetic release pairs. The review target is a change in package identity. The script prints each decision and the totals.

| Method | False alarms | Missed changes |
| --- | ---: | ---: |
| Whole JSON document equality | 2 | 0 |
| Set of package names and versions | 0 | 1 |
| SBOM Inventory Diff | 0 | 0 |

The fixtures cover identical snapshots, regeneration timestamps, reordered packages, a removal, an upgrade and a change of package ecosystem. These results describe those six cases only.

## Comparison rules

Compare like formats. Mixed CycloneDX and SPDX inputs fail with status 2.

- **CycloneDX** requires `bomFormat: CycloneDX` and a `components` array. Nested components are included. Identity uses type, group, name, version and package URL. Type and name are required.
- **SPDX 2.2 and 2.3** require an explicit `packages` array, either raw or inside GitHub’s `sbom` object. Every package counts, including the root if present. The report uses type `package`, an empty group, required `name`, optional `versionInfo` and the PURL from `externalRefs`. Multiple distinct PURLs on one package are ambiguous and return status 2.

Missing optional fields become empty strings. Identical records collapse. JSON reports version changes as a removal and an addition. Files are loaded into memory. The comparison excludes metadata components, hashes, licenses, dependency edges, vulnerability records and signatures. Validate full documents separately.

Run the regression suite with `python3 -m unittest discover -v`.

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
