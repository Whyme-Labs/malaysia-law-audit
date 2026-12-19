# Act 717: replay the archived English title evidence

The [archived dated English PDF](https://mylegal2u.com/law/act-717/2026-10-26-f9034600.pdf)
is 443,115 bytes and 34 pages. Physical page 1 dates this edition to
1 December 2016 and includes “Act” in the title. Page 7, section 1(1), repeats the
short title; its separate date note is 1 March 2011, with P.U.(B) 92/2011.

The script also checks the exact `README.md` and `s-001.md` at
[corpus revision `e2e0370c`](https://github.com/lexifina/malaysia-law/tree/e2e0370cae38ddf8a944581bbabdbce4c56377a6/acts/2010/717-perbadanan-stadium-malaysia).
The pinned corpus README omits “Act” in its heading and labels the edition
date “In force”; the pinned body retains “Act” in section 1(1).

With Poppler's `pdftotext` on PATH, from the checkout root:

```sh
python3 -B scripts/replay_act717_title_evidence.py act717.pdf --corpus /path/to/lexifina-malaysia-law
```

This compares one dated archive copy with two exact corpus files. It is not a
claim about the current text, a replay of the Gazette notification, or a claim
that the archive bytes equal another publisher's file. It does not change
corpus classification, audit workflow or inactive-reference coverage.
