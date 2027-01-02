# SBOM Inventory Diff

[![GitHub Marketplace v1.1.0](https://img.shields.io/badge/GitHub%20Marketplace-v1.1.0-0969da?logo=github&logoColor=white)](https://github.com/marketplace/actions/sbom-inventory-diff)
[![M8ven Score](https://m8ven.ai/badge/mcp/prateek121-sbom-inventory-diff-37gcx3?v=8ca8cd174ce13c92924786b78b3354de)](https://m8ven.ai/mcp/prateek121-sbom-inventory-diff-37gcx3?s=readme)

[Install](#install) · [Copy a step](#github-actions) · [Full workflow](#full-workflow) · [Marketplace](https://github.com/marketplace/actions/sbom-inventory-diff) · [Local MCP](#local-mcp-server) · [Release files](https://github.com/prateek121/sbom-inventory-diff/releases/tag/v1.1.0)

Review added, removed and upgraded packages between two CycloneDX or SPDX JSON snapshots. Compare saved GitHub dependency graph exports or Syft inventories offline.

## Install

Install from [PyPI](https://pypi.org/project/sbom-inventory-diff/) in a Python 3.9+ virtual environment on Linux or macOS.

```bash
python3 -m pip install sbom-inventory-diff
sbom-inventory-diff --help
```

## Quickstart

After installation, compare two synthetic CycloneDX inventories offline in Bash or Zsh. The shell supplies both inputs without a checkout.

```bash
sbom-inventory-diff \
  <(printf '%s\n' '{"bomFormat":"CycloneDX","specVersion":"1.5","version":1,"components":[]}') \
  <(printf '%s\n' '{"bomFormat":"CycloneDX","specVersion":"1.5","version":1,
    "components":[{"type":"library","name":"demo","version":"1.0"}]}')
```

Expect one added library, `demo` version `1.0`, and exit 1. Change the second `components` array to `[]` and rerun for an empty diff and exit 0.

From the repository root, run the same comparison with the bundled files. You can replace `python3 tool.py` with `sbom-inventory-diff` in the examples after installation.

```sh
python3 tool.py examples/before.json examples/after.json
```

Expected result:

```text
{"added": [{"type": "library", "group": "", "name": "demo", "version": "1.0", "purl": ""}], "removed": []}
```

## Local MCP server

[Download the MCP bundle](https://github.com/prateek121/sbom-inventory-diff/releases/download/v1.1.0/sbom-inventory-diff.mcpb) for a client supporting MCPB 0.4 and the uv runtime. The first launch downloads dependencies. Alternatively, install the stdio command in a Python 3.10+ virtual environment.

```bash
python3 -m pip install 'sbom-inventory-diff[mcp]'
```

Copy [the sample configuration](mcp.example.json) into your client. Set `command` to the absolute path of `sbom-inventory-diff-mcp` and replace the sample paths with trusted absolute paths. The example fixtures are in the repository. Ask the client to call `compare_sbom_inventories` with no arguments.

> How many component records were added and removed in this release?

Choose two snapshots from the same format family. The result reports counts only. A version change contributes one removal and one addition. Use the CLI locally for the component list.

The server rereads the configured files locally on each call. It provides no shell, arbitrary path input or network listener. Your client may send tool results to its model. Keep the files in a trusted directory. Treat tool errors as incomplete reviews. Run `python smoke_mcp.py` from the checkout with the installed environment active to test discovery, a real call and an invalid input.

## GitHub Actions

### Add one step

Paste this under `steps:` on an Ubuntu runner after generating or checking out both SBOMs. Point `before` at the baseline and `after` at the new inventory.

```yaml
- uses: prateek121/sbom-inventory-diff@b31eafe0f09f83822285ee5219e44bb065104c19 # v1.1.0
  id: sbom
  with:
    before: sbom/before.json
    after: sbom/after.json
```

By default, changes fail the step. Add `fail_on_findings: "false"` under `with:` for an advisory comparison. Invalid input still fails.

### Full workflow

Save as `.github/workflows/sbom-inventory-diff.yml` on your default branch. Choose **Actions → Compare two SBOM inventories → Run workflow**. This demo checks out the pinned sample files from this project, so it runs without any SBOMs in your repository.

```yaml
name: Compare two SBOM inventories
on: workflow_dispatch
permissions:
  contents: read
jobs:
  check:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@fbc6f3992d24b796d5a048ff273f7fcc4a7b6c09 # v5.1.0
        with:
          repository: prateek121/sbom-inventory-diff
          ref: b31eafe0f09f83822285ee5219e44bb065104c19 # v1.1.0
          persist-credentials: false
      - uses: prateek121/sbom-inventory-diff@b31eafe0f09f83822285ee5219e44bb065104c19 # v1.1.0
        id: sbom
        with:
          before: "examples/before.json"
          after: "examples/after.json"
          fail_on_findings: "false"
      - name: Summarize the inventory comparison
        env:
          REPORT: ${{ steps.sbom.outputs.report }}
          STATUS: ${{ steps.sbom.outputs.status }}
        run: |
          python3 -I -m json.tool "$REPORT" > /dev/null
          case "$STATUS" in
            0) echo 'Package inventories match.' ;;
            1) echo 'Package inventory changed. Review required.' ;;
            *) exit 2 ;;
          esac >> "$GITHUB_STEP_SUMMARY"
```

The sample adds one library, so the job succeeds with **Package inventory changed** in the summary. In a later step, read `steps.sbom.outputs.status` (`0` for a match, `1` for changes) or `steps.sbom.outputs.report` (the JSON file path on this runner).

For your own SBOMs, remove the sample checkout's `repository` and `ref` lines and point `before` and `after` at your own files.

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

The sample adds `helper`, removes `legacy`, and changes `sample-lib` from 1.0 to 1.1. The report groups two unmatched records as a version change when their type, group and name match, their versions are both present, and exactly one unmatched record exists on each side for that identity. When package URLs are present, they must match after the version is removed. Qualifiers and subpaths are significant. Ambiguous matches stay in the added and removed sections.

On the main branch, Markdown grouping decodes the [package URL version](https://ecma-international.org/publications-and-standards/standards/ecma-427/) once before comparing it with the declared version. For example, `1.0%2Bdeb12u1` matches `1.0+deb12u1`. Malformed escapes and mismatches stay separate. JSON retains the original URLs and always reports a version change as one removal and one addition.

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

## Share a workflow

[Report a use case or integration problem](https://github.com/prateek121/sbom-inventory-diff/issues/new?template=workflow.yml). Include only public links or synthetic examples. No usage telemetry is collected by this tool.
