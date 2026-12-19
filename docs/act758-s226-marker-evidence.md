# Act 758: the opening subsection marker differs between editions

This is a narrow physical-page comparison of s226. It does not decide whether the difference is editorial, amendatory, or legally operative.

| Exact source | Physical anchors | SHA-256 |
|---|---|---|
| [2013 copy hosted by Bank Negara Malaysia](https://www.bnm.gov.my/media/uffnswgb/financial-services-act-2013.pdf), 839,743 bytes, 180 pp. | p119 shows the initial (1); the later (2) on the same page refers to (1). | `08f1cca9d21a7a529a461ac16ab42c2bf27e72a66391ef18e729f0583bbdf2ca` |
| [Attorney General’s Chambers updated text as at 2 January 2025](https://lom.agc.gov.my/ilims/upload/portal/akta/outputaktap/3252974_BI/ACT%20758%20%20AS%20AT%202025.pdf), 1,918,705 bytes, 307 pp. | p209 opens without the marker; p210 still has (2) referring to (1). | `a2276e8f0cb8a77d416c4bdc23ca602b68f881ab0ddf515dbb22954a02f83824` |

The [pinned corpus excerpt](https://github.com/lexifina/malaysia-law/blob/e2e0370cae38ddf8a944581bbabdbce4c56377a6/acts/2013/758-financial-services/s-226.md), Git blob `bde1c4fbdf9aa7907a3577aada84dc4413eaa8d1`, shows the same opening and later reference as the updated text on the inspected lines.

With Python 3.9+ and Poppler `pdftotext`:

```sh
python3 -B scripts/replay_act758_s226_markers.py Act758-2013.pdf Act758-2025.pdf /path/to/s-226.md
```

The exact inputs and physical crops were checked. Seven negative controls rejected a removed initial number in 2013; an inserted one in 2025; a changed reference; a wrong edition date; swapped exact PDFs; mutated PDF bytes; and mutated corpus bytes. The script does not patch the corpus, establish wider edition equivalence, or change review status or coverage.
