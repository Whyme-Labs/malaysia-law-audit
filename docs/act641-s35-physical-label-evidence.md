# Act 641, section 35: opening label and inline references

This optional source check supplements the layout evidence in [#179](https://github.com/Whyme-Labs/malaysia-law-audit/issues/179) and [#183](https://github.com/Whyme-Labs/malaysia-law-audit/issues/183). It does not change the corpus. The PDF and corpus file below are separate inputs; their source equivalence is not established.

Use the [official NACWC PDF](https://nacwc.kln.gov.my/storage/resources/Chemical%20Weapons%20Convention%20Act%202005%20%5BEnglish%5D.pdf). The pinned copy is 263,619 bytes with SHA-256 `8420503f0c71690b0f28bf48abd3a6bc3a865600bee8d7064881fbfb75f9a6a1`.

    python3 -B scripts/replay_act641_s35_label_evidence.py act641.pdf
    python3 -B -m unittest discover -s scripts -p 'test_replay_act641_s35_label_evidence.py'

Printed and PDF page 27 contain the section 35 heading, its four opening markers, and the section 36 boundary. On that exact PDF, Poppler's `pdftotext -layout` extracts U+2002 (EN SPACE) after the opening (4); numbers (1), (2), and (3) later on the line are inline references. A joined marker, ASCII-space substitute, or an altered inline reference fails this exact observation. This reports the output of the pinned-page text extraction, not the encoding of the typeset glyphs, the source of any transcript discrepancy, or a legal conclusion.

## Which marker is joined in the corpus?

The no-space example reported in [#183](https://github.com/Whyme-Labs/malaysia-law-audit/issues/183) is **subsection (3)**, not subsection (4). The [pinned corpus file](https://github.com/lexifina/malaysia-law/blob/e2e0370cae38ddf8a944581bbabdbce4c56377a6/acts/2005/641-chemical-weapons-convention/s-035.md) has Git blob `5bebfc303389fed4d12851fed2b56d957cdaec81` and SHA-256 `88b36e1043123a653ac2c0f479fad0d8cdc754840eb2f71fdab7a76a8778d20a`.

| Opening marker | Pinned corpus bytes | Poppler extraction from pinned PDF p27 |
| --- | --- | --- |
| (3) | Line 19: no separator; U+0054 follows the marker | U+2002 |
| (4) | Line 21: U+0020 | U+2002 |

A negative check for a joined opening (4) on corpus line 21 found no match. The command above checks the PDF's opening (4) and its inline reference list; the two-source observation about opening (3) is separate. The whitespace difference does not establish how the corpus was produced.
