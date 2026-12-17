# v0.26: schedule-aware cross-Act reference resolution

Refs #29, #27 and #2. Stacks on v0.25. This is a targeted reconciliation of the 43 missing-target occurrences in Act 860's final section file, not a corpus-wide scanner rerun or an independent benchmark of extraction accuracy.

The flattened Second Schedule combines Act titles and description columns. The resolver requires the exact schedule boundary and headers, sequential row identifiers, a single Act marker and unique title alignment. It retains physical source-line spans and target paths. Unconfirmed structure, duplicate markers/references and ambiguous files defer. A title-year token is separated from a section identifier only when it aligns exactly with the title.

| Result | Count |
| --- | ---: |
| Correct cross-Act target file with body present in pinned snapshot | 40 |
| Target section absent from old consolidation; amendment and commencement externally corroborated | 1 |
| Target Act absent from indexed inventory; historical official reprint corroborates section | 1 |
| Title-year extraction artefact | 1 |
| Total | 43 |

Act 860 pp.34–35 were visually inspected. The 42 actual flagged references match the recorded row/Act/section annotations; the other token is the year 2010 in the title of Act 716. The Act 716 corpus reprint predates the insertion of s25A by Act A1646 s9, commencing 1 February 2023 under P.U.(B) 32/2023. Act 317 s40 appears in the official 2006 reprint. These facts do not certify current operative text. The target index pins 13 instrument trees and 1,121 section filenames/blob IDs. All 40 recovered target file bodies were inspected at the pinned revision for empty/deletion markers. Evidence retains URLs and page identifiers rather than raw legislation.

Fourteen parser assertions and ten review negative controls passed in V8. All 43 known occurrences were parsed and reconciled against the manually recorded visual annotations. The offline validator checks exact bytes, source SHA-256, directory-tree and README pins, complete selected file indexes and target-body markers, then reproduces the report and tests. The local-checkout CLI and consolidated Lean validation stack have not been executed here. No IR promotion or legal defect is asserted.

```sh
node scripts/validate_schedule_reference.mjs .cache/malaysia-law
```

The frozen 440 missing-target count is unchanged. This review accounts for 43 of those occurrences, leaving 397 unreviewed in that queue. The next high-yield group is amendment scope in historical Finance Acts. The new parser is intentionally specific to the observed schedule layout; it does not infer arbitrary schedule structure or recover all references lost during flattening.
