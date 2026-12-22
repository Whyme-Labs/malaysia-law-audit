# Act 720: dates with separate printed roles

One source-evidence check for the [principal-Act date provenance census](https://github.com/Whyme-Labs/malaysia-law-audit/issues/167). This examines the cover, front matter, and section 1 of the exact PIDM-hosted copy. It is distinct from the [Act 720 compound-reference check](act720-trailing-act-evidence.md). It does not update the census, infer operative dates, or change any disposition or coverage.

| Physical page / pinned source | Observed label or role |
| --- | --- |
| PDF p1 | Edition as-at date: **21 July 2023**. The cover calls this an AGC updated text and disclaims authenticity. |
| PDF p2 | Separate assent and publication labels: **24 January 2011** and **27 January 2011**. |
| PDF p2 | The **A1647 amendment entry** prints **22 February 2022**, then a separately indented exception list (12–17 and 22–27) with **21 July 2023**. The list is inside that entry, not a set of inferred Act 720 section dates. |
| PDF p18 / corpus s1 | The body of **s1(2)** prints **31 December 2010** directly. The bounded full s1 text matches the exact frozen corpus file after whitespace normalization. |
| Corpus README | Separately gives as-at **2023-07-21** and an `In force` field **2022-02-22** explained by the latest included amendment. That field does not record the printed A1647 exception split or repeat the s1(2) date. |

The replay distinguishes the roles even where the same day is printed twice. It checks the labels as printed, not their legal effect or current accuracy. The corpus cites a separate AGC download URL; this does not establish byte equivalence between it and the PIDM-hosted copy.

## Exact inputs and replay

- [PIDM-hosted English Act 720 PDF](https://www.pidm.gov.my/getContentAsset/6fe86dde-eade-41b9-a046-63290c7d8d27/188ea75b-0100-4438-8f97-d79a01d9e0cd/Malaysia-Deposit-Insurance-Corporation-Act-2011-%28PIDM-Act%29-%28updated-as-at-21-July-2023%29.pdf?language=en), 245 pages, 1,543,054 bytes, SHA-256 `41722f3539486ac1b780f779a3353219ef721e402509d0c178c8a0675629a4c2`.
- Export `README.md` and `s-001.md` as raw bytes using `git show` in the [exact corpus subtree](https://github.com/lexifina/malaysia-law/tree/e2e0370cae38ddf8a944581bbabdbce4c56377a6/acts/2011/720-malaysia-deposit-insurance-corporation). The Git blob IDs are `d063e7c558e8469390821de49549badd30ef074f` and `7103a313e4559dd4616909564e8714f72d6b827d`, respectively.

Run from the audit checkout with Python 3.10+ and Poppler:

```sh
python3 scripts/replay_act720_date_roles.py \
  --pidm-pdf /path/to/act720-pidm.pdf \
  --corpus-readme /path/to/README.md --corpus-s1 /path/to/s-001.md
```

Exit 0 emits the isolated date roles and source identity, not source text. Wrong bytes or unmatched scope/labels return exit 2 with no receipt. This offline, opt-in check is not a workflow gate. Keep PDFs and raw corpus files out of Git.
