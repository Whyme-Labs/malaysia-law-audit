# Act 498 and A1489: dated title lineage

The original and revised titles are two historical labels for Act 498.
For the source review in [#185](https://github.com/Whyme-Labs/malaysia-law-audit/pull/185),
the Securities Commission Malaysia makes these dated source documents available.
Page references below are 1-based physical PDF pages.

| Source | Bytes / pages | SHA-256 | Locators |
| --- | --- | --- | --- |
| [English enacted A1489](https://www.sc.com.my/api/documentms/download.ashx?id=3cb3dc57-2b57-4b12-a42a-4ddfff418c2e) | 491,945 / 52 | `ae863ed7724cd903da9bea3da74cd82663166aeb5438d082a5c72b4cd0b198f1` | p2: Gazette publication date, 18 June 2015; p3, s2: addition of Malaysia to the title; p4, s3: references to the earlier short title. |
| [2017 Act 498 consolidation through A1539](https://www.sc.com.my/api/documentms/download.ashx?id=ba2ca284-7d00-4c06-a856-77e838f33b77) | 833,865 / 148 | `ee66b5faab7fb68568815b54cb466f639ea8cbe2b90d27563997cf63ee4a89be` | p1: updated title and Act 498 identity; p12, s1(1): updated short title with A1489/2015 annotation. |

The [regulator's legislation register](https://www.sc.com.my/regulation/acts/securities-commission-malaysia-act-1993)
lists the commencement separately as 15 September 2015 and cites P.U.(B) 368/2015.
The stand-alone Gazette notification was not replayed here. With Poppler’s `pdftotext` available, replay the two PDFs:

```sh
python3 scripts/replay_act498_a1489_title_lineage.py \
  --amendment /path/A1489.pdf --consolidation /path/Act498-2017.pdf
```

The command checks each PDF’s byte pin and page count, then replays the Gazette publication-date and short-title wording. It does not verify the standalone commencement notice.
This is a dated source note, not a current consolidation, a legal-effect
determination or a change to classification or replay coverage.
