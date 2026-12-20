# Act 710: compare two dated official publication roles

The [August online updated text](https://lom.agc.gov.my/ilims/upload/portal/akta/outputaktap/2190206_BI/Act%20710%20-%20Final%20%2801.08.2024%29.pdf?uweb=dr) describes itself as non-authentic. The [November Commissioner reprint](https://lom.agc.gov.my/ilims/upload/portal/akta/outputaktap/1878731_BI/WJW24%EF%80%A20906%20Act%20710.pdf) has a different cover date and role. Both repeat the same earlier bracketed notice citation on physical pages 9 and 7 respectively, separately from section 1(2). The pinned corpus README at `acts/2010/710-credit-reporting-agencies/README.md` in `lexifina/malaysia-law` revision `e2e0370cae38ddf8a944581bbabdbce4c56377a6` uses the November cover date in its `In force` metadata field.

```sh
python3 scripts/replay_act710_edition_source.py --august AUG.pdf --november NOV.pdf --readme README.md
```

Requires `pdftotext`. Exact source inputs passed. Swapped PDFs and separate one-byte variants of all three inputs were refused. This is evidence of publication wording and corpus metadata, not verification of the underlying Gazette notice, current force, or a coverage change.
