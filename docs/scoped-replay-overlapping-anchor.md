# Scoped replay: overlapping literal anchors are ambiguous

Source-free implementation regression, baseline research commit
`ae26c1d3af9ac68e44dbb5106cdc2b5aef465dd4`. The historical
`scoped_replay.py` blob is `3656d5ef5c28de8fd8bdbd66bc427c0cba70ebf7`.
This is the scoped English Markdown patch engine, not the v0.36
fixed-pattern token engine or its separate locality certificate.

## Defect and narrow change

For a synthetic subsection containing three successive instances of
the same word, a literal two-word anchor can start at two positions.
The old `re.finditer` enumerated only disjoint spans, incorrectly accepted
one hit and changed the text. The same ambiguity applies to replacement,
deletion, and insertion after the anchor. The fix retains the exact
escaped regex and the existing boundary convention, but restarts its
search at the preceding match's start plus one. Each possible matching
start position is counted once, including overlaps; a transaction edits
only when exactly one such start exists. Missing and ambiguous anchors
still return unchanged text, including rollback of any preceding
operation in the same transaction.

No new grammar, fuzzy matching, scope resolver, scanner, Unicode
normalization, effective-date inference, or legal classification has
been introduced. The narrower matching rule does not authenticate law.

## Tests

Run from the candidate checkout:

```sh
python -B scoped_replay.py --self-test
python -BOO scoped_replay.py --self-test
```

All 13 pre-existing tests and six new regression tests passed in both
modes. The new tests exercise all three exact-word operation kinds via
the extraction and replay entry points, Unicode and literal regex
metacharacters, valid/invalid word boundaries, preserved sibling text,
and atomic rollback. Restoring only the old disjoint matcher in the
candidate causes ten test/subtest failures in both modes (exit 1),
including all three operation types, five literal anchors,
rollback and the finite oracle.

The independent finite `startswith` oracle enumerates every text of
lengths zero through four and literal pattern of lengths one through
two over five characters (23,430 synthetic pairs): 2,656 unique,
453 ambiguous, 20,321 missing. The reference boundary predicate
preserves the existing convention: a boundary is required at an
alphanumeric anchor edge, with Unicode alphanumerics and underscore
counted as word characters.

The baseline/candidate comparison on those same synthetic pairs found
30 differences: 27 false unique edits now rejected as two-hit
ambiguities; three two-hit ambiguities now correctly report three
hits. All 30 candidate results preserve the original text. No other
observed results changed. Normal and optimized receipts were
byte-identical (SHA-256
`829a159ded5451cdf157dc247c72251a244698aca844b6582df8d1ac4f3025b4`).
These are not 27 or 30 findings about actual legislative rows.

## Historical PDPA replay boundary

The unchanged frozen manifest and report Git blobs are respectively
`e1d650a30680c05f932522a5f279bca50b4eb425` and
`3f8cba8b9288ebc39705772bd57dc458226b4356`. The retained corpus at
`e2e0370cae38ddf8a944581bbabdbce4c56377a6` contains all seven exact
amendment and seven exact expected-result blobs. Re-extraction and
classification are identical on the seven amendment blobs, totaling
30 operations. None of the seven old/pre-edit blobs is present locally
(their pinned source revision begins `839630f31d11`); the full historical
PDPA replay therefore **has not been re-run** in this qualification.
The historical report remains unchanged, and a fresh end-to-end
replay requires the exact old/pre-edit inputs with their original
manifest hashes. No law-text bytes are redistributed by this supplement.

The Lean kernel for v0.36 is unchanged. These are executable Python
regressions and a finite differential test, not a new Lean theorem,
full-text legal replay, or legal determination.
