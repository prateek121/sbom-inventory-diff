# SBOM Inventory Diff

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
