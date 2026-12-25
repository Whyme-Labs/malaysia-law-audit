# Scoped replay: preserve explicit end-of-paragraph qualifiers

Narrow implementation qualification from main
`7005059dd1bb60324bc2f33cc03dbf67f46c2542`, baseline
`scoped_replay.py` blob `4ab9000a1459a0dbfdf80d16f4ba196b95e01f14`.
The candidate blob is `844564844244b1a3ec7c58ec5ee3e381e94f196e`.

## Defect and conservative correction

A supported nested grammar for substituting a full stop for a specified
word or words at the end of a paragraph discarded the positional
qualifier when constructing a normal replacement operation. In a
synthetic paragraph `(a) red old words.` with a unique literal anchor
`old`, the former engine accepted an instruction constrained to the
paragraph end and returned `(a) red . words.`. An ordinary unrestricted
word replacement is a different instruction.

The extracted positional operation now carries
`at_paragraph_end=True`; the default is `False` so all old constructor
positions and ordinary operations retain the previous semantics. The
operation kind remains `replace`, preserving the historical trace
schema. After the existing exact literal, boundary and whole-scope
unique-anchor checks, its match must end at the end of the selected
paragraph excluding trailing whitespace. Punctuation is not stripped.
Existing trailing whitespace and sibling text remain unchanged.
Multiple occurrences in the same paragraph remain blocked even when
one is terminal; no previously ambiguous search is widened.

Both supported “at the end of the paragraph” directives (replacement
and append) require an explicit resolved paragraph leaf. When that
qualifier is unsupported because only a subsection or wider scope was
supplied, extraction rejects the unit. The direct operation boundary
also fails closed on a positional replacement or append without a
paragraph leaf. Existing scoped append semantics are unchanged.
Language filtering, scope resolver, scanner, legal interpretation
and replay dates are not changed.

## Source-free regression qualification

```sh
python -B scoped_replay.py --self-test
python -BOO scoped_replay.py --self-test
```

The previous 19 tests and all six new tests passed in both modes.
New cases cover actual accepted extraction grammar, distinct ordinary
and positional replacement, nonterminal anchor refusal, terminal
punctuation and trailing whitespace (including CRLF), preservation
of sibling text, missing and repeated anchors, refusal of an
end-of-paragraph directive lacking a paragraph leaf, positive scoped
append, and transaction rollback after a prior successful operation.

Three independent omission mutants, each run with both Python modes,
failed only assertions (exit 1): remove the terminal-match test,
three failures; accept end directives during extraction without a
paragraph leaf, two failures; remove the application-level paragraph
leaf guard, one failure.

## Exact historical compatibility

The role-specific 21 input blobs were recovered and qualified in the
previous [historical replay supplement](pdpa-overlap-historical-replay.md).
The immutable manifest blob is
`e1d650a30680c05f932522a5f279bca50b4eb425`, and frozen
report blob `3f8cba8b9288ebc39705772bd57dc458226b4356`, evaluated
2026-12-09. No source bytes are redistributed here.

Independent extraction comparison on all seven pinned amendment blobs
found 30 operations with identical pre-existing fields. The intentional
dataclass representation delta is the new Boolean on each operation:
29 false, one true. The true role is the historical section 129 case,
operation index 5 (zero-based), subsection 3 / paragraph g, a replacement
with a four-character anchor. Its retained scoped input contains exactly
one literal/boundary-qualified start, ending at the trimmed paragraph
boundary. The append operation has explicit paragraph scope.
Step-by-step outcomes and intermediate text are identical for the
29 executed/attempted operations: 28 applied and one blocked
(`missing_anchor:0`), with the remaining operation not attempted.

Both the baseline overlap-corrected engine and this candidate were
run against the same 21 exact private inputs with both Python modes:

```sh
python -B /local/engine/scoped_replay.py --manifest replay_manifest.json \\
  --cache /local/private-exact-inputs --as-of 2026-12-09 --output /local/report-B.json
python -BOO /local/engine/scoped_replay.py --manifest replay_manifest.json \\
  --cache /local/private-exact-inputs --as-of 2026-12-09 --output /local/report-BOO.json
```

All four reports equal the frozen report byte-for-byte (SHA-256
`68f44aebf0617d553a7bb3ed814acbde9e8b017fe9864d080643cecde46cc913`).
The historical six applied, one blocked, five exact matches, one
editorial tombstone-only comparison, one not-compared case, and
42/42 mutation detections are unchanged. The independent local
extraction/intermediate-step receipt was byte-identical between modes
(SHA-256 `084f77caac8e4f82a3b447ae6ec97ddf34b7d3441a1fc869bf93b6625cd2c172`).

The earlier overlap-compatibility wrapper still pins its historically
qualified engines; this separate qualification does not rewrite it.
This regression is based on synthetic counterexamples and one observed
existing grammar role, not a new legal discrepancy, Lean proof,
authentic-law reconstruction, commencement or production release claim.
