# Historical PDPA replay compatibility after overlap correction

Fresh replay of the frozen research manifest at its original evaluation
date **2026-12-09**, not a fresh statement of current law. The prior
overlap-qualification note accurately recorded the absence of seven
pre-edit inputs at that earlier check. This supplement records their
subsequent exact recovery and full replay; it does not change the
historical report, classify legal effect, or authenticate the corpus.

## Input identity

The historical pre-edit source revision is
[`839630f31d115aa5301710725bbfef2789e509d6`](https://github.com/lexifina/malaysia-law/tree/839630f31d115aa5301710725bbfef2789e509d6/personal-data-protection-act).
The seven exact files were retrieved individually via the authorized
GitHub repository connector at that revision. The seven amendment
inputs at `e2e0370cae38ddf8a944581bbabdbce4c56377a6` and seven expected
inputs at `763e481f6259f125df279cb726e1fbeea82456ef` were already retained
as exact Git blobs. Their manifest role and byte identity were preserved
(no current-text or other-edition substitutes). Each of all 21 raw inputs
matched its original Git-object SHA both via the independent blob header
calculation and actual `git hash-object --stdin`.

Recovered historical old/pre-edit roles (metadata only):

| Section | Path at pinned old revision | Bytes | Git blob SHA-1 | SHA-256 |
| --- | --- | ---: | --- | --- |
| 5 | `personal-data-protection-act/sec-005.md` | 709 | `b93aa98dfb9f03c2abe07fa99e4256be02da6a4d` | `100037f208934b8cfe6cee49d08673f95163d0f58346d968e39db35f3cc72e64` |
| 9 | `personal-data-protection-act/sec-009.md` | 1367 | `3404e228ea8e16f5e4788e44c40e231a99aa6e99` | `316828955d799449c6317c09d672d516327678f75c0742faa86baba593829f88` |
| 21 | `personal-data-protection-act/sec-021.md` | 1466 | `b62885b6b19a206feef1f2200eb2ad4565fc2259` | `496617329ed8c0621aa586609d8c7021652eef57cdee89457bc84f0e0193c49b` |
| 48 | `personal-data-protection-act/sec-048.md` | 2077 | `3cd07bc51879d492981fac4c775f550e2ec8f2c7` | `a758a6d8eeb1e22da35f3d365eaf87a95251874ad8fe18df4a5d4cc284200e64` |
| 67 | `personal-data-protection-act/sec-067.md` | 375 | `a6909a591ae4850e2a8ebdab101a97932fc78e7c` | `3949d854ab85d250312e911f8a50fe4682f7de1cdbcbdb9821ab51fe7996bdb1` |
| 129 | `personal-data-protection-act/sec-129.md` | 3343 | `9cbced453cb0a08452105735b8cac5fc607934b8` | `11be5444101d6829fee1b454e27a9a13e032310911a256f83280753e844050c3` |
| 136 | `personal-data-protection-act/sec-136.md` | 984 | `c895e57459cd48c1e4d7da7ffa46a01b92dbe86d` | `83cbdb9dc476e4ad87172bd94ec533f041b9a644cd1e4f7cd66e9637e8cadf2a` |

## Reproduce offline

Use exact files from authorized checkouts or retained sources, with the
manifest-specified cache names and roles. No source text is imported
into this repository by the wrapper. Save the two engine revisions to
separate local files, and retain the pinned manifest and report.

- Baseline main `ae26c1d3af9ac68e44dbb5106cdc2b5aef465dd4`,
  `scoped_replay.py` blob `3656d5ef5c28de8fd8bdbd66bc427c0cba70ebf7`.
- Corrected main `e5db43cbd526428fbb163938068547d8627a530a`,
  `scoped_replay.py` blob `4ab9000a1459a0dbfdf80d16f4ba196b95e01f14`.
- `replay_manifest.json` blob `e1d650a30680c05f932522a5f279bca50b4eb425`.
- Frozen `replay_report.json` blob `3f8cba8b9288ebc39705772bd57dc458226b4356`.

The wrapper is read-only with respect to these inputs and uses temporary
output paths. It rejects any mismatched engine, manifest, report or
one of the 21 input role bytes before replay. It runs both engines
under isolated normal and optimized Python modes and requires each
complete report to be **byte-identical** to the frozen one.

```sh
python -B scripts/verify_pdpa_overlap_replay.py \
  --baseline-engine /local/baseline/scoped_replay.py \
  --corrected-engine /local/corrected/scoped_replay.py \
  --manifest replay_manifest.json \
  --frozen-report replay_report.json \
  --cache /local/private-exact-inputs
```

The same wrapper can be run under `python -BOO`. The receipt includes
hashes and sizes of all 21 role-specific files, not their contents.

## Actual result

Each of these four complete output files was byte-identical to the
historical frozen report, with SHA-256
`68f44aebf0617d553a7bb3ed814acbde9e8b017fe9864d080643cecde46cc913`:

- baseline normal and optimized;
- corrected normal and optimized.

| Historic metric | Reproduced value |
| --- | ---: |
| Applied cases | 6 |
| Blocked cases | 1 |
| Exact comparison matches | 5 |
| Editorial tombstone-only comparisons | 1 |
| Not compared | 1 |
| Extracted operations | 30 |
| Executed operations | 28 |
| Missing-anchor mutants detected | 21 / 21 |
| Duplicate-anchor mutants detected | 21 / 21 |

The wrapper's normal and optimized stdout was also byte-identical,
SHA-256 `7079aa36eb22095e27790e1dd88ab68a81233376f8e3a7deb512744eba6038c7`.
Two wrong-role negative controls, each in both modes, refused with
exit 2 and empty stdout: swapped old/expected section 5 bytes
(`blob mismatch: 5:old`), and swapped baseline/corrected engine
(`blob mismatch: baseline engine`).

This establishes compatibility of the narrow overlap change with the
existing historical seven-case pilot and preserves its historical
blocked/comparison distinctions. The 27 corrected false unique edits
in the separate bounded synthetic test are not findings about these
seven legislative cases. No added Lean theorem, legal advice,
commencement determination, authentic-text or production release
claim follows from this replay.
