# Act 759 s146: dated comparator for Act 758 s134

Use the [AGC reprint](https://lom.agc.gov.my/ilims/upload/portal/akta/outputaktap/3242851_BI/Act%20759%20%28Online%202026%29.pdf) and `acts/2013/759-islamic-financial-services/s-146.md` from `lexifina/malaysia-law` at `e2e0370cae38ddf8a944581bbabdbce4c56377a6`. The printed cover says 2 January 2025, even though the URL includes “Online 2026.”

```sh
python3 scripts/replay_act759_s146_label_evidence.py --pdf ACT759.pdf --corpus s-146.md
```

The check requires `pdftotext`. On physical page 143 the reference wraps before the word `subsection`, not before a number as in Act 758. The remainder continues onto physical page 144 before section 147. The genuine pinned inputs passed; swapping them and independently changing one byte in each failed.

This is comparison evidence for #183. It does not establish the corpus’s extraction lineage, decide legal effect or classification, or change source coverage.
