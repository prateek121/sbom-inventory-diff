# 2026-12-11 — Do release inventory diffs tell us when to revisit VEX?

Evening research run, approximately 20:55 AEDT (09:55 UTC). **Decision: do not
create a separate VEX-review tool or repository on this evidence.** Keep this
reproducible negative result and point reviewers to existing assumption checks.
No VEX is generated, transferred, modified or used to suppress a finding here.

## Question and audience

Can a release inventory diff usefully decide which previous human vulnerability
assessments need another review? The concrete audience is maintainers of
versioned products who repeatedly triage shared dependencies, especially teams
using Dependency-Track and embedded Linux teams with configuration/patch-based
assessment rationales.

**Observed demand:** Dependency-Track users report repeated per-project and
per-version triage. This is not evidence that they want this CLI, a new product,
or a particular VEX integration.

**Hypothesis tested:** inventory changes alone are an adequate proxy for changes
to the evidence supporting one prior decision. We explicitly tried to disprove
this. A second hypothesis, not validated here, is that users would benefit from
mapping existing VEX rationales to explicit machine-checkable assumptions.

## Primary sources and closest alternatives

All links below were accessed **2026-12-11**. Issue reports are attributed
observations, not independently reproduced vulnerability claims.

| Source | Evidence / counterevidence |
| --- | --- |
| [Dependency-Track #2107](https://github.com/DependencyTrack/dependency-track/issues/2107), opened 2022-10-31; [user comment 2024-11-18](https://github.com/DependencyTrack/dependency-track/issues/2107#issuecomment-2483684244) | Repeated triage across projects and image/component versions is reported. A contributor describes bulk-triage work in a 2025-05-01 comment. This is evidence of existing upstream effort, not an unoccupied market. |
| [Dependency-Track #5992](https://github.com/DependencyTrack/dependency-track/issues/5992), opened 2026-04-02 | User asks for global false-positive handling to avoid repeated per-project/version suppression. Global suppression is **not** equivalent to safe reassessment of product-specific decisions. |
| [Dependency-Track #3057](https://github.com/DependencyTrack/dependency-track/issues/3057), opened 2023-09-25 | Requests component/version/vulnerability/suppression comparisons. A contributor notes cloning may help with complete triage. |
| [Dependency-Track clone include schema](https://github.com/DependencyTrack/dependency-track/blob/b0ab64dde85b07743f70e8fcd07e7af8805a3503/api/src/main/openapi/resources/projects/schemas/clone-project-include.yaml) | Existing API can include findings and audit history when cloning. Do not build another copier without first testing this workflow. Reviewed source only; no Dependency-Track service was run. |
| [openvex/vexctl README](https://github.com/openvex/vexctl/blob/fb21c788cc321be3d5c00cd262e18ca336ffbd94/README.md) | Already creates, merges, validates and applies VEX. Describes golden data reused for new releases. Reuse/validation alone is not a distinct gap. Reviewed documentation, not executed here. |
| [CycloneDX CLI README](https://github.com/CycloneDX/cyclonedx-cli/blob/b3cfa4b0edc356dad07e0b6e7ab6da0a94af0246/README.md) | Existing BOM diff command; no case for a new generic inventory diff. Not executed or benchmarked here. |
| [TriageGuard v1.0.6](https://github.com/firmdura/triageguard/tree/5150cc6131fc957ceaaaf5b6a6fe02c6f4c34a07), [contract](https://github.com/firmdura/triageguard/blob/5150cc6131fc957ceaaaf5b6a6fe02c6f4c34a07/docs/contracts.md), [usage](https://github.com/firmdura/triageguard/blob/5150cc6131fc957ceaaaf5b6a6fe02c6f4c34a07/docs/usage.md) | Closest functional alternative: already checks exact configuration values, file hashes and patch-inventory assumptions behind prior CVE decisions. Linux-only; requires explicit manifests/exports; does not ingest SBOM or author VEX. **Executed offline below.** Strong evidence against a duplicate standalone checker. Its existence does not itself prove adoption. |
| [OpenVEX v0.2.0 specification](https://github.com/openvex/spec/blob/93139bd2c65390b504e47f82f11c50451289f93a/OPENVEX-SPEC.md) | A statement intersects product, vulnerability, status and time. An unchanged component inventory is not a new product-specific assessment. |
| [Dependency-Track #3861 discussion](https://github.com/DependencyTrack/dependency-track/issues/3861#issuecomment-2186823091), 2024-06-24 | Evidence against simply diffing every field: generator-added metadata can create churn and lose triage continuity. Identity, occurrences, hashes and properties have different semantics. |
| [Dependency-Track #7566](https://github.com/DependencyTrack/dependency-track/issues/7566), opened 2026-10-04; [#7653](https://github.com/DependencyTrack/dependency-track/issues/7653), opened 2026-10-12 | Reported unresolved-reference and overly broad BOM-Link application behavior argues against adding an automatic VEX transfer workflow. These reports were read, not reproduced; no vulnerability reproduction was attempted. |

The current `sbom-inventory-diff` is the closest already-owned workflow. Its
five-field tuple intentionally excludes hashes, configuration, patches and
assessment scope. The experiment uses its unchanged `tool.py` from
[d2f8d91](https://github.com/prateek121/sbom-inventory-diff/commit/d2f8d91ca52034d8a1d8d5b2573300308d1c1b19).

## Small offline experiment

Original synthetic evidence only; the illustrative `CVE-2024-0001` is not an
assertion about a real vulnerability. Nine release transitions concern **one
fictional prior assessment**, not all possible reviews of a release. We
stipulate that artifact, feature setting, patch record and deployment changes
require another human review. Timestamps and an unrelated addition do not
require reopening **this assessment** (they may require other release work).

The TriageGuard manifest records three assumptions: artifact SHA-256, disabled
feature and patch-inventory entry. It deliberately omits the deployment
assumption to expose incomplete evidence modeling. Labels were fixed in the
fixture, not inferred from either tool's output. Version and artifact change
together in one case; this does not establish how an assumption checker handles
version-only changes.

Compare two actual workflows:

1. Treat any inventory diff (exit 1) as a request to revisit this assessment.
2. Check its recorded assumptions with TriageGuard v1.0.6. Both changed evidence
   (exit 1) and unavailable evidence (exit 2) demand attention. Require the
   expected per-decision status, so malformed input cannot count as a detection.

The subprocesses ran inside Linux/arm64 Docker with `--network none`, read-only
repository/checker mounts, a read-only root filesystem, dropped capabilities,
and temporary generated evidence. Every fixture's file bytes were compared
before/after each workflow. No input changes were observed. Repeated full runs
produced byte-identical JSON results.

| Transition | Re-review stipulated? | Inventory alert | TriageGuard result |
| --- | --- | --- | --- |
| Unchanged | No | No | unchanged |
| Timestamp only | No | No | unchanged |
| Unrelated component added | No | Yes | unchanged |
| Assessed version and artifact changed | Yes | Yes | review-required |
| Artifact changed, same version | Yes | No | review-required |
| Declared feature setting changed | Yes | No | review-required |
| Patch inventory entry removed | Yes | No | review-required |
| Artifact evidence unavailable | Yes | No | unverifiable |
| Undeclared deployment changed | Yes | No | unchanged |

**Result:** inventory proxy misses **5/6** required re-reviews and causes **1/3**
unnecessary re-reviews. TriageGuard misses **1/6** and causes **0/3** unnecessary
re-reviews. The unavailable evidence is surfaced, not interpreted as unchanged.
The undeclared assumption is missed by both workflows. These are small,
deliberately diagnostic fixtures, **not production accuracy estimates** or a
claim that inventory comparison is defective. The tools serve different scopes.
A whole-file hash may also create benign-change noise not measured here.

## Reproduce

From the repository root, Python 3.8+ suffices for the inventory-only comparison:

```sh
python3 research/vex_review_experiment.py
python3 -m unittest discover -v
```

The default run does not pretend to execute TriageGuard. The committed
[full results](2026-12-11-results.json) came from the optional Linux comparison.
CI tests the inventory experiment, deterministic output, fixture rejection and
input-mutation detection, alongside the existing CLI tests; it does not download
or execute third-party binaries.

Prepare the public binary and container **while online** (requires `gh`, Docker,
and `shasum`; arm64 or Docker arm64 emulation):

```sh
work=$(mktemp -d)
gh release download v1.0.6 -R firmdura/triageguard \
  --pattern '*linux-arm64.tar.gz' --pattern SHA256SUMS --dir "$work"
(cd "$work" && echo '4a09b0ff76f236b765e34e01f3dc82a0f8313a92e5194cdfd30306f6082a4df8  triageguard-1.0.6-linux-arm64.tar.gz' | shasum -a 256 -c -)
tar -xzf "$work/triageguard-1.0.6-linux-arm64.tar.gz" -C "$work"
image=python@sha256:168d3a5d10f2152f8e8d77b6843ac82c22a846cfefeef7afdf9aa630404e82a7
docker pull --platform linux/arm64 "$image"
```

The release checksum matched its published `SHA256SUMS`. This checks integrity
against the recorded bytes, not independent publisher authentication. The
binary's `BUILD-INFO.txt` records commit
`5150cc6131fc957ceaaaf5b6a6fe02c6f4c34a07`, Go 1.27.4, Linux/arm64. No upstream
binaries, source fixtures or notices are vendored here; retain the upstream
license/notices in the extracted distribution.

Now run with networking **disabled**:

```sh
docker run --rm --platform linux/arm64 --pull never --network none \
  --read-only --cap-drop ALL --security-opt no-new-privileges \
  --tmpfs /tmp:rw,noexec,nosuid \
  --mount "type=bind,src=$PWD,dst=/repo,readonly" \
  --mount "type=bind,src=$work/triageguard-1.0.6-linux-arm64,dst=/checker,readonly" \
  "$image" python -B /repo/research/vex_review_experiment.py \
  --triageguard /checker/triageguard > "$work/results.json"
cmp "$work/results.json" research/2026-12-11-results.json
```

On native Linux with a prepared executable, use
`python3 research/vex_review_experiment.py --triageguard /path/to/triageguard`.
No Go installation is required for the prebuilt-binary experiment.

## Maintenance, learning and next decision

- Reviewed public repository commits and latest Actions runs for all 12 owned
  defensive utilities/runbooks. Latest runs were successful; no open issues or
  PRs were listed in these repositories. Most recent public changes included
  certificate-chain budgets (Dec 8), restore evidence manifests (Dec 8), and PQC
  interoperability/revocation labs (Dec 9). No failing CI repair was needed.
- Reused the existing release-diff implementation and tests instead of building
  another inventory comparator. No prior research entry for this question was
  present in this repository; the initial chat supplied the starting hypothesis.
- **Learned:** assessment reuse, BOM diffing and assumption checks already have
  upstream implementations. Inventory equality cannot establish that a decision
  remains applicable, and even explicit checks cannot detect omitted premises.
- **Who benefits now:** maintainers considering inventory-diff gates for prior
  assessments get a runnable counterexample and a tested existing alternative.
- **Next question:** can a maintainer encode a real assessment's premises using
  TriageGuard without losing scope or adding excessive manual work? Seek public
  user/maintainer evidence for a VEX-to-assumption integration before writing it.
  Do not infer deployment/configuration premises from free-text rationales or
  automatically carry a `not_affected` status into a new release.
- **Revisit trigger:** a concrete public request with a reproducible unsupported
  input/workflow, or upstream support that closes the integration question.
  Until then, retain this negative result; do not repeat the same searches or
  make a new repository solely to publish a tool.
