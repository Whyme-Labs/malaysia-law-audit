# Act 397: short-title provenance across three exact PDFs

This offline check records a cover/body difference in a published copy; it does not infer that the wording was an intermediate statutory title or explain the corpus spelling.

| Input | Exact PDF and anchors | SHA-256 |
|---|---|---|
| Enacted amendment | [AGC A1399](https://lom.agc.gov.my/ilims/upload/portal/akta/outputaktap/20110818_A1399_BI_A1399%20BI.pdf), 297,071 bytes, 12 pages. Physical p4 s3 changes the word in the principal Act's short title. P11 distinguishes the Act references in s19(1) from the name of the Authority in s19(2). | `155377a48593a44478d4bc94a6231ef2762f73707f130e891fb1f27f74825242` |
| Dated reprint | [AGC Act 397 as at 1 October 2014](https://lom.agc.gov.my/ilims/upload/portal/akta/LOM/EN/Act%20397%20Reprint%20%282014%29.pdf), 385,485 bytes, 22 pages. Physical p1 uses “Investment”; p2 records 19 August 2011 for A1399, distinct from the reprint date. | `76c8e0c408a944ac65d9e39a55bffddfebda1d900c33e0853af6da4b0079a166` |
| Agency copy | [MIDA-hosted Act 397](https://www.investmalaysia.gov.my/media/iaokbbwj/malaysian-industrial-development-authority-incorporation-act-1965.pdf), 77,492 bytes, 8 pages. Physical p1 uses “Industrial” while p2 s1(1) uses “Investment” in the same file. | `e1917bce2af60614246837b9eba0b0b664b809afcaaa5c11ac44d4c46a70e9b9` |

With Python 3.9+ and Poppler `pdftotext`, download those files and run:

```sh
python3 -B scripts/replay_act397_title_evidence.py A1399.pdf Act397-reprint.pdf Act397-MIDA.pdf
```

The exact three-file replay passed. Five text-anchor mutations and a swapped genuine PDF were independently refused. No PDF bytes are stored here. This is source-level evidence, not an official commencement notice replay, current-law determination, corpus-equivalence finding, or a change to any review classification.
