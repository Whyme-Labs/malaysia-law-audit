# Scoped content: unbounded fixed-pattern Lean projection

Research supplement to [v0.36](scoped-content-v36.md) and the independent
[locality certificate](scoped-content-locality-certificate.md). On 26 December
2026, the official pinned Lean 4.24.0 kernel checked an extension of the
existing finite model. This is a theorem about a fixed exact-token edit in
the Lean model, not proof of arbitrary natural-language tokenization or
Python code equivalence, not source authentication or legal reconstruction.

## What was proved

Token IDs 0, 1, 2, 3 represent the four recorded literal tokens; any other
natural number is an unrelated token. As before, the fixed old phrase is
`[0,1]` and the fixed new phrase is `[2,3,1]`. The new count scans *every*
start position on a finite list; unlike the original specialized `hits`,
it does not skip ahead on a match.

The unbounded proof extends `formal/ScopedContent.lean` without changing
any prior definitions or theorems. New results include:

- `old_start_preserved` and `new_start_preserved`: each start in the
  unchanged left context has identical membership before and after the edit.
- `old_count_replacement` and `new_count_replacement`: induction on
  arbitrary finite left contexts, with arbitrary right contexts, gives the
  exact old count decrease of one and new count increase of one after the
  specific replacement. No maximum context length or bounded alphabet
  search is assumed. The `unique_anchor_count_projection` specializes the
  delta to the accepted count pair `(0,new+1)`.
- `hits_eq_count`: the original scanner is equivalent to counting all
  distinct starts for this exact old phrase.
- `rewrite_split`: given a positive old count, the actual Lean rewrite
  has a decomposition into an unchanged left and right context and the
  declared replacement.
- `unique_edit_projection`: accepted edits and all non-unique/absent
  anchors have identical optional count results under the independent
  count model.
- `scoped_count_projection`: for every target index and finite list of
  token rows, including an out-of-range target, the existing scoped model
  commutes with projection to the count model:

```lean
theorem scoped_count_projection (target : Nat) (rows : List (List Nat)) :
    (scopedEdit target rows).map (List.map countRow) =
      countEdit target (rows.map countRow)
```

This strengthens the previous finite witness set with a universal theorem
over the stated Lean domain. It does not identify actual law section keys,
model chronology, authenticate source observations, or imply full-text
equality from count equality. The existing Python and Lean models are
separate implementations; the historical Python locality certificate and
full-token oracle remain independently useful. `legal_replay_eligible=false`.

## Exact validation

Base audit commit: `d4caacdafaa399313b741d7e6202a6db93acb499`.
Original formal file blob: `3efaf864b8d316689cedc930682c48bbfe6c4f9a`.
Extended formal file blob: `9f6711368edf02589d1c60868fa4a30e96c7b0fc`.

Official [Lean release](https://github.com/leanprover/lean4/releases/tag/v4.24.0):
Linux x86_64 archive 459,625,674 bytes, SHA-256
`b14f5e5159219dd1a1956c3b806813319f5e94ccd5bdfd56f54520609a5bb5ec`,
verified before extraction or execution. The executable reported version
4.24.0, x86_64-unknown-linux-gnu, commit
`797c613eb9b6d4ec95db23e3e00af9ac6657f24b`, Release.

The original and extended formal files compiled successfully with exit
code zero. The existing `scoped_content_lean_kernel` stack gate already
executes this file; no change to the gate or CI configuration is necessary.
The full research stack was not rerun locally. From the checkout:

```sh
lean --version
lean formal/ScopedContent.lean
python3 -B scripts/verify_scoped_content_locality.py > locality.json
python3 -B -OO scripts/verify_scoped_content_locality.py > locality-OO.json
cmp locality.json locality-OO.json
sha256sum locality.json
```

The independent Python receipt was unchanged:
`eea7d7c264e23d7b1f57d7f127f44fdd98c5dbfcd8635cd859d9944a00f25eaa`
in both normal and optimized modes. This is finite regression evidence
(961 context pairs, 2,883 longer cases and 18 adversarial controls), not
the basis of the universal Lean result.

For the six core new theorems, `#print axioms` in a disposable copy of
the file reports only Lean's standard `propext`, `Classical.choice`,
and `Quot.sound`; no admitted proof or introduced axiom.

Three extra synthetic mutants illustrate the stronger gate. In disposable
copies of the original and extended files only, insert these alternatives
at the stated location, one at a time:

| Model mutation | Original gate | Extended gate |
| --- | ---: | ---: |
| Add `\| 99 :: _ => 0` to `hits`, immediately after its literal match | exit 0 | exit 1 (1 error) |
| Add `\| 99 :: xs => 99 :: xs` to `rewrite`, immediately after its literal match | exit 0 | exit 1 (2 errors) |
| Add `\| 42, _ => none` to `scopedEdit`, immediately after the empty-row case | exit 0 | exit 1 (3 errors) |

The original finite examples therefore missed these three deliberate
errors, while the respective extended general proofs rejected them.
All candidate source files are unchanged by the mutation checks.
