# v0.44 archived full-CLI replay after coordinate/role hardening

This closes the historical report compatibility limitation documented
in the [coordinate/role qualification](discrepancy-v44-coordinate-role-check.md).
It does not alter that earlier fix or the historical report.

## Exact recovered inputs

The README-pinned [research validation run 48970761700](https://github.com/Whyme-Labs/malaysia-law-audit/actions/runs/48970761700)
on archived research commit `519f27493e446cf554c298d6fa10e12169488f91`
used corpus `e2e0370cae38ddf8a944581bbabdbce4c56377a6`.
Artifact ID `16616020996`, name
`reference-spans-48970761700-1`, was still accessible at retrieval
(expiry recorded as 2026-12-26 11:56:37 UTC). The authorized ZIP bytes
were 32,118,754 bytes, SHA-256
`d3deb8fa95afab0e6b62d8b9ea32150ed544bc38b04d0b20bf2195b6ce749d5d`,
equal to the repository artifact's published digest.

| Extracted item | Bytes | SHA-256 |
| --- | ---: | --- |
| amendment-triage-v40.json | 5,088,339 | `237032eed54d972e7cf532830eda0494341964c65e61d6bf6962c94f647d55eb` |
| discrepancy-certificates-v44.json | 3,237,986 | `72e9753b7cdd589370cbf0e4cfbc1e265b1ec4bcf6cfad8980b22e5e5e262206` |
| status.tsv | 9,803 | `3b78a02077601cf52a0b34c70fee5c6a3e4bb651ca093db12bc07f75f4c22cb8` |

Both JSON reports identify the exact archived research and corpus
revisions. The v44 report independently pins its v40 triage input
to the exact SHA-256 above and the archived
`formal/discrepancy-evidence-v44.json` to
`1ca7be97c8ba0fac08d9ab9e2e5a44343bf4ec6bce3e6ec7ddfb93f586e35026`
(Git blob `a000474af7ce15c458e4826eb24fe209e43b789d`).
The recovered status ledger marks both replay gates and the
historical discrepancy Lean kernel gate passed. No fresh Lean
kernel execution is claimed here.

## Reproduction and overlay boundary

A genuine shallow archived Git HEAD was fetched at
`519f27493e446cf554c298d6fa10e12169488f91`. Nine required code/manifest
working files were materialized, each matching its original Git
tree blob. This was a sparse local snapshot, not a rewritten
research revision. The baseline v44 module was independently pinned
to blob `e377945ea6e8d2361e38fd10241578aeb42a6d23`.

The corrected module from main
`018c3a496c6f691c7255f3d9ebbc6145f81e6279` has blob
`51ad05b037d7e2ed1df1372364677e211ddbae40`. It was loaded from a
**separate local file** as a one-module overlay, importing the
unchanged archived dependencies via `PYTHONPATH`. The original
report's research-revision field naturally remains the genuine
archived HEAD. This is an isolated compatibility comparison, not a
claim that the corrected module existed in that historical commit
or that the old report is a fresh current-main CI report.

Given an exact archived checkout at that HEAD, a clean pinned corpus,
the private retained triage/report files, and a separate directory
holding the exact corrected module, the commands are:

```sh
# Set these to the authorized local paths:
# ARCHIVE_TREE, CORPUS, PRIVATE_INPUTS, CORRECTED_MODULE, OUT
# The output paths must not already exist.
for mode in B BOO; do
  PYTHONPATH="$ARCHIVE_TREE" python "-$mode" \\
    "$ARCHIVE_TREE/discrepancy_certificates_v44.py" "$CORPUS" \\
    --triage "$PRIVATE_INPUTS/amendment-triage-v40.json" \\
    --output "$OUT/baseline-$mode.json"
  PYTHONPATH="$ARCHIVE_TREE" python "-$mode" "$CORRECTED_MODULE" "$CORPUS" \\
    --triage "$PRIVATE_INPUTS/amendment-triage-v40.json" \\
    --output "$OUT/corrected-$mode.json"
  cmp "$OUT/baseline-$mode.json" "$PRIVATE_INPUTS/discrepancy-certificates-v44.json"
  cmp "$OUT/corrected-$mode.json" "$PRIVATE_INPUTS/discrepancy-certificates-v44.json"
done
```

## Actual result

All four full CLI reports (baseline and corrected, normal and
optimized Python) were 3,237,986 bytes and byte-identical to the
archived v44 report, SHA-256
`72e9753b7cdd589370cbf0e4cfbc1e265b1ec4bcf6cfad8980b22e5e5e262206`.
All four console outputs were also identical, SHA-256
`2a6a6f284e1045a28d594a985df46218c8f60b6b5014a18aadb72c4e95e94927`.
The full pipeline segment includes all 3 previously reviewed
source-case certificates, 1 literal mismatch review certificate,
3,438 heading rows, 2,800 matched addresses, 637 unresolved
supported headings, and 2,504 files without supported headings
across 379 instruments / 5,942 files. The historical zero new
confirmed legal defects and zero legal-replay eligible count is
unchanged.

## Recovery after artifact expiry

The authorized archive and exact extracted metadata files are
retained privately, not redistributed. Future replay should use
only bytes matching the listed digests. If the repository artifact
expires and retained triage bytes are unavailable, the legitimate
regeneration route is the archived research checkout and the exact
pinned corpus, through its validation runner
`scripts/validate_research_stack.sh` (Git blob
`6b65b3ea1410fba1ad9d51c5151c74a10052734e`). Its relevant gates are
v29 reference spans, v30 context, v31 replay, v32 commencement,
v34 reprint checkpoints, v35 residual closure, v36 scoped content,
cross-Act corpus scan, and v40 amendment triage. The triage report
pins its required upstream context/scoped/cross-Act report digests:

- context: `6c45e8313801f2f27a9b98a8e5ec2ceac7eb12b215e8865649d895d3fc0599ee`
- scoped: `e6797337ce5edd7e73958b183db42efc126a2c2889785ac5d7f9863e2babbd46`
- cross-Act: `b4a68bff5d55fa5576d4b3c3c64997fc2a35a303d2647679589908a9f7184e94`

The archive also contains the exact context and scoped reports
matching those first two digests. The cross-Act review report is
not present in the archive; it is a deterministic gate output.
The upstream chain was not re-run for this compatibility check;
regeneration is acceptable only if exact upstream and v40 triage
digests are recovered, never by substituting a different revision
or editing provenance fields.

This is historical implementation compatibility only, not legal
authentication, new legal classification, current-law advice,
new formal kernel validation, or a production release.
