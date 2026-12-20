# Act 611 section 35: two reprints and one corpus file

This replay distinguishes the opening label from the genuine later subsection (3). It compares the exact [2018 reprint mirrored by Women's Learning Partnership](https://learningpartnership.org/sites/default/files/resources/pdfs/Child-Act-Malaysia-2001-English.pdf), the [2023 AGC reprint](https://lom.agc.gov.my/ilims/upload/portal/akta/outputaktap/1704249_BI/ACT%20611%20AS%20AT%2001.07.2023.pdf), and the [exact corpus file](https://github.com/lexifina/malaysia-law/blob/e2e0370cae38ddf8a944581bbabdbce4c56377a6/acts/1947/90-juvenile-courts/s-035.md). The files are inputs, not bundled copies. PDF references below are physical page numbers.

| Witness | Where checked | Opening, next, later labels |
| --- | --- | --- |
| 2018, as at 1 February | cover p. 1, section opening p. 59, continuation p. 60 | (3), (2), (3) |
| 2023, as at 1 July | cover p. 1, section opening p. 56 | (1), (2), (3) |
| Audited corpus section file | a single byte-pinned file at the displayed revision | (3), (2), (3) |

The second marker in each witness refers to subsection (1); the later (3) refers to the inquiry in (2). The old page 60 continues paragraph (b), then starts (4). The corpus path is explicitly retained as the provenance witness, not treated as proof its directory is the right instrument namespace.

With Python 3 and Poppler's `pdftotext` installed:

```sh
python3 scripts/replay_act611_s35_labels.py \
  --older /path/to/2018.pdf --newer /path/to/2023.pdf \
  --corpus-section /path/to/s-035.md
```

The script checks each input's SHA-256 before extraction and rejects a swapped or byte-different edition. Exit 0 prints an evidence receipt; exit 2 means no receipt was produced. This does not update source classification, register entries, cross-reference coverage, or legal effect. See [#177](https://github.com/Whyme-Labs/malaysia-law-audit/issues/177) for the separate source-identity work.
