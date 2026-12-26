# v0.44 discrepancy status and capture-role integrity

Follow-up to [coordinate/role qualification](discrepancy-v44-coordinate-role-check.md)
and [archived full-CLI replay](discrepancy-v44-archived-full-replay.md).
This change hardens verification of existing lexical screening metadata;
it does not change the scanner's output, address selection policy,
source identity, legal conclusions, classification or legal replay.

## Defect and narrow correction

Base main `d269707881ee0c9079ff505e949155133383b02d`, module blob
`51ad05b037d7e2ed1df1372364677e211ddbae40`, already verified the byte
and codepoint coordinates of exact heading/body capture roles. But the
verifier treated the supplied row's status as the authority on whether
body evidence was present:

- A resolved address match could be relabeled a mismatch, or vice
  versa, while retaining its correct identifiers and spans.
- A resolved row could be relabeled body-unresolved and supplied without
  the body evidence, causing verification to return early.
- An unresolved first-body row could be relabeled as a missing body or
  filename mismatch, discarding its observed body metadata.

These malformed rows are not observed genuine scan outputs; they are
controlled metadata mutations that exposed a verification completeness
gap. The candidate derives the expected status independently from the
confirmed heading, supplied filename, first nonempty body line, actual
amending section number, first applicable supported capture role and
normalized identifier equality. It then checks status and exact
body-field inventory, body line, capture role and span coordinates.
Genuine unresolved evidence stays unresolved. An unknown address is not
interpreted as a match or mismatch. All existing scanner grammar,
priority and lexical outputs remain unchanged.

`scan` now supplies the actual source path to the verifier for the
filename/heading consistency check. The optional path argument
maintains direct span-only fixture callers where the heading identity
is already assumed; a filename-mismatch status cannot be confirmed
without the actual path. This verifier checks the screen row metadata,
not arbitrary linked records, authenticity or legal effect.

Candidate module blob: `9f304eefe22904e4ee3d6b7d812f38b2334ca505`.

## Python regression and exact pinned-row controls

All 15 existing-plus-new tests pass in both `python3 -B` and
`python3 -B -OO`: the prior 11 controls, four new test methods with
30 synthetic cross-status mutations, eight coherent suppression
mutations, and role/filename/metadata inventory controls.
Three omitted guards in separate disposable copies fail both modes:
status guard removal (23 failures), body metadata guard removal
(2 failures, 2 errors), filename guard removal (2 errors).

The same defect was independently demonstrated on three actual
existing pinned corpus rows, without exposing source text. The
original and candidate screen rows and genuine verification outcomes
are identical.

| Exact pinned row | Git blob | Genuine lexical status | Mutations accepted before, refused now |
| --- | --- | --- | ---: |
| A1594 s25 | `cf63439724f9adfcffc8916a1e95ca27a747c2f6` | address_match | 3 |
| A1594 s74 | `13e63d7462f70666572c36fba64df333864908d9` | address_mismatch_review | 3 |
| Act274 s18 | `4c0e4a298fcffbedde91624cd0ec6503045e2fa1` | direct_body_target_unresolved | 2 |

For the two resolved rows, individually flip the claimed match/mismatch,
suppress body_span/body_target/body_form while claiming
direct_body_target_unresolved, or strip all body fields and claim
heading_filename_mismatch. For the genuine unresolved row strip its
body fields and claim body_missing or heading_filename_mismatch.
All eight mutated rows passed the prior verifier; the candidate (given
the exact path) refused each with screen status mismatch. Genuine
rows still pass. The two metadata-only receipts normal/-OO were
byte-identical, SHA-256
`963a2902f9727e04a00b0283087ebd5c4a7b951e2d72d95ad380e16cd29957af`.

## Kernel-checked literal evidence properties

The existing `formal/DiscrepancyCertificates.lean` file was extended
without changing any original definitions/theorems, old blob
`4e38bead0dc4fae63fdb8fcf304312de2ed042fb`, new blob
`f742e50089f776effc4bc40161f5a1d7f48f5a71`. The 13 new theorems
include:

