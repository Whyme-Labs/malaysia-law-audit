# Scoped content: exact token rows and complete refusal

Research continuation of the [fixed-pattern Lean count projection](scoped-content-lean-locality-2026-12-26.md).
The new theorem is more specific than a count match: it characterizes
the actual output of the existing Lean model, with its complete row
and token context, and its refusal conditions. This remains a formal
model of a fixed exact-token operation, not a proof about natural-language
tokenization, legislation, source authenticity, chronology, or legal effect.

## Kernel-checked exact output contract

The new proof keeps every previous definition and theorem unchanged.

- `rewrite_at_unique_split`: with the exact declared old phrase and one
  occurrence, the actual rewrite substitutes the exact new phrase and
  preserves every token of both contexts.
- `unique_edit_exact`: the actual unique-edit model returns an output
  **if and only if** it has an unchanged left and right token context
  around that one replacement.
- `scoped_edit_shape` and `scoped_edit_exact`: for every target index and
  arbitrary finite input/output lists of token rows, success is precisely
  an unchanged list of rows before the target (its length is the target
  index), an unchanged list of rows after it, one exact old-phrase
  occurrence in the target row, and an exact new-phrase substitution
  in that row.

```lean
theorem scoped_edit_exact (target : Nat) (rows output : List (List Nat)) :
    scopedEdit target rows = some output ↔
      ∃ before after : List (List Nat), ∃ left right : List Nat,
        before.length = target ∧
        rows = before ++ (left ++ [0,1] ++ right) :: after ∧
        countStarts oldStarts (left ++ [0,1] ++ right) = 1 ∧
        output = before ++ (left ++ [2,3,1] ++ right) :: after
```

- `scoped_edit_reject_iff`: refusal occurs **if and only if** the target is
  out of range or its exact old-phrase count is not one. This is an
  optional-result theorem; it does not claim to distinguish refusal labels.
- `scoped_edit_length` and `scoped_edit_other_row`: every accepted result
  preserves row count and every non-target optional row lookup, including
  an out-of-range non-target lookup.

The two additional Lean controls, `count_blind_wrong_sibling` and
`count_blind_sibling_swap`, demonstrate why this stronger contract
matters. Changing an unrelated token in a sibling or swapping two
different siblings with equal counts preserves **every count projection**
but produces a different complete output. Both controls are checked
by kernel reduction, not assumed.

## Exact validation

Base audit commit: `f0ad91a843a80fe137f10ce8d72796abde644154`.
Base formal file blob `9f6711368edf02589d1c60868fa4a30e96c7b0fc`;
extended formal file blob `74ed59fe7fcbbe74df63830d8a96dbe07b0324e0`.
Existing engine blob unchanged:
`b05e928682060bf359af156d4142064de88439a7`.

The exact verified Lean 4.24.0 Release, commit
`797c613eb9b6d4ec95db23e3e00af9ac6657f24b`, compiled the extended
file in 2.44 seconds elapsed with exit 0 and no warnings. The existing
`scoped_content_lean_kernel` gate checks the same file. No stack or CI
configuration changed, and the full stack was not rerun locally.
The nine new theorem dependencies checked with `#print axioms`
use only Lean's standard axioms or none (the two finite controls have
no axioms); no introduced axioms or admitted proofs.

The independent `scripts/verify_scoped_content_exact_rows.py` bounded
Python checker enumerates 20 declared synthetic row shapes, zero to
three rows, regular and two out-of-range target indices, plus target
42. The independent expected output uses explicit matching split
construction, not the actual substitution function. The actual
specialized Python engine is exact-blob-pinned. This is a bounded
regression of a separately implemented program, not a kernel proof of
the Python program or of equivalence to arbitrary inputs.

Results: 8,421 row lists and 50,083 target cases:

| Status | Count |
| --- | ---: |
| applied | 7,446 |
| missing_scope | 25,263 |
| missing_anchor | 16,133 |
| ambiguous_anchor | 1,241 |

All 14,640 non-target row checks, all complete output/status/rollback
checks, and both count-blind wrong-output controls passed.
Normal and optimized Python receipts were byte-identical,
SHA-256 `093a421b41f6d650ba54b188c9b55fc942936c422e8ae132af9d20c0b60a0588`.
A harmless synthetic comment added only to a disposable engine copy
caused refusal (exit 2, no stdout) in both modes before module import.

Reproduce from the existing checkout:

```sh
lean --version
lean formal/ScopedContent.lean
python3 -B scripts/verify_scoped_content_exact_rows.py > exact-rows.json
python3 -B -OO scripts/verify_scoped_content_exact_rows.py > exact-rows-OO.json
cmp exact-rows.json exact-rows-OO.json
sha256sum exact-rows.json
```

All contexts are synthetic and the only literal patterns are the two
already recorded fixed phrases. No source corpus or PDFs are accessed
by these checks. Python uses typed scope keys while the proof uses
row indices; the correspondence in the checker is restricted to the
explicit unique synthetic row keys. No production promotion,
source/chronology promotion or change to `legal_replay_eligible=false`.
