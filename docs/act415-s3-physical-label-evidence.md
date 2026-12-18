# Statistics Act 1965 (Act 415), section 3: physical labels

This optional source check supports the layout evidence in [#179](https://github.com/Whyme-Labs/malaysia-law-audit/issues/179). It does not change the corpus, recover scanner labels, or establish any legal effect.

Download the [DOSM PDF](https://www.dosm.gov.my/uploads/publications/20220316104432.pdf), Statistics Act 1965 (revised 1989), to a local file. The pinned copy is 47,960 bytes, SHA-256 `830e7e6d7cd52b8d8dbc9f37299da6abcd8d446b8404e51351819a40753055bf`.

    python3 -B scripts/replay_act415_s3_label_evidence.py act415.pdf
    python3 -B -m unittest discover -s scripts -p 'test_replay_act415_s3_label_evidence.py'

The check uses Poppler's `pdftotext -layout` on **PDF page 5** (not a printed-page assertion). It delimits section 3 before section 4, checks opening labels 1–4, and distinguishes the opening subsection (3) from the inline reference to subsection (2). Subsection (4) has its own inline references to both labels. The control that wraps the inline (2) to look like a fresh physical label is rejected, not repaired. This is a one-PDF locator check, not an assertion that the DOSM bytes match the corpus extraction source.
