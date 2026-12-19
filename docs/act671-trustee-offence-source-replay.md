# Act 671 trustee-offence wording: two dated source PDFs

This offline checker supplements the publication evidence for issue #149. It
checks two literal clauses in the exact printed editions below, not legal
meaning, correction, commencement, penalties, or operative status. The
intermediate 2021 edition is not an input.

- [Securities Commission Malaysia: 2012 amendment Act A1437](https://www.sc.com.my/api/documentms/download.ashx?id=569c48aa-ff79-48c2-b61c-0e88a3a458c9),
  684,473 bytes, 78 physical pages, SHA-256
  `94d75079be7efb73cb3a9adb12fcf58bfc497be796f4559663b8511b615bd65f`.
- [Securities Commission Malaysia: Act 671 consolidation](https://www.sc.com.my/api/documentms/download.ashx?id=ff8ed6d5-2071-4eda-a636-95a8efcabef9),
  cover marked with the 1 January 2026 incorporation notice, 3,977,965 bytes,
  638 physical pages, SHA-256
  `50bae02cca28be0bee04606469bb80fae6503ea2b576c59891242dff11efae48`.

| Printed clause | 2012 amendment | 2026 consolidation |
| --- | --- | --- |
| 256P(3) | p. 52: includes `of` | p. 395: omits `of` |
| 256Q(5) | p. 53: includes `of` | p. 396: includes `of` |

Use physical PDF pages, not printed folios. Run from the repository root with
Python 3 and Poppler's `pdftotext`:

```sh
python3 -B scripts/replay_act671_trustee_offence_wording.py \
  --amendment /path/to/a1437.pdf --consolidation /path/to/act671.pdf
```

Both original inputs must pass before JSON is printed. A different edition,
modified file, swapped input, or different/ambiguous target text fails
nonzero. The existing corpus audit, register and coverage are unchanged.
