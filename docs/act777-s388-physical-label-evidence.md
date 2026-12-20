# Act 777 s388: dated PDF and corpus line-wrap replay

Use the [SSM publication as at 31 January 2025](https://www.ssm.com.my/Pages/Legal_Framework/Document/Companies%20Act%202016_as%20at%2031%20January%202025.pdf) and `acts/2016/777-companies/s-388.md` from `lexifina/malaysia-law` at `e2e0370cae38ddf8a944581bbabdbce4c56377a6`. The replay checks both byte identities before reporting a result. No source files are downloaded or redistributed by this script.

```sh
python3 scripts/replay_act777_s388_label_evidence.py --pdf ACT777.pdf --corpus-section s-388.md
```

The PDF requires `pdftotext`. Physical page 412 includes the actual subsection (2). On physical page 413, the second line-start marker in `[3, 2, 4, 5]` completes a cross-reference from the preceding line within subsection (3), not a new subsection. Page 414 opens section 389. The pinned corpus retains the same wrap. The exact input pair passes; role substitution and single-byte changes to either input are refused.

This is a publication/layout witness for #183, not a general parser change, legal conclusion, assessment of sanctions, or change to the source coverage register.
