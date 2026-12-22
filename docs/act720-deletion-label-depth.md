# Act 720: deletion markers at three printed address depths

A source-backed negative control for the [physical label census](https://github.com/Whyme-Labs/malaysia-law-audit/issues/179). It illustrates why a label-shape check should preserve printed numbers before looking at whether a line has operative-looking prose. This does not change the census, classify provisions, or determine legal effect.

| Printed location | Address role checked |
| --- | --- |
| Physical pages 91–92, s73 | Three lettered deletion placeholders are printed inside **s73(1)**, at **(c), (d), (e)**, below the same parent as (a), (b), and (f). |
| Physical page 92, s73 | The deletion at **s73(2)** is a numbered subsection marker, not a lettered paragraph. Keeping it yields printed labels **1, 2, 3**; a hypothetical deletion-line filter would produce **1, 3** and manufacture a gap. |
| Physical pages 151–152 | **ss140–142** are whole-section placeholders, between s139 and the independently printed suffixed root **142A**. They do not belong to s139 or s142A. |

The check bounds the full s73 text and the three section stubs on the source pages and matches their corpus files after layout whitespace normalization. It verifies the three different physical address depths, including the indentation of s73's children, and keeps the printed amendment labels separate. It does not compare other editions or check that any provision was or is operative.

## Exact inputs and replay

- [PIDM-hosted Act 720 updated text](https://www.pidm.gov.my/getContentAsset/6fe86dde-eade-41b9-a046-63290c7d8d27/188ea75b-0100-4438-8f97-d79a01d9e0cd/Malaysia-Deposit-Insurance-Corporation-Act-2011-%28PIDM-Act%29-%28updated-as-at-21-July-2023%29.pdf?language=en), 245 pages, 1,543,054 bytes, SHA-256 `41722f3539486ac1b780f779a3353219ef721e402509d0c178c8a0675629a4c2`. This is the same as-at 21 July 2023 copy used by the [date role check](act720-date-role-evidence.md); its cover disclaims authenticity.
- Export raw `s-073.md`, `s-140.md`, `s-141.md`, `s-142.md` via `git show` from the [exact corpus subtree](https://github.com/lexifina/malaysia-law/tree/e2e0370cae38ddf8a944581bbabdbce4c56377a6/acts/2011/720-malaysia-deposit-insurance-corporation). The checker pins their byte hashes and blobs independently.

From the audit checkout, using Python 3.10+ and Poppler:

```sh
python3 scripts/replay_act720_deletion_label_depth.py \
  --pidm-pdf /path/to/act720-pidm.pdf --corpus-slices /path/to/pinned-files
```

Exit 0 emits only typed label and provenance metadata. Wrong bytes, a dropped placeholder or a changed parent boundary fail with exit 2 and no receipt. This offline check is not a workflow or coverage gate. Keep the PDF and raw corpus out of Git.
