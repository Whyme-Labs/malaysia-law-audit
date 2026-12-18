# Act 641, section 35: opening label and inline references

This optional source check supplements the layout evidence in [#179](https://github.com/Whyme-Labs/malaysia-law-audit/issues/179) and [#183](https://github.com/Whyme-Labs/malaysia-law-audit/issues/183). It neither changes the corpus nor compares this PDF's raw bytes to a corpus source.

Use the [official NACWC PDF](https://nacwc.kln.gov.my/storage/resources/Chemical%20Weapons%20Convention%20Act%202005%20%5BEnglish%5D.pdf). The pinned copy is 263,619 bytes with SHA-256 `8420503f0c71690b0f28bf48abd3a6bc3a865600bee8d7064881fbfb75f9a6a1`.

    python3 -B scripts/replay_act641_s35_label_evidence.py act641.pdf
    python3 -B -m unittest discover -s scripts -p 'test_replay_act641_s35_label_evidence.py'

Printed and PDF page 27 contain the section 35 heading, its four opening markers, and the section 36 boundary. On that exact PDF, Poppler's `pdftotext -layout` extracts U+2002 (EN SPACE) after the opening (4); numbers (1), (2), and (3) later on the line are inline references. A joined marker, ASCII-space substitute, or an altered inline reference fails this exact observation. This reports the output of the pinned-page text extraction, not the encoding of the typeset glyphs, the source of any transcript discrepancy, or a legal conclusion.
