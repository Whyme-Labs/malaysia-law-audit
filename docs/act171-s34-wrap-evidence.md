# Act 171: a subsection reference that wraps to the start of a line

This evidence covers only physical pages 31–32 in the [Putrajaya Corporation copy](https://www.ppj.gov.my/storage/7423/171---LOCAL-GOVERNMENT-ACT-1976.pdf) of the reprint as at 1 December 2012. The exact PDF is 429,353 bytes, 132 physical pages, SHA-256 `6f92cb27b5b4001f4fe84ffe15e12790bdf71be7f1bd64d61eab8fbd726276a6`. This copy is not claimed to equal the unavailable AGC binary.

Page 31 contains the actual opening of (7). On page 32, (8) starts above a line-initial (7); that mark continues the reference at the end of the preceding line. The next new subsection shown is (9). The line wrap is also present on lines 21–27 of the [pinned corpus file](https://github.com/lexifina/malaysia-law/blob/e2e0370cae38ddf8a944581bbabdbce4c56377a6/acts/1976/171-local-government/s-034.md), Git blob `a1225df9872be4628ae70948d2c91ea8e9643c52`.

With Python 3.9+ and Poppler `pdftotext`:

```sh
python3 -B scripts/replay_act171_s34_wrap.py Act171.pdf /path/to/s-034.md
```

The pages were visually checked. The exact replay passed and six negative controls were refused: wrong subsection opener, wrong reference, broken continuation, an additional apparent opener, a changed PDF byte and changed corpus bytes. This does not repair or reclassify the corpus, modify scanner rules, or assert any current legal effect.

## Optional whole-clause comparison

For [#183](https://github.com/Whyme-Labs/malaysia-law-audit/issues/183),
add `--check-clauses` to the same command and use the same exact PDF and
corpus files:

```sh
python3 -B scripts/replay_act171_s34_wrap.py Act171.pdf /path/to/s-034.md --check-clauses
```

This also anchors section 34's opening to physical page 30 and the next
section to page 32. It compares all of (6) and (7) on physical page 31
against the pinned corpus, normalizing layout whitespace only. The
forfeiture wording in (6) and disqualification wording in (7) are kept
in their respective printed subsections. The line-initial reference
to (7) in (8) remains a separate anchor on page 32. The default command
and its output remain unchanged. This verifies printed text boundaries,
not the operation or legal effect of any clause.
