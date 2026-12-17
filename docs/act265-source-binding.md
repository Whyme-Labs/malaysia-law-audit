# Act 265: source provenance for the annual-leave example (#192)

This note maps locators across two pinned sources. It does not determine which text is legally operative, who qualifies, or what an employer must do.

| Source | Exact locator |
| --- | --- |
| [JTKSM government-hosted English reprint, updated as at 1 January 2023](https://jtksm.gov.my/sites/default/files/2023-11/Akta%20Kerja%201955%20%28Akta%20265%29_0.pdf#page=63) | Printed and one-based PDF page 63; section 60E(1)(a)–(c) |
| [Pinned corpus, page-059.md](https://github.com/lexifina/malaysia-law/blob/e2e0370cae38ddf8a944581bbabdbce4c56377a6/acts/1955/265-employment/page-059.md#L31-L35) | Lines 31–35; blob `65bdd74c75a29d9868e8cb54dec3f73c94c94374` |
| [Pinned corpus, page-060.md](https://github.com/lexifina/malaysia-law/blob/e2e0370cae38ddf8a944581bbabdbce4c56377a6/acts/1955/265-employment/page-060.md#L1-L7) | Lines 1–7; blob `7653d54107ea79da45a8e5abd1eabe580f85cfcd` |

The [JTKSM listing](https://jtksm.gov.my/en/services/labour-complaint/acts-guidelines) identifies the reprint. The inspected file was 127 pages, 1,500,502 bytes, with SHA-256 `c4d9d149dc0f1c41c8e28a1fd1cb75f560a808c4b10736aba15a0a6c906d1926` on 2026-12-17. Its cover explicitly disclaims authentic-text status. A numerical page match is not evidence: the corpus's page-063.md does not contain the reviewed clause.

The representative 8/12/16 full-year mapping was checked across the pinned extracts. Validation rejected the same-numbered wrong corpus page, a missing PDF, an identical-length one-byte PDF change, and changed corpus bytes. No document, corpus text, private implementation, or eligibility rules are included. Any future change to source bytes or locators requires new review rather than a silent repin.

## Coverage marker

Run from the audit checkout with the clean, pinned corpus:

    python3 scripts/act265_coverage_marker.py /path/to/malaysia-law

This emits a separate JSON sidecar. The structural scanner still reports
`page_only_unparsed`, with 100 page files and no provision files. The sidecar
records a locator-only review for s60E(1)(a)–(c), not a parsed section, a
reference audit, or broader Act 265 coverage. The reviewed corpus files
and baseline must match the pins; otherwise the command fails without
emitting an acceptance marker. It does not fetch the PDF or modify the
scanner or its historical results.