- exact iff witness conditions for agreement, disagreement and
  unresolved under the existing optional literal-address comparator;
- comparison symmetry and the exact claim acceptance condition,
  uniqueness, and impossibility of substituting unresolved/disagreement/
  agreement for a contradictory observed literal pair;
- sound and complete membership characterizations of the existing
  dangling-reference and difference list functions, and equivalence of
  empty differences in both directions with equality of **membership**
  (not multiplicity). A closed duplicate counterexample demonstrates
  why separate duplicate-assignment evidence is still needed.

The status theorem is for two explicit optional literal addresses
only, not for the Python capture parser, source spans, declared
filenames, or whole report. Its claim check is a Lean model and not
a claim of formal verification of the Python program. In particular
Python unresolved has several distinct lexical causes, governed by
the separate existing row verifier.

Official hash-verified Lean 4.24.0 Release, commit
`797c613eb9b6d4ec95db23e3e00af9ac6657f24b`, checked the amended
file successfully with exit 0 and no warnings. All 13 new theorem
dependencies are Lean's standard `propext`/`Quot.sound` or none;
no introduced axioms or admitted proofs. The existing
`discrepancy_certificates_lean_kernel` gate already runs the file.

## Full archived compatibility replay

Using the genuine archived research checkout
`519f27493e446cf554c298d6fa10e12169488f91`, clean locally retained
pinned corpus `e2e0370cae38ddf8a944581bbabdbce4c56377a6`, and exact
retained v40 triage input SHA-256
`237032eed54d972e7cf532830eda0494341964c65e61d6bf6962c94f647d55eb`,
the current prior module and new candidate were independently run as
isolated overlays, in both normal and optimized Python.

All four complete reports are byte-identical to the archived v44
report, SHA-256
`72e9753b7cdd589370cbf0e4cfbc1e265b1ec4bcf6cfad8980b22e5e5e262206`.
All four stdout receipts are identical, SHA-256
`2a6a6f284e1045a28d594a985df46218c8f60b6b5014a18aadb72c4e95e94927`.
The prior report includes 5,942 files, 379 instruments, 3,438 supported
heading rows (2,800 match, 1 mismatch, 637 unresolved), all three
previously reviewed source cases, one literal mismatch certificate,
and zero legal-replay eligible rows. None changed.

Reproduce the isolated overlay comparison with authorized exact local
paths to the archived checkout, retained inputs and pinned corpus.
Use a fresh output path each time:

```sh
lean --version
lean formal/DiscrepancyCertificates.lean
python3 -B discrepancy_certificates_v44.py --self-test
python3 -B -OO discrepancy_certificates_v44.py --self-test
for mode in B BOO; do
  PYTHONPATH="$ARCHIVE_TREE" python3 "-$mode" "$PRIOR_MODULE" "$CORPUS" \
    --triage "$PRIVATE_INPUTS/amendment-triage-v40.json" \
    --output "$OUT/prior-$mode.json" > "$OUT/prior-$mode.stdout"
  PYTHONPATH="$ARCHIVE_TREE" python3 "-$mode" "$CANDIDATE_MODULE" "$CORPUS" \
    --triage "$PRIVATE_INPUTS/amendment-triage-v40.json" \
    --output "$OUT/candidate-$mode.json" > "$OUT/candidate-$mode.stdout"
  cmp "$OUT/prior-$mode.json" "$PRIVATE_INPUTS/discrepancy-certificates-v44.json"
  cmp "$OUT/candidate-$mode.json" "$PRIVATE_INPUTS/discrepancy-certificates-v44.json"
  cmp "$OUT/prior-$mode.stdout" "$OUT/candidate-$mode.stdout"
done
```

This is compatibility with an unchanged archived report and exact
inputs, not a fresh current-main corpus regeneration or assertion the
candidate existed at the historical commit. No workflow change,
new source fetching or raw-source redistribution. The report,
source observations and independent legal review gates are unchanged;
`legal_replay_eligible=false`.
