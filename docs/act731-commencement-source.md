# Act 731: publication wording and corpus metadata

This source replay for [#167](https://github.com/Whyme-Labs/malaysia-law-audit/issues/167) checks the exact [AGC updated reprint](https://lom.agc.gov.my/ilims/upload/portal/akta/LOM/EN/9.%20Act%20731%20-%2022.10.2015.pdf), [BNM copy](https://www.bnm.gov.my/media/xh1juww4/act731_msba2011_en.pdf), and two [pinned corpus files](https://github.com/lexifina/malaysia-law/tree/e2e0370cae38ddf8a944581bbabdbce4c56377a6/acts/2011/731-money-services-business).

- AGC physical page 1 dates the reprint as at 1 October 2015. Physical page 9 prints a bracketed 1 December 2011 date and cites P.U. (B) 590/2011, separately from the Gazette-appointment wording in section 1(2).
- BNM physical page 1 prints the same December date and notice number in a different typographic form.
- The selected corpus README labels the October 2015 as-at date “In force”; the selected section file retains the Gazette-appointment wording separately.

With Python 3 and Poppler installed, supply the exact local files:

```sh
python3 scripts/replay_act731_commencement_source.py \
  --agc /path/to/agc.pdf --bnm /path/to/bnm.pdf \
  --readme /path/to/README.md --section /path/to/s-001.md
```

The replay checks SHA-256 before extracting text. It does not verify the original standalone Gazette notice, change the corpus or review classifications, or determine legal effect. The displayed corpus revision identifies the byte pins for those two files only.
