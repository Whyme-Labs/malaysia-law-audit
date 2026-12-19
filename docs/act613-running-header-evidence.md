# Act 613: exact running-header evidence

This optional, offline replay covers only two line breaks on physical PDF pages 44–47 of the English text **as at 1 March 2026**. It is not a scanner rule or a review-status change.

Get the PDF from [Bank Negara Malaysia](https://www.bnm.gov.my/media/o0bjxemp/act_613_online_2026.pdf) or the [BNM AML/CFT portal](https://amlcft.bnm.gov.my/media/4kkbacpg/act-613-2026.pdf). Both URLs returned identical bytes when checked: 1,555,177 bytes, 184 physical pages, SHA-256 `71592c46120cc401dbc283c14b7be3c843f503380046e86cc2ed0d334f30ecda`. An edition with different bytes is not accepted by this replay.

With Python 3.9+ and Poppler `pdftotext`:

```sh
python3 -B scripts/replay_act613_running_headers.py /path/to/act613.pdf
```

- Section 21(4) ends on p44. After the repeated running header, p45 starts a new section.
- Section 26(2) breaks mid-sentence on p46. On p47 the text resumes after the running header.

One exact positive and six negative checks were exercised: one changed PDF byte; an erased terminal period; a substituted next section; a falsely ended continuation; a changed running header; and a new section substituted for the continuation. The replay does not verify equivalence to other publishers' PDFs, other occurrences of the running header, sanction amounts, the provision's current legal effect, or the repo's separate inactive-reference coverage.
