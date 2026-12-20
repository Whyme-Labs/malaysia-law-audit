# Act 674: dated reprint and corpus wording

This standalone replay supports the source comparison in [#159](https://github.com/Whyme-Labs/malaysia-law-audit/pull/159). It checks dated source wording, not operative legal status.

- [AGC Act 674 reprint as at 1 November 2017](https://lom.agc.gov.my/ilims/upload/portal/akta/outputaktap/15847_BI/Act%20674%20Reprint%202017.pdf): 389,406 bytes, 71 physical pages, SHA-256 `eb3b4d856838ee85ac39352e244a5710f44524eeee32e98f33843c6d15f4059c`. Physical p1 dates the edition; p9 separately prints the blank brackets, section 1(2), and a note about the edition.
- Pinned corpus [README](https://github.com/lexifina/malaysia-law/blob/e2e0370cae38ddf8a944581bbabdbce4c56377a6/acts/2007/674-pathology-laboratory/README.md) and [section 1](https://github.com/lexifina/malaysia-law/blob/e2e0370cae38ddf8a944581bbabdbce4c56377a6/acts/2007/674-pathology-laboratory/s-001.md): the README separately labels the reprint date as being in force. Its wording is not evidence of a Gazette notice.

With Poppler's `pdftotext` and the three exact downloads:

```sh
python3 scripts/replay_act674_commencement_source.py \
  --reprint Act674.pdf --readme README.md --section s-001.md
```

An unavailable PDF blocks this replay. It does not verify a commencement notification, the full corpus revision, or current legal status. It does not change audit classification or coverage.
