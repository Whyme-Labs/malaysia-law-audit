# Replay the archived 2018 Child Act identity check

This check is for the [Women’s Learning Partnership copy of the
2018 Child Act updated text](https://learningpartnership.org/sites/default/files/resources/pdfs/Child-Act-Malaysia-2001-English.pdf).
It checks the pinned bytes and three physical PDF pages (one-based): page 1
identifies Act 611 and the edition date, page 14 contains the short title,
and page 151 names Act 90 in sections 129–130's transition text.

From the checkout root, with Poppler's `pdftotext` on PATH:

```sh
python3 -B scripts/replay_act611_archived_identity.py /path/to/Child-Act-Malaysia-2001-English.pdf
```

This is an archived-copy identity check, not evidence that its bytes match an
AGC download, and not an Act 90 source replay or a legal determination.
It does not change the namespace quarantine, scanner, or inactive-reference coverage.
