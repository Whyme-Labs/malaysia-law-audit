# Scoped replay: reject conflicting Roman/alphabetic paragraph roles

Source-free conservative regression from main
`ef9d4ef237c8247976efac1265718e59ca201596`, baseline
`scoped_replay.py` blob `844564844244b1a3ec7c58ec5ee3e381e94f196e`.
Candidate blob `7d4d801b7bf9a9d53bd5d725ef80deb74a1c4d82`.

## Defect and narrow guard

The existing paragraph boundary heuristic treats Roman marks as nested
inside a paragraph unless a mark is the alphabetic successor. But it
also allowed a typed paragraph lookup to resolve the very same Roman
marks as independent paragraph targets. For synthetic flat labels
`(a), (i), (ii), (b)`, the earlier paragraph-a scope includes both Roman
marks, yet an accepted amendment explicitly addressing paragraph i
edited the nested-only occurrence. This is an internal scope-role
inconsistency, without any claim about an actual provision.

A further synthetic `(h), (i), (ii), (j)` series can truncate the
paragraph-h span at i even though the flat Roman/alphabetic role is
uncertain. An anchor repeated inside the possible nested series may
then be misreported as unique.

The guard is deliberately fail-closed and does not change slice
boundaries, raw label counting, grammar, or introduce a nesting parser.

- A Roman mark skipped by the existing paragraph-end rule cannot
  simultaneously qualify as a typed paragraph target
  (`nested_roman_paragraph_label`).
- For a Roman mark that is also the next alphabetic label, require a
  contiguous predecessor / label / successor run in the flat labels.
  If there is no prior paragraph, or if the transition is unsupported
  by both immediate neighbors, the potentially ambiguous boundary is
  held (`ambiguous_roman_paragraph_boundary`). In the latter case,
  both sides of the boundary are held, without affecting intact
  later siblings.
- Raw occurrence uniqueness is checked **before** this guard, so a
  duplicate raw label is never made unique by filtering roles.
- The existing boundary and exact-anchor machinery remains unchanged
  for any scope that passes.

The contiguous-run guard is a conservative operational convention
for the existing flat representation, not a determination of legal
hierarchy. It can hold other legitimate but insufficiently encoded
paragraphs; they require better source-structure evidence rather than
guesses. It does not add a supported subparagraph grammar.

## Source-free regression controls

```sh
python -B scoped_replay.py --self-test
python -BOO scoped_replay.py --self-test
```

All previous 25 tests and six new tests passed in both modes.
The added controls use accepted extraction grammar; they preserve
plain a/b and contiguous h/i/j scope, keep Roman children within the
existing parent span, preserve unaffected sibling targets, retain raw
duplicate-label refusal, and enforce transaction rollback.

The baseline/candidate comparison confirms **nine** synthetic
transactions formerly applied (and modified text), but now leave the
entire transaction unchanged with a specific refusal:

| Synthetic case | Refusal reason |
| --- | --- |
| Nested i and ii replacements | Nested Roman is not a typed paragraph |
| Nested i unit deletion and insertion-after | Same nested-role refusal |
| h and i in h/i/ii/j | Ambiguous Roman/alphabetic boundary |
| h and i in h/i at end of text | Missing disambiguating successor evidence |
| Valid preceding edit followed by nested-i edit | Atomic rollback with nested-role refusal |

Removing only the nested-role refusal from the candidate causes five
assertion failures in both modes. Removing only the ambiguous-boundary
refusal causes four assertion failures in both modes. Neither omission
mutant is accepted.

## Exact historical compatibility

The 21 exact retained inputs, unchanged manifest and original evaluation
date are described in the [historical replay supplement](pdpa-overlap-historical-replay.md).
All 30 extracted operations and their dataclass representations remain
identical. Independent step-level comparison found 28 active scope
windows unchanged, including 11 paragraph windows, and both insertion
parent windows unchanged. A direct read-only scope diagnostic of
contiguous paragraph i in the retained section 48 input also agrees;
it is not a new replay operation. All attempted historical operation
outputs and statuses are equal: 28 applied and one blocked missing
anchor.

Both engines ran in normal and optimized modes using the exact
historical inputs and original date, 2026-12-09. All four reports equal
the untouched frozen report byte-for-byte, SHA-256
`68f44aebf0617d553a7bb3ed814acbde9e8b017fe9864d080643cecde46cc913`.
The independent normal and optimized metadata-only differential
receipts also matched exactly, SHA-256
`685a5165d35d5125b8f186fdb35585d56d437ea780d72ff019ee28f0eb0a44d7`.

The nine differences are synthetic tests, not nine legal discrepancies.
No corpus text, source authentication, legal effect, new Lean proof,
source hierarchy inference or production release claim is supplied.
