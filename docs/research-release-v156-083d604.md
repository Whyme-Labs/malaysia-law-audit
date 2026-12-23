# Malaysia Law Audit v0.156: research release candidate

**Scope:** Reproducible screening and source provenance for a frozen corpus.
Not a current-law consolidation, legal advice, or an independently validated
legal audit. This packet contains no source PDFs or corpus files.

## Release pin and milestones

| Milestone | Verified at this pin | What it does not establish |
| --- | --- | --- |
| Research baseline | The [v0.156 research validation run](https://github.com/Whyme-Labs/malaysia-law-audit/actions/runs/48970761700) on audit revision `519f27493e446cf554c298d6fa10e12169488f91` passed the pinned stack, including 74 Lean gates. | The gates check encoded claims and fixtures, not every statutory interpretation. |
| Release candidate | Audit commit [`083d604050611f7f2c71847d52f79e3af719f9ea`](https://github.com/Whyme-Labs/malaysia-law-audit/commit/083d604050611f7f2c71847d52f79e3af719f9ea); [push validation 51009083785](https://github.com/Whyme-Labs/malaysia-law-audit/actions/runs/51009083785) completed successfully on that exact head. The [corpus pin](https://github.com/lexifina/malaysia-law/tree/e2e0370cae38ddf8a944581bbabdbce4c56377a6) is `e2e0370cae38ddf8a944581bbabdbce4c56377a6` (2026-12-09 snapshot). | CI success is not an independent source-review sign-off. |
| Frozen inactive-reference triage | 19/19 rows inspected at the pinned revision: 4 residual-reference candidates, 13 context-review rows and 2 context exclusions. | The separate 440 missing-target observations were not adjudicated by this milestone. These counts are not confirmed legal defects. |
| Exact batch source replay | Recorded historical coverage is 14/19 for the named inactive-reference batch. See the [register and batch semantics](https://github.com/Whyme-Labs/malaysia-law-audit/blob/083d604050611f7f2c71847d52f79e3af719f9ea/docs/inactive-target-review-v25.md). | Not 14/19 of the laws, not a project-completion percentage, and not the outcome of every new run. |
| Supplemental source evidence | [The evidence index](https://github.com/Whyme-Labs/malaysia-law-audit/blob/083d604050611f7f2c71847d52f79e3af719f9ea/docs/source-evidence-index.md) separates exact standalone replays from source locators. [#258](https://github.com/Whyme-Labs/malaysia-law-audit/pull/258) pins the historical Act 791/851 chain and its frozen corpus roles. | Standalone checks, link locators and catalogue entries do not add cases to the batch. |

For provenance, record each document's role independently: exact publisher or
agency file and physical page; regulator-hosted or archived copy with its own
pin and publication limits; pinned corpus transcription; or locator-only
evidence. A printed or extracted line is not an assessment of legal effect.
An exact mirror's hash does not establish equivalence with a different host.

## Acceptance checklist

1. **Confirm identities.** Use a clean, detached audit checkout at the exact
   candidate revision and a separate pinned corpus checkout. Record each
   `git rev-parse HEAD`; check the observed output against the pins above.
   Do not put the corpus checkout or source PDFs in this repository.
2. **Check the pinned validation.** On a trusted machine with Git, Bash,
   Python 3.10+, Node.js 18+ and Lean 4.24.0, the [baseline instructions](https://github.com/Whyme-Labs/malaysia-law-audit/blob/083d604050611f7f2c71847d52f79e3af719f9ea/README.md)
   use these commands; set `CORPUS` to the absolute pinned checkout path.

   ```sh
   work="$(mktemp -d)"
   node scripts/validate_finance_683.mjs "$CORPUS" &&
     bash scripts/validate_research_stack.sh "$CORPUS" "$work/validation"
   ```

   Require exit zero and retain the actual `status.tsv`. Missing Lean, skipped
   gates, an unreadable source or a mismatched pin is not a clean pass. Do not
   dispatch CI or publish additional artifacts merely to reproduce locally.
3. **Keep path checks separate.** A batch manifest binds local files by role.
   `--check-input-paths` checks only filesystem metadata and always reports
   zero verified cases. Run the batch itself without that flag and retain its
   `verified_source_case_ids`. Even exit zero can mean only the selected routes
   passed. Never use 14/19 to fill in missing cases on a new run.
4. **Independently review the historical chain.** Use the exact public copies
   and hashes from the [Act 791/851 guide](https://github.com/Whyme-Labs/malaysia-law-audit/blob/083d604050611f7f2c71847d52f79e3af719f9ea/docs/inactive-target-review-v25.md#exact-pre-deletion-agc-act-791-and-separate-source-roles).
   With Poppler and the pinned corpus input, set `PDF_791` and `PDF_851`
   to those local files, respectively:

   ```sh
   python3 -B scripts/replay_act791_act851_source_chain.py \
     --agc-pre-deletion "$PDF_791" --customs-amendment "$PDF_851" \
     --corpus "$CORPUS"
   python3 -B scripts/inactive_evidence.py --case inactive-11
   ```

   - Compare the 2023 AGC Act 791 copy, p11 reference and p60 section 66
     body, with the separate Customs Act 851 copy, pp199 and 202. Confirm
     that Act 791 s66(3)'s separate A1673 mark is not the Act 851 deletion of
     the whole section. Review all four frozen Git blobs by role; the later
     corpus s66 is a marker, not the pre-deletion text.
   - The standalone receipt reports both PDF pins, the four corpus pins and
     those page roles. The inventory call still reports `register_locators_only`,
     `replayed_this_run: false`, `independent_review_pending`, and
     `ir_eligible: false`. Do not interpret these calls as a new batch pass.
     The preparer's exact standalone stdout reproduced SHA-256
     `ca3206c9852914e7081f7941b0a4c06d188deda4f60ae1e5cc90ece1ea13f9d2`.
   - For the reviewer record, retain the candidate/corpus revisions, PDF
     hashes, page coordinates, receipt, negative-control outcomes, and a
     dated accept/withhold decision. The historical review can proceed
     without the 2024 PDF. An exact *official 2024 post-deletion edition*
     claim cannot: the dated mirror is a separate witness. This packet
     does not claim an independent reviewer has signed off.

## Supplemental reviewer checkpoint (after the frozen candidate)

The original candidate and its acceptance checklist above remain pinned to
`083d604050611f7f2c71847d52f79e3af719f9ea`. For later standalone-source
and reviewer-tool work, use a separate checkout at
[`49ced3d2be35d4cb88f9508f5a62a847a917f55f`](https://github.com/Whyme-Labs/malaysia-law-audit/commit/49ced3d2be35d4cb88f9508f5a62a847a917f55f).
Record the audit and corpus revisions separately. Check the
[exact-head workflow](https://github.com/Whyme-Labs/malaysia-law-audit/actions/runs/51258249084)
for its actual terminal result; the older research validation is not a
validation of this supplemental checkout.

Two separate reviewer exercises are available at that revision:

1. **Prepare the batch bindings without reading evidence.** On the
   supplemental checkout, run the following in a scratch output location:

   ```sh
   work="$(mktemp -d)"
   python3 -B scripts/inactive_evidence.py --emit-batch-template > "$work/manifest.json"
   python3 -B scripts/inactive_evidence.py \
     --batch-manifest "$work/manifest.json" --require-all-runnable --check-input-paths
   ```

   The untouched placeholder manifest has SHA-256
   `6156c049dde45e85a5298bc0263328b8bb061330e721a75484b2320039b09a50`.
   Its 12 routes cover 18 candidate records and have 34 unresolved role
   paths when the placeholders do not exist. Path-check output has zero
   verified source IDs; it does not read or pin source bytes. Replace the
   placeholders only with separately retained, role-correct local inputs
   using the [batch guide](https://github.com/Whyme-Labs/malaysia-law-audit/blob/49ced3d2be35d4cb88f9508f5a62a847a917f55f/docs/inactive-target-review-v25.md).
   Do not infer a missing source or an inactive-11 route from the template.
2. **Reproduce and verify the standalone missing-target receipt inventory.**
   Use the [supplemental evidence index](https://github.com/Whyme-Labs/malaysia-law-audit/blob/49ced3d2be35d4cb88f9508f5a62a847a917f55f/docs/source-evidence-index.md#optional-complete-91-id-receipt-inventory)
   to reproduce the eight exact receipts and then verify them together.
   The full opt-in path reports 91 distinct frozen IDs (43 prior-review
   preserved, 48 deferred). The previous 75/77 paths remain available;
   all three additional receipt inputs and Act 638 must be supplied together
   for the 91 path. These are historical screening observations with source-role
   evidence, not legal coverage, adjudications or batch cases. An aggregate
   verifier success checks receipt identity and frozen membership, not
   independent replay of the source PDFs. Review the individual evidence
   guides for printed boundaries, role controls and remaining limits.

The preparer rechecked the exact supplemental verifier and dispatcher blobs
in normal Python and Python `-OO`: the template digest and 91-ID output were
identical, the unfilled template's path check returned 12 routes and no verified
source IDs, and the checker rejected incomplete receipt combinations and
mismatched input hashes. Retain new observed outcomes and a dated
accept/withhold decision locally rather than publishing receipts; neither
exercise changes the frozen historical 14/19 batch line, queue fields,
legal classifications or independent-review requirements.

## Five outstanding batch rows

| Frozen row | Exact restart condition |
| --- | --- |
| `inactive-01` | The pinned original Malay A1132 amendment; other dated counterparts do not substitute. |
| `inactive-05`, `inactive-06` | The pinned five-page English A1176 amendment; the Act 530 companion is separately checked. |
| `inactive-11` | Independent acceptance of the standalone chain, followed by authorization and qualification of a separate batch route. The existing dispatcher has no such route. Official 2024 byte provenance is a separate claim. |
| `inactive-12` | The pinned English Act 812 edition; the Act 806 companion is separately checked. |

**Next release decision:** this frozen packet can be reviewed as a research
candidate without waiting for all five batch rows. Any future inactive-11
batch route needs its own reviewed scope, role manifest, missing/swapped/
altered-source rejection tests and an execution on the exact accepted revision.
Only a newly qualified run can establish a new batch numerator; do not
change the register, classification, or historical 14/19 from this packet.

**Full audit remains a separate milestone.** Beyond the frozen research
scope, reconcile the wider missing/unparsed/external-reference inventory,
verify editions and amendments for the intended date, and obtain independent
domain and legal review. There is no supported full-audit completion
percentage or release date.
