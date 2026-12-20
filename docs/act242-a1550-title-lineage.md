# Act 242 and A1550: reprint and corpus title wording

This source replay for [#185](https://github.com/Whyme-Labs/malaysia-law-audit/pull/185) separates the dated reprint from two selected corpus provisions.

- [AGC's Act 242 text as at 1 August 2018](https://lom.agc.gov.my/ilims/upload/portal/akta/LOM/EN/Act%20242-1%20August%202018%20Online.pdf): 741,914 bytes, 71 pages; SHA-256 `679998e6610b5cc6ce3027c7d247552ebc97f84780a87401b7146551aa28beb5`. Physical p1 supplies the reprint date; p2 and p7 print the amendment date, and p7 prints s1 and the editorial note naming P.U.(B) 605/2017.
- A1550 corpus [section 2](https://github.com/lexifina/malaysia-law/blob/e2e0370cae38ddf8a944581bbabdbce4c56377a6/acts/2017/a1550-valuers-appraisers-and-estate-agents-amendment/s-002.md) and [section 3](https://github.com/lexifina/malaysia-law/blob/e2e0370cae38ddf8a944581bbabdbce4c56377a6/acts/2017/a1550-valuers-appraisers-and-estate-agents-amendment/s-003.md): distinct long-title and short-title clauses, validated against the exact two Git blobs at the linked revision.

Download those three files separately. With Poppler's `pdftotext` available:

```sh
python3 scripts/replay_act242_a1550_title_lineage.py \
  --reprint Act242.pdf --a1550-s2 s-002.md --a1550-s3 s-003.md
```

This does not verify the original A1550 enactment PDF, the standalone Gazette notice, the entire corpus revision, commencement as a legal conclusion, or current applicability. It changes no audit classifications or coverage totals.
