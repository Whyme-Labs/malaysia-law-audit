# Fixed-pattern locality certificate for scoped content v0.36

Refs #49 and [v0.36 scoped content](scoped-content-v36.md). The existing
Python oracle exhausts length 0–6 over the fixed alphabet; the prior Lean
file checks finite examples and a sibling-preservation identity. This
standalone research certificate addresses a narrower unbounded-length
**count-projection obligation**, using a mathematical decomposition and
finite exhaustive boundary classes. It is not a newly compiled Lean proof,
a proof of every Python input shape or arbitrary phrase substitution, or
legal text authentication/reconstruction. The existing engine, tests,
manual observations, chronology axes and legal-replay hold remain unchanged.

The exact engine verified from audit main
`4b462ecd5f0c18b317e7f8be8de68fe5d2d99129` is
`scoped_content_v36.py`, Git blob `b05e928682060bf359af156d4142064de88439a7`.
All new contexts are synthetic; only the two already recorded exact token
patterns are used. No source PDF or corpus text is accessed by this checker.

## Mathematical lifting argument (explicit assumptions)

Let `O=(an, operator)` and `N=(a, takaful, operator)` be the two **fixed**
nonempty exact-token patterns. A token sequence is a finite tuple of tokens
with ordinary exact equality; there is no natural-language tokenization,
stemming, overlapping edit selection, fuzzy matching or text correction.
For a nonempty pattern `P`, let `C_P(S)` count all contiguous occurrences
by their distinct start position, **including overlapping occurrences**.
An accepted single scoped edit selects a unique `O`, writing the original
row as `L ++ O ++ R` and the edited row as `L ++ N ++ R`, where `L` and
`R` are arbitrary finite token sequences. Rejected missing/ambiguous
anchors never reach this case.

For any nonempty middle block `M`, partition the occurrence intervals
`[i,i+|P|)` in `L ++ M ++ R` into three disjoint classes: wholly in `L`,
wholly in `R`, or touching `M` (overlap of the interval with the middle
block). These exhaust every occurrence because `M` is nonempty. With
`T_P(L,M,R)` the touching count,

```
C_P(L ++ M ++ R) = C_P(L) + C_P(R) + T_P(L,M,R).
```

Each touching start satisfies `i < |L|+|M|` and `i+|P| > |L|`.
Therefore a touching occurrence can use at most `|P|-1` tokens of `L`
and at most `|P|-1` tokens of `R`. Trimming the left side to its suffix
and the right to its prefix of that length induces a bijection on touching
occurrence intervals (translate the starting index by the removed left
length). Matching and multiplicity stay exact; occurrences wholly in the
unchanged sides cancel when comparing the two versions. This is independent
of the lengths of `L` and `R` and works for overlapping occurrences.

Here `max(|O|,|N|)-1 = 2`. Each context is represented by a length 0, 1 or
2 suffix/prefix; every token outside the four literal tokens is equivalent
for comparisons against `O` and `N` only. The five-symbol equivalence
alphabet yields `1+5+25 = 31` classes per side, or exactly 961 context pairs.
For all 961 the independent enumeration finds the same touching tuple:

| Before O | Before N | After O | After N | Context pairs |
| ---: | ---: | ---: | ---: | ---: |
| 1 | 0 | 0 | 1 | 961 |

Consequently, **for these fixed patterns** and one actual replacement,
`C_O` changes by −1 and `C_N` by +1 for arbitrary finite context lengths.
The decomposition and exhaustive finite witness table justify lifting beyond
an empirical maximum input length. For the accepted unique-anchor case,
the original old count is one, hence the result projects to `(0,new+1)`.
For absent scope, missing anchor or ambiguous anchor, the pinned engine
refuses without applying an edit; the scoped count projector has the same
status on these canonical states. The unchanged scope key is the only
assignment in its accepted path. This argument does not prove the
implementation for arbitrary container types or caller-selected patterns,
nor does it authenticate any legislation or resolve chronology.

## Independent controls and the projection's blind spot

The checker independently enumerates every start, partitions intervals,
verifies locality and compares the exact output against the engine and its
existing oracle. It checks 961 local engine cases (900 applied, 61
ambiguous), plus 2,883 longer synthetic cases (900 applied, 1,983
ambiguous) with distant OLD/NEW occurrences, distinct outside tokens, and
unchanged sibling keys across sections/instruments. The latter contain
11,532 touching-count crosschecks; they are implementation regressions,
not the argument's universal lift.

Eighteen additional adversarial controls cover overlapping-pattern count
accounting; incorrect neighbourhood radius (a length-3 overlapping pattern
with three occurrences touching a one-token block loses matches at radius
one or zero); replacement omission/duplication, wrong or non-contiguous
connector tokens, scope and global sibling mutants. The generic overlap
witness also demonstrates why the fixed delta does not apply to arbitrary
phrase maps. A particularly important counterexample: substituting `N`
plus an unrelated token preserves the count delta, yet changes full token
output. The existing token-level oracle distinguishes it; a count-only
projection cannot. Never promote agreement on counts to full-text equality.

## Reproduce

With Python 3.12.16 in the existing audit checkout:

```sh
PYTHONDONTWRITEBYTECODE=1 python3 -B scripts/verify_scoped_content_locality.py > locality.json
PYTHONDONTWRITEBYTECODE=1 PYTHONOPTIMIZE=2 python3 -B -OO scripts/verify_scoped_content_locality.py > locality-OO.json
cmp locality.json locality-OO.json
sha256sum locality.json
```

Actual metadata-only stdout SHA-256
`eea7d7c264e23d7b1f57d7f127f44fdd98c5dbfcd8635cd859d9944a00f25eaa`.
Context certificate fingerprint SHA-256
`015c61f4919a5cdca119a026614154d8c5bc7d3927bf4a495d8f9e6ac24e3425`.
Normal/optimized output identical; all checks passed. Independent V8
enumeration also produced the same 961 signatures with zero disagreement.
The unchanged existing five Python scoped-engine self-tests passed in both
modes; a separate harmless comment added only to a disposable copy of the
pinned engine caused refusal (exit 2, no stdout) in both modes. No Lean
compiler or new Lean-kernel claim; no CI gate changed. No raw source,
corpus or generated receipts distributed; `legal_replay_eligible=false`.
