# Act 671 s298: printed and corpus reference wrapping

Inputs: the [Securities Commission’s publication dated 1 January 2026](https://www.sc.com.my/api/documentms/download.ashx?id=ff8ed6d5-2071-4eda-a636-95a8efcabef9) and `acts/2007/671-capital-markets-and-services/s-298.md` in `lexifina/malaysia-law` at `e2e0370cae38ddf8a944581bbabdbce4c56377a6`. Local-only replay; requires `pdftotext`.

```sh
python3 scripts/replay_act671_s298_label_evidence.py --pdf ACT671.pdf --corpus-section s-298.md
```

Physical page 465 contains the real subsection (3). On page 466, subsection (5)’s references to subsections (1) through (4) appear together. In the pinned corpus, the second `(3)` starts a line because the same reference wraps. The exact input pair passed; swapping roles and single-byte alterations to either file were refused.

This adds a source witness for #183. It does not identify which publication the corpus was extracted from, change the scanner or coverage register, or infer legal effect.
