# Act 731: two physical reference continuations

Use the [AGC reprint as at 1 October 2015](https://lom.agc.gov.my/ilims/upload/portal/akta/LOM/EN/9.%20Act%20731%20-%2022.10.2015.pdf) and `s-031.md` and `s-037.md` under `acts/2011/731-money-services-business/` at `lexifina/malaysia-law` revision `e2e0370cae38ddf8a944581bbabdbce4c56377a6`.

```sh
python3 scripts/replay_act731_reference_wraps.py --pdf AGC731.pdf --s31 s-031.md --s37 s-037.md
```

The replay requires `pdftotext`. Physical page 37 has a line-start `(9)` that continues the preceding subsection list in s31(11). Page 42 has a line-start `(6)` serving the analogous role in s37(8). Each check bounds its physical scope at the next section. The separate auditor paragraph in s31(12) is not used as either witness.

The genuine files passed. Swapped roles, byte mutations, and incorrect neighboring layout substitutions were rejected. This is source-layout evidence for #175, not a correction of the corpus, a legal interpretation, or a coverage change.
