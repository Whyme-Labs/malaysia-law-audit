# Act 613: replay the A1761 title insertion

This offline comparison distinguishes the enacted amendment, one dated
BNM-hosted updated-text cover, and two immutable corpus files. It does
not establish commencement, applicability, or byte identity with an
updated PDF hosted by the Attorney General's Chambers.

| Role | Exact evidence |
| --- | --- |
| Enacted A1761 | [AGC PDF](https://lom.agc.gov.my/ilims/upload/portal/akta/outputaktap/2843970_BI/Act%20A1761-%20ANTI-MONEY%20LAUNDERING,%20ANTI-TERRORISM%20FINANCING%20DAN%20PROCEEDS%20ON%20UNLAWFUL%20ACTIVITIES%20%28AMENDMENT%29%20ACT%202025.pdf), 399,957 bytes, 46 physical pages, SHA-256 `917252f579831403ec8cc29cf2dd9398c8705bebd6edfe52c0b80285517743f3` |
| Dated Act 613 updated text | [BNM PDF](https://www.bnm.gov.my/media/o0bjxemp/act_613_online_2026.pdf), 1,555,177 bytes, 184 physical pages, SHA-256 `71592c46120cc401dbc283c14b7be3c843f503380046e86cc2ed0d334f30ecda` |
| A1761 section 3 corpus text | `acts/2025/a1761-anti-money-laundering-anti-terrorism-financing-and-proceeds/s-003.md`, Git blob `6f99aa3c6b9b313b10f924c0fef784d8b0023bb4` |
| Act 613 corpus metadata | `acts/2001/613-anti-money-laundering-anti-terrorism-financing-anti-restrict/README.md`, Git blob `87e24dbff44ac2085083ecf2eaab9ff376dbf68a` |

Both corpus files are pinned to `lexifina/malaysia-law` revision
`e2e0370cae38ddf8a944581bbabdbce4c56377a6`.

```sh
python3 scripts/replay_act613_a1761_title.py \
  --amendment /path/to/A1761.pdf --act613 /path/to/Act613.pdf \
  --section /path/to/s-003.md --metadata /path/to/README.md
```

The tool uses layout text extraction from Poppler's `pdftotext`, after
byte and physical page-count checks. On physical page 4 of A1761,
section 3 inserts “Anti-Restricted Activity Financing” in the short
title. The command is between the headings for section 1 and section 3
of the principal Act, and appears in the pinned A1761 section file.
The BNM cover shows the inserted phrase, spells **Proceeds**, and labels
the updated text “As at 1 March 2026” with its non-authentic-text notice.
The corpus README title spells **Proceeeds**. This is a discrepancy in
that metadata witness rather than a claim that a publication contains a
typographical error. The cover date is an edition label only.

The genuine replay passed with both exact PDFs and both exact corpus
files. Swapped PDF roles, swapped corpus roles, and a one-byte change to
each of the four inputs were refused. Parser-only controls also refused
a command moved after the next heading and the corpus spelling inserted
into the printed cover. This is not an inactive-reference batch case
and does not affect its coverage.
