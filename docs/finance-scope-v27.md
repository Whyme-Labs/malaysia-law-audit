# v0.27: Finance Act amendment context and a commencement discrepancy

Refs #2, #4, #29 and #32. Stacks on #31. Uses the frozen v0.7 structural report at cc9c600 and upstream e2e0370cae38ddf8a944581bbabdbce4c56377a6. All 48 missing-target occurrences from Acts 513 (25) and 293 (23) are retained. These are known-cluster review hypotheses, not an independent precision/recall estimate.

| Category | Occurrences |
| --- | ---: |
| Next-section headings attached to prior body | 23 |
| Cross-instrument scope; target file body present | 8 |
| Cross-instrument scope; target outside selected index | 17 |
| Total | 48 |

The resolver uses a pinned README arrangement of sections, exact terminal heading match with the next provision, and explicitly designated principal-law chapter intervals. Seven chapter declarations are checked. It identifies source spans, rejects ambiguous occurrences and refuses to propagate scope in the absence of a supported amendment instruction or explicit named reference. It is restricted to the two studied Acts. The selected principal-law index pins 409 section files in the Petroleum (Income Tax) and Customs Acts. Seven distinct target file bodies checked; two references share Customs s96. The unindexed cases include 15 Income Tax Act references, one Sales Tax Act 1972 reference and one Sarawak Stamp Ordinance reference. These are not findings that the referenced law or provisions are absent from all authoritative sources.

Act 513 pp.6–7 of the 2006 reprint, available at https://resourcegovernance.org/sites/default/files/Finance%20Act%201994.pdf, were visually inspected for sample next-heading boundaries. All 23 heading matches also have pinned following-file or arrangement evidence; not all 23 individually visually checked in the PDF. Act 293 p.10 was independently checked against the AGC English reprint. See report for source hashes and limitations.

## New substantive lead: Act 293 s3

The 2006 English reprint, AGC page 10, lists section 22 among the exclusions in s3(1) but section 2 instead of 22 in s3(2). The union of explicit special lists in subsections (2)–(4) omits 22 and contains extra 2. Each set has 18 identifiers, so a count-only check would miss the inconsistency. Section 22 is a substantive amendment of Income Tax Act s145; s2 is in Chapter I. Section 1 says effect is as provided by the Act. This is an observed literal list discrepancy, not a finding that section 22 never came into force. Other legal commencement rules, the original Gazette, authoritative language, correction and amendments have not been resolved. A secondary transcription has 22. The proposed one-token replacement is hypothetical only.

Four generated Lean declarations check the two list differences and both directions of the hypothetical repair. The generator and eight list assertions ran in V8; the Lean kernel has NOT executed. The existing formal stack now has a distinct kernel gate for Finance293Commencement.lean. This proof concerns literal identifier membership, not the legal consequences of the text.

## Reproduce

    node scripts/validate_finance_scope.mjs .cache/malaysia-law
    lean formal/Finance293Commencement.lean

13 parser assertions, ten reconciliation negative controls and eight commencement assertions passed in V8 (31 assertions/controls in total). The offline validator checks original corpus SHA256, Git source and target hashes, tree inventories, following headings, chapter declarations, both frozen baseline reports and regeneration of the Lean source. The full exact-checkout CLI and Lean kernel checks remain pending. No raw legislation is redistributed. Original frozen baseline counts are unchanged: 43 + 48 = 91 of the 440 missing-target occurrences have now been classified for review, 349 not yet investigated; 17 of these 48 still require target coverage review.
