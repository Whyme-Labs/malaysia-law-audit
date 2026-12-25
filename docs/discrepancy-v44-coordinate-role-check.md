# v0.44 discrepancy certificates: exact coordinate and capture-role binding

Verifier-only regression for the evidence contract in issue #56, from
research main `0d499fe6d1a242bc592f0e1ca2e658ac875c7236`.
Baseline `discrepancy_certificates_v44.py` Git blob
`e377945ea6e8d2361e38fd10241578aeb42a6d23`; corrected blob
`51ad05b037d7e2ed1df1372364677e211ddbae40`.

## Exact-source witness

Pinned corpus `e2e0370cae38ddf8a944581bbabdbce4c56377a6`,
`acts/1982/274-finance-no-2/s-018.md`, Git blob
`4c0e4a298fcffbedde91624cd0ec6503045e2fa1`, source SHA-256
`86eb7517a2c862cbe6fc60d73ff67366003a78305266e2ef2df1097558025be7`.
Line 1 has the same literal section identifier, 18, in two different
capture roles. The target span is `[35,37)` and the amending-section
span is `[10,12)` in both codepoint and UTF-8 byte coordinates.
The baseline verifier accepted all of the following counterexamples
because their literal substrings were identical:

| Codepoints | UTF-8 bytes | Result after correction |
| --- | --- | --- |
| 35–37 | 10–12 | Coordinate mismatch; refuse |
| 10–12 | 35–37 | Coordinate mismatch; refuse |
| 10–12 | 10–12 | Wrong capture role; refuse |

The genuine target passes. These are metadata mutations of a pinned
witness, not additional legislative discrepancies.

## Scope of change

The generic span verifier now requires an in-bounds integer line,
integer coordinates and the exact UTF-8 byte positions derived from
the specified codepoint boundaries. Equality of substring bytes and
canonical identifier is still checked. The screening-row verifier
separately binds each heading and resolved body span to its original
target capture on the specified first heading/first body line. It
checks the captured role coordinates independently of the span builder,
using the already supported patterns; no new grammar or inference is
introduced. Integer line-role metadata cannot be aliased by booleans
or floats.

The existing screen generator, source pins, classifications, literal
mismatch certificates, and legal-review flags are unchanged. This
checks line/offset metadata in the decoded source lines, not new
physical PDF page evidence or authenticated legislative text.

## Qualification

```sh
python -B discrepancy_certificates_v44.py --self-test
python -BOO discrepancy_certificates_v44.py --self-test
```

Seven prior and four added tests passed in both modes. Controls cover
equal-number heading-role swaps, Unicode body text with different
codepoint and byte positions, wrong capture role even when both
coordinates agree, zero/negative/out-of-range/noninteger line values,
later duplicate lines, heading/body line-role aliases, and unresolved
heading or missing resolved-body evidence. Omission mutants separately
remove coordinate, capture-role, or row line-role guards; they fail
respectively 4, 3, and 5 assertion controls in both modes.

The complete v0.44 **literal screening stage** was independently run
with both versions and both Python modes against the clean exact
corpus revision, using the existing `Sources` and `scan` entry
points. Every emitted row and literal mismatch certificate was
identical across the old and new implementation:

| Metric | Reproduced value |
| --- | ---: |
| Instruments screened | 379 |
| Files screened | 5,942 |
| Supported heading rows | 3,438 |
| Address matches | 2,800 |
| Address mismatch review | 1 |
| Direct body target unresolved | 637 |
| Literal mismatch certificates | 1 |

Canonical full-row SHA-256:
`6419ffc52a9dcfb0887c0142f77866ede51bf695dfc60926a9826aa8b9bf2fb6`.
Canonical literal mismatch certificate list SHA-256:
`4a44405f983ab6405bb881aff4527d03b1dc1378c879d48e6a073d728093f653`.
Normal and optimized local differential receipts are byte-identical
(SHA-256 `4aaaebddc220e89f1f529216fb5140c2005698272b884e65044373d73374702f`).

The full historical v0.44 CLI report and separate reviewed source-case
certificate bundle were not rerun against its required v0.40 triage
artifact, which was not retained in this workspace. This qualification
covers the whole exact literal scan, not a fresh full pipeline or Lean
kernel run. It does not modify the historical report, redistribute
corpus text, authenticate legal effect, or promote a legal conclusion.
