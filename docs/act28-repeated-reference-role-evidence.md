# Act 28 s9(1)(b)(ii): named antecedent and repeated reference roles

This standalone check examines **three** distinct frozen missing-target
occurrence IDs in the [historical v0.30 screening inventory](https://github.com/Whyme-Labs/malaysia-law-audit/issues/37).
It does not add a case to the inactive-reference batch. The separate
75/77-ID receipt inventory remains unchanged.

The AGC English Act 28 reprint marked **as at 1 June 2014** begins the
nested branch on physical page 13. It continues on physical page 14,
below the running header, and ends before subsection (2). In the branch,
the first section 205 designator explicitly names the Companies Act 1965.
Three subsequent occurrences use the repeated label `said section 205`.
These three, not the first explicitly named occurrence, are the frozen
scanner candidates. The replay compares the entire printed branch with
the exact corpus line after normalizing only page headers and layout
whitespace. It maintains the first occurrence as a noncandidate control,
checks all four literal positions and preserves the three distinct IDs.

This is literal antecedent-role evidence in a dated publication, not a
finding that the named target is present, operative, applicable, or
correctly interpreted. Neither the frozen queue nor the historical
inactive-reference batch's 14/19 exact-source result changes.

## Exact inputs and replay

- [AGC English Act 28 reprint](https://lom.agc.gov.my/ilims/upload/portal/akta/outputaktap/16027_BI/ACT%2028%20-%20REPRINT%202014.pdf):
  486,527 bytes, 18 physical pages. SHA-256
  `365e1539914ea558ecb129f4aa590e08588fed7ac519f5e68da92fd2d75b2105`.
  This is the dated reprint, not the original Gazette or a representation
  of current law. The checked branch spans physical pages 13–14, with all
  four section designators on page 14.
- [Exact frozen corpus s9 file](https://github.com/lexifina/malaysia-law/blob/e2e0370cae38ddf8a944581bbabdbce4c56377a6/acts/1971/28-kootu-funds-prohibition/s-009.md):
  line 11, Git blob `efdbf45b72587fd72c7c67a7c5482abcd1b3c80d`;
  SHA-256 `a9b8fbdd172d9d55f7cd024a7aeedf7c34a1824baecc49f7507e08afa83ad346`.
  Export the unchanged bytes from the pinned revision with `git show`.
- The exact `reference-spans.json` and `reference-context-v30.json` metadata
  sidecars, using the [Act 860 guide's regeneration instructions](act860-schedule-row20-evidence.md#exact-inputs-and-replay).
  Their SHA-256 pins are respectively
  `1af83981c5168687cb9db14dc2d37109cdc800cdc7e783adc51f7ae5bea435fd`
  and `ae22b9c89ff9023ed9d16cb5566738b1e5641ea39083cb27c60954a13c4d6a6a`.

From the audit checkout, with Python 3.10+ and Poppler:

```sh
python3 scripts/replay_act28_repeated_reference_roles.py \
  --agc-pdf /path/to/act28-agc.pdf --corpus-s9 /path/to/s-009.md \
  --spans /path/to/reference-spans.json --context /path/to/reference-context-v30.json
```

Exit 0 emits only role metadata, three frozen IDs and their codepoint and
UTF-8 spans, and the separate named control. Expected receipt SHA-256:
`5ced9d88c4240a555573e4c015325a9e82b35d7dadf93928210775daddd57857`.
Mismatched pins, changed printed branch boundaries, different role rosters
or altered frozen review fields refuse with exit 2 and no receipt.
No CI or legal classification is changed. Keep PDFs, corpus files and
generated receipts out of Git.
