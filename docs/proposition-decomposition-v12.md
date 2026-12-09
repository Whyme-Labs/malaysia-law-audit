# v0.12: review-only proposition decomposition and legal-effect cues

Stacked on #14, refs #4. The decomposition layer preserves the v0.11 clause tree, splits source lines only at conservative sentence/proviso boundaries, records UTF-16 source spans and local condition cues, and records ancestor lead-in candidates without inferring attachment. Unbalanced delimiters block splitting. Each candidate is review-required and IR-ineligible. Illustrations and appended notes retain context even when split. A possible instruction in an illustrations block is marked for review rather than presumed operative. Constitutive cues distinguish commencement, applicability, legal status and deeming from actor duties.

## Measurements

| Dataset | Lines | v0.11 exact | v0.12 exact | Candidate segments |
| --- | ---: | ---: | ---: | ---: |
| Initial | 91 | 91 | 91 | 97 |
| v0.10 challenge | 37 | 37 | 37 | 44 |
| v0.11 challenge | 42 | 35 | 42 | 50 |
| New v0.12 challenge | 42 | 31 | 31 | 42 |

20 synthetic assertions passed in V8. The 170 historical labels are regression cases; correcting the seven previous failures is not new accuracy evidence. The frozen classifier was tested on six additional convenience-selected pinned files (42 nonblank lines). It obtained 31/42 exact classifications, TP 15, FP 0, FN 4 (15/19 recall; same as v0.11 on that set). The 11 remaining errors and four failed fourth-level ancestry checks are explicitly retained. Source IDs returned by the connector were checked against manifests. No raw legislative texts committed. The Node validator is provided for independent byte-level checkout reproduction; it has not been run on the complete pinned checkout.

## Critical structural finding

PDPA s40(1)(b)(ii) and (iv) have uppercase (A)/(B) sub-subparagraphs. The inherited v0.11 parser lowercases them and misattaches them at paragraph level. All four selected ancestry checks fail, and the report flags duplicate labels. This is a potentially material condition-attachment defect; do not promote any candidate into verified IR. v0.12 preserves this failure rather than rewriting the frozen benchmark. A separate case-sensitive hierarchy correction is required.

## Limits

Candidate fragments are not extracted semantic propositions with verified actor, predicate, quantifier or exception binding. Coordinated effects inside one sentence are not generally split. Candidate segmentation count includes non-rule and illustrative text; do not describe 233 total segments as 233 formal rules. All line labels are single-reviewer research annotations, not independent legal ground truth. The new challenge is not random or blinded. Full Lean compilation remains pending.

## Reproduction

```sh
node test_proposition_tree.mjs
node scripts/validate_propositions.mjs .cache/malaysia-law
```

The validation script checks exact source bytes, span conservation, classifier hashes and reproduction of known errors; success means the benchmark was reproduced, not that all legal classifications are correct.
