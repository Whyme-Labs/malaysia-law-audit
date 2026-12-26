# Commencement evidence: typed literal-start chain soundness

Research continuation of the existing v0.32 literal commencement
comparison. This supplement checks mathematical properties of a fixed
formal comparison model, not applicability of law, authoritative
commencement, jurisdiction, legal chronology, interval equivalence or
equivalence to the Python lexical parser.

## Kernel-checked comparison and chain properties

The 16 new theorems retain all previous formal definitions/theorems.

- `relation_reverse`: reversal swaps earlier/later and preserves each
  other status for arbitrary optional labels and the supplied alignment
  flag.
- `earlier_label_iff`, `same_label_iff` and `later_label_iff`:
  at supplied scope alignment, these statuses occur exactly when
  both optional starts are known, the temporal axes are identical,
  and the numerical relation holds. No cross-axis conversion.
- `relation_le_iff` and `relation_lt_iff`: nondecreasing or strictly
  earlier comparisons witness true scope alignment, two actual labels,
  equal axes and resolved starts with the exact relation.
- `ScopedLabel` is an intentionally synthetic wrapper of two literal
  Nat keys (principal and instrument), plus the optional existing
  `Label`. `scopedRelation` supplies the Boolean alignment condition
  to the existing comparator **only when both keys agree**. The
  `scoped_le_iff` and `scoped_lt_iff` theorems prove the witnessed
  key/axis/start guards. `scoped_le_transitive` and
  `scoped_strict_transitive` derive nondecreasing and strictly
  earlier endpoints, respectively, only through these guarded
  comparisons. Scope-key equality composes mathematically; an
  independently supplied alignment Boolean is not inferred.

```lean
theorem scoped_strict_transitive (a b c : ScopedLabel)
    (ab : beforeOrSame (scopedRelation a b))
    (bc : beforeOrSame (scopedRelation b c))
    (strict : scopedRelation a b = .earlier ∨ scopedRelation b c = .earlier) :
    scopedRelation a c = .earlier
```

- For arbitrary finite lists, `scoped_chain_pairwise` proves that
  adjacent nondecreasing keyed comparisons are equivalent to the
  pairwise guarded ordering across that list.
  `scoped_chain_endpoint` and `scoped_chain_strict_endpoint`
  prove the nondecreasing/strict literal comparison of the endpoints
  of any such path. The strict theorem requires at least one strict
  edge.

```lean
theorem scoped_chain_strict_endpoint (a b : ScopedLabel)
    (middle : List ScopedLabel)
    (chain : scopedChain (a :: (middle ++ [b])))
    (strict : strictEdge (a :: (middle ++ [b]))) :
    scopedRelation a b = .earlier
```

The two closed controls explicitly preserve the boundary: actual
Boolean alignment cannot be inferred from separate comparator outputs,
and a known ordered endpoint pair with an unresolved intermediate
label does not establish an ordered chain. A singleton/empty path is
vacuous, not evidence of resolved labels.

The model contains axis and start only. `same` means identical literal
start on one axis within the supplied scope; it does NOT imply identical
end, form, deemed status, full labels, effective date or period. The
Python implementation has more fields and uses ISO calendar dates and
assessment-year integers; the Lean model uses Nat abstractions. The
two-keys wrapper concerns equality of identifiers, not legal scope
identification or jurisdiction. The Python parser and legal/source
evidence retain their separate guards.

## Exact validation

Base audit commit `7aab3bfcff23a19f2e64503ee74fd47ddbb78bad`.
Old formal blob `3da136334f5a742c337fd462780f89db8533b159`;
extended `formal/CommencementEvidence.lean` blob
`d7977b4ddfd763862598594a5575a79c4bfcd88e`.
Official hash-verified Lean 4.24.0 Release, commit
`797c613eb9b6d4ec95db23e3e00af9ac6657f24b`, compiled the extended
file with exit 0, no warnings, 3.99 seconds elapsed. The 16 new
theorem dependencies use only Lean's standard axioms `propext` and
`Quot.sound`, or none (closed controls); no introduced axioms or
admitted proofs. The existing stack `commencement_evidence_lean_kernel`
already checks this file. No full-stack regeneration or workflow change.

Three synthetic comparator defects were tested on separate disposable
copies of the old and extended file:

| Model mutation | Original gate | Extended gate |
| --- | ---: | ---: |
| Return later for known starts 42,43 instead of earlier | exit 0 | exit 1 (9 errors) |
| Return later for equal known starts 42,42 instead of same | exit 0 | exit 1 (9 errors) |
| Return earlier for a present start 42 and missing counterpart instead of relative-event unresolved | exit 0 | exit 1 (20 errors) |

The general scope/axis guards in the prior proof remain unchanged.
These three specific omissions in the comparison behavior were not
detected by the prior finite examples.

## Independent bounded current-Python regression

The v0.32 exact Python engine blob
`06ff9a40002159205cfe7b8a067cae66e6ac5f10` and six dependency pins
are checked before module import by
`scripts/verify_commencement_literal_chains.py`. Existing 17
commencement self-tests passed in both modes. The new comparator
checker uses an independent typed expected comparator: native Date
values for consecutive synthetic calendar/financial dates, integers
for synthetic assessment years, and explicit separate missing/axis/
scope guards. Of the 18 labels, 14 are from synthetic parser cases,
one is an absent label and three are synthetic missing-start labels
for the direct comparison domain. The four exact synthetic key
pairs yield 72 scoped records. Every ordered pair was compared via
actual `start_relation`, all reversal properties checked; their
actual results supplied the exhaustive triple check.

| Status | Pair cases |
| --- | ---: |
| earlier_start_label | 68 |
| same_start_label | 100 |
| later_start_label | 68 |
| unresolved_label | 140 |
| incomparable_temporal_axes | 800 |
| relative_event_unresolved | 120 |
| scope_unaligned | 3,888 |
| Total | 5,184 |

All 373,248 ordered triples were examined, including 504
nondecreasing paths and 260 with a strict edge. All qualified
transitivity checks passed. Of 11,592 ordered endpoints with an
invalid or backwards intermediate bridge, 9,072 had a scope failure,
1,896 an axis failure and 336 a missing/relative-start failure; these
are **not** qualified paths. In 48 ordered pair cases, the actual
comparator returned same start for distinct metadata, another
explicit reminder that literal-start equality is not whole-label
equivalence. Normal and optimized metadata-only receipt SHA-256:
`2494125e5294cd0d115dab809c4a603baaa85b2ef8c21babb32b882875f6b5fb`.
A synthetic comment added only to a disposable engine copy caused
exit 2 with empty stdout in both modes before import.

```sh
lean --version
lean formal/CommencementEvidence.lean
python3 -B commencement_v32.py --self-test
python3 -B scripts/verify_commencement_literal_chains.py > chains.json
python3 -B -OO scripts/verify_commencement_literal_chains.py > chains-OO.json
cmp chains.json chains-OO.json
sha256sum chains.json
```

All comparison records are synthetic; no source corpus, legal documents
or raw material fetched or published. The finite Python evidence is
separate from the unbounded Lean theorem, and no current-law
classification, legal replay, effective-order or source promotion
results. `legal_replay_eligible=false`.
