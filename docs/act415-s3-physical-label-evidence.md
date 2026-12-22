# Statistics Act 1965 (Act 415), section 3: physical labels

This optional source check supports the layout evidence in [#179](https://github.com/Whyme-Labs/malaysia-law-audit/issues/179). It does not change the corpus, recover scanner labels, or establish any legal effect.

Download the [DOSM PDF](https://www.dosm.gov.my/uploads/publications/20220316104432.pdf), Statistics Act 1965 (revised 1989), to a local file. The pinned copy is 47,960 bytes, SHA-256 `830e7e6d7cd52b8d8dbc9f37299da6abcd8d446b8404e51351819a40753055bf`.

    python3 -B scripts/replay_act415_s3_label_evidence.py act415.pdf
    python3 -B -m unittest discover -s scripts -p 'test_replay_act415_s3_label_evidence.py'

The check uses Poppler's `pdftotext -layout` on **PDF page 5** (not a printed-page assertion). It delimits section 3 before section 4, checks opening labels 1–4, and distinguishes the opening subsection (3) from the inline reference to subsection (2). Subsection (4) has its own inline references to both labels. The control that wraps the inline (2) to look like a fresh physical label is rejected, not repaired. This is a one-PDF locator check, not an assertion that the DOSM bytes match the corpus extraction source.

## Separate AGC 2006 reprint and corpus whole-section replay

For [#183](https://github.com/Whyme-Labs/malaysia-law-audit/issues/183), the
[AGC reprint](https://lom.agc.gov.my/ilims/upload/portal/akta/LOM/EN/Act%20415.pdf) is a distinct input from the DOSM PDF. Its
cover gives the amendment cutoff as 1 January 2006. In the AGC reprint,
[physical page 6](https://lom.agc.gov.my/ilims/upload/portal/akta/LOM/EN/Act%20415.pdf#page=6) contains the complete section 3
and the section 4 boundary.

The whole of section 3 matches the pinned corpus after normalizing layout
whitespace. On p6, the true opening of (3) contains a reference to (2).
A later line starts with (3) because the reference list in (4) wraps there.
The pinned corpus also wraps that reference; the separately pinned DOSM p5
layout above keeps the list inline. Do not use the DOSM label rule as the
AGC label rule. This is a comparison of printed wording and layout,
not a claim of binary identity or an inference of legal effect.

With Python 3.10+ and Poppler, supply the AGC reprint (303,713 bytes,
10 pages; SHA-256 `4004b67642e2c56be1785d2f81b602ec679b5dff3c644928b8f0107795a03a40`)
and the [frozen s-003.md](https://github.com/lexifina/malaysia-law/blob/e2e0370cae38ddf8a944581bbabdbce4c56377a6/acts/1965/415-statistics/s-003.md)
(Git blob `bec4cb2d9b1e547382c7fe97a461099c803a7f5e`):

```sh
python3 scripts/replay_act415_s3_agc.py --agc act415-agc-2006.pdf --s3 s-003.md
```

A wrong source or boundary exits 2 without a receipt. The original DOSM
command remains unchanged. Neither check updates the inactive-reference
batch or the corpus.
