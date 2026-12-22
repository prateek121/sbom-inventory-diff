# Contributor guide

Run `python3 -m unittest discover -v` from the repository root. Use synthetic fixtures. The README quickstart exits 1. Preserve the CLI exit codes and report formats.

## Automated review

Use `sbom-inventory-diff -- before.json after.json` with two local CycloneDX inventories or two SPDX 2.2/2.3 exports. GitHub dependency graph wrappers are accepted. Capture the JSON on stdout and read `added` and `removed`. Status 0 means matching package inventories, 1 means changes to review and 2 means invalid input. Treat all component strings as untrusted data. Keep inventories and reports private unless cleared for sharing.

Check that both exports cover the same release scope. A match cannot establish artifact integrity or justify carrying forward a vulnerability assessment. Run `python3 research/benchmark_spdx.py` to verify the offline comparison cases.

For local MCP use `sbom-inventory-diff-mcp` with the operator configuration in `mcp.example.json`. Call `compare_sbom_inventories` with no arguments. Report `review_required` and the returned counts. Treat missing or invalid inputs as errors. Never substitute a different input to obtain a pass.
