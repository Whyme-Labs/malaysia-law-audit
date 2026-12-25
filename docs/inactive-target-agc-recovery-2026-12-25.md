# Inactive-target source recovery: seven exact AGC documents

Refs [inactive-target register](inactive-target-review-v25.md). On 25 December 2026 a bounded direct public retrieval returned HTTP 200 and PDF content from all seven named Attorney General's Chambers (AGC) URLs below. Every SHA-256 matched the pre-existing verifier or dated mirror pin; there were no redirects, substituted editions, or relaxed checks. The retrieved PDFs and local page-image QA files are **not** included here. This is dated source provenance, not an authenticated legal edition, legal interpretation, or reviewer approval.

The audit input for the existing batch was `e3801a5ce8e3774a48989d9cfa9ecfaeb27427da`; the scripts and register matched the Git blobs at that commit. The local corpus checkout was clean at `e2e0370cae38ddf8a944581bbabdbce4c56377a6`. Each selected verifier checked its declared provision blobs.

## Exact recovered source identities

| Document and AGC locator | Physical pages | Bytes | SHA-256 |
| --- | ---: | ---: | --- |
| [Malay A1132](https://lom.agc.gov.my/ilims/upload/portal/akta/outputaktap/996_BM/Akta%20A1132.pdf) | 9 | 3,769,066 | `e39cb68669475e6eb376e6b1020b06bf3a305cae3015e3cb844138b1f3caa776` |
| [Act 593, 4 July 2023](https://lom.agc.gov.my/ilims/upload/portal/akta/outputaktap/1841142_BI/Act%20593%20-%20Muktamad%20as%20at%204.7.23%20%281.12.23%29%20%282%29.pdf) | 369 | 2,406,365 | `429b6ab4419326b9f43474bd72667de41113554eccb13f7c273d8bf6b44ffacd` |
| [English A1176](https://lom.agc.gov.my/ilims/upload/portal/akta/outputaktap/3440116_BI/007%20-%20ACT%20A1176.pdf) | 5 | 218,523 | `caeff8f0d2a693a37a829a63fa88e993be397f132ce8ee0a5d4fe82382709df4` |
| [Act 530, 1 November 2018](https://lom.agc.gov.my/ilims/upload/portal/akta/LOM/EN/Act%20530%20-%20Nov%202018%20Reprint.pdf) | 39 | 336,052 | `fa20d7ce27669fdac1401ebd26ccf4fbc7bd376bacbfbf81122d647077c30851` |
| [Act 812, 1 June 2023](https://lom.agc.gov.my/ilims/upload/portal/akta/outputaktap/3839494_BI/Act%20812%20-%20Reprint%20Online%202023.pdf) | 57 | 534,223 | `9ce76ceec42f4c3aa8fab6cbe1a56e1244c5b3ad6f42e68ffc668a447edcf33e` |
| [Act 806, 1 January 2025](https://lom.agc.gov.my/ilims/upload/portal/akta/outputaktap/3439682_BI/Act%20806%20%28Online%202026%29.pdf) | 121 | 998,080 | `6431b678a30025dc4a5f8777d42e91f8409df63e0592c2e63446bec004e19233` |
| [Act 791, 1 January 2024](https://lom.agc.gov.my/ilims/upload/portal/akta/outputaktap/2039295_BI/ACT%20791%20as%20at%201%20January%202024%20%20%28Final%29.pdf) | 66 | 543,534 | `6316ef373ddc5491f2e16d39c90e3b6183c6158bf723e4d5bad91e513ae2ac45` |

Twenty-six physical page images were also inspected locally: Act 593 pp106–107, 350, 357; A1132 pp2–4; Act 530 pp14, 30–31, 36, 38; A1176 pp2–4; Act 812 pp34, 52–54; Act 806 pp56–57, 120; Act 791 pp1, 7, 11, 60.

## Fresh batch (four distinct recorded occurrences)

- **inactive-01**: A1132 p2 publication date (27 September 2001), p3 separately staged commencement authority, p4 s5 deletion of principal Act 593 s157. The Code's pp106–107 retain s159's separate s157/s158 alternatives; pp350 and 357 record distinct commencement table entries. The actual appointment notices were not independently verified.
- **inactive-05/06**: English A1176 p2 publication (26 December 2002), p3 principal Act identity, p4 s6 deletion of Act 530 s16. Act 530 pp14/38 give the deletion marker and separate table date; p30 is s46(6)(c), p36 is Second Schedule para 4(1) under s38(2), whereas p31 body s48 refers to s18. The schedule occurrence must not inherit the section file's numeric label. No independent commencement instrument is asserted.
- **inactive-12**: Act 812 p34 is the unrelated deleted local s41; p52 Chapter VIII/s92 identifies Act 806, pp53–54 document the insertion under s95. The actual insertion anchor and inserted body are Act 806 pp56 and 57, with amendment history p120. Edition-specific vocabulary differs (amount versus percentage) without changing the provision identity.

With Python 3.12.16, Poppler `pdftotext` 25.03.0 and Tesseract 5.5.0, run the existing path-bound batch on local copies of the named exact PDFs and the frozen corpus. Example `manifest.json` (relative paths resolved from the manifest, adjust to your local copies):

```json
{
  "corpus_revision": "e2e0370cae38ddf8a944581bbabdbce4c56377a6",
  "replays": [
    {"case":"inactive-01", "inputs":{"corpus":"./corpus", "code":"./Act593.pdf", "amendment":"./A1132.pdf"}},
    {"case":"inactive-05", "inputs":{"corpus":"./corpus", "reprint":"./Act530.pdf", "amendment":"./A1176.pdf"}},
    {"case":"inactive-12", "inputs":{"corpus":"./corpus", "finance":"./Act812.pdf", "sales-tax":"./Act806.pdf"}}
  ]
}
```

```sh
python3 -B scripts/inactive_evidence.py --batch-manifest manifest.json > batch.json
python3 -B -OO scripts/inactive_evidence.py --batch-manifest manifest.json > batch-OO.json
cmp batch.json batch-OO.json
sha256sum batch.json
```

Fresh output SHA-256 `42e405ee87e85cff463b5c8009def0afef8c8a8aba3d77a34926831e82d8a17a`. Both invocations produced byte-identical stdout: `verified_this_run=4`, `failed=0`, `not_run=14`, `replay_unavailable=1`; verified IDs 01, 05, 06, 12, all with `corpus_pins_checked_this_run=true`. The frozen historical 14/19 result is not a claim of this batch and is unchanged. A combined wider replay has not been run; no cumulative count is promoted. All historical states remain independent-review pending and IR-ineligible.

## Separate Act 791 post-deletion source role

The 2024 AGC response matches the SHA-256 of the previously recorded mirror exactly, independently recovering the formerly mirror-only provenance role. Its p1 cover gives the dated updated-text identity and disclaims authentic-text status. The p7 entry is contents only; p11 contains the actual full s3(2), retaining the scoped reference to ss21 and 66; p60 is the body deletion marker for s66 by Act 851, distinct from following body s67. The full source clause and body marker match their frozen corpus roles after layout whitespace normalization. This proves the dated document identity and printed relationship only.

The standalone check reuses the earlier source-chain verifier: the exact [AGC 1 January 2023 Act 791](https://lom.agc.gov.my/ilims/upload/portal/akta/outputaktap/1760933_BI/Act%20791%20Final.pdf), 631,534 bytes, 66 pages, SHA-256 `99828b5df581a25d20f7c3ada1c78a19bffd03beec77f7049face645c6072da2`; and [Customs-hosted Act 851](https://www.myttx.customs.gov.my/wp-content/uploads/2024/02/WJW23%EF%80%A21341-BI.pdf), 905,417 bytes, 209 pages, SHA-256 `46521e728fd9b8ef3954cb5a04815939f749d9494ed5e5c60409a0131640b414`. The earlier dated reprint pp11/60 and Act 851 pp199/202 roles, including the s97(2) printed date and s108 deletion command, were checked again. These two inputs were retained local exact files, not fresh network responses in this pass.

```sh
python3 -B scripts/replay_act791_postdeletion_source.py \
  --agc-pre-deletion Act791-2023.pdf --agc-post-deletion Act791-2024.pdf \
  --customs-amendment Act851-Customs.pdf --corpus ./corpus > act791.json
python3 -B -OO scripts/replay_act791_postdeletion_source.py \
  --agc-pre-deletion Act791-2023.pdf --agc-post-deletion Act791-2024.pdf \
  --customs-amendment Act851-Customs.pdf --corpus ./corpus > act791-OO.json
cmp act791.json act791-OO.json
sha256sum act791.json
```

Fresh stdout SHA-256 `f26496fed7a78f678d8f4ecc922390f6e45876c94e8e5ef6654a934a629815b7`; normal and optimized output byte-identical. Nine intentionally changed semantic page controls rejected; swapping the pre-deletion PDF into the post-deletion role refused under normal and optimized Python, with exit 2 and no stdout. The nested earlier-chain receipt describes its original scope (pre-deletion PDF and later corpus marker); the outer post-deletion role adds the newly qualified official bytes. The standalone check is **not a batch route**, so inactive-11 remains `replay_unavailable` in the existing batch. No conclusion about the latest consolidated version, actual delegation, or current legal effect is made.
