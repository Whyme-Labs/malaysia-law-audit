# Distinguishing edition dates from commencement wording in Acts 568 and 571

The frozen corpus labels two dates “In force” and explains each one using reprint metadata. The reprints themselves label those dates as an edition date or amendment cutoff. Both section 1 texts separately provide for an appointed date. This check does not determine an operative date or change any reported classification.

| Input | Exact archived PDF | Physical pages reviewed |
|---|---|---|
| Act 568 | [English reprint](https://mylegal2u.com/law/act-568/2026-10-26-b0439f17.pdf), 163,108 bytes, 10 pp., SHA-256 `b0439f17ab387498c209cfc65b660468b4340abf977d55b6d3ade49b31d3bc62` | Cover p1: as at 1 December 2011; section 1 p5 |
| Act 571 | [English reprint](https://mylegal2u.com/law/act-571/2026-10-26-a8712013.pdf), 176,408 bytes, 96 pp., SHA-256 `a8712013d24bb1d5d774cfe7e92cd445f30b4d74a20e54e9af6a4891ce6633d8` | Cover p1: amendments through 1 January 2006; section 1 p9 |

Use the `README.md` and `s-001.md` from each act directory in immutable corpus commit [e2e0370c](https://github.com/lexifina/malaysia-law/tree/e2e0370cae38ddf8a944581bbabdbce4c56377a6/acts/1997). Exact pins are embedded in the script; a later corpus snapshot or another PDF edition is not interchangeable.

```sh
python3 -B scripts/replay_act568_act571_edition_dates.py Act568.pdf /path/to/568-lembaga-kemajuan-johor-tenggara-dissolution Act571.pdf /path/to/571-bank-simpanan-nasional-berhad
```

Requires Python 3.9+ and Poppler `pdftotext`. The positive uses both PDFs and all four corpus blobs. The seven tested refusals cover each PDF passed in the other role, each altered section 1 appointment phrase, each changed blank preamble bracket, and swapped corpus directories. No current register row or commencement notification is an input or conclusion. No PDFs or corpus content are copied into the repository.
