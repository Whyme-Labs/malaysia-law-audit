# v0.28: Historical amendment references and occurrence-level conservation

Refs #34, #29, #2 and #4. Stacks on #33. The pinned corpus revision and frozen v0.7 baseline remain unchanged.

## Finance Act 2007 [Act 683]

All 22 baseline missing-target occurrences were matched to pinned source lines and explicit chapter designations. Section 2 maps the four named principal Acts to Chapters II–V. The README arrangement and four principal-designation provisions agree. The review results are historical interpretations requiring independent review.

| Role | Occurrences |
| --- | ---: |
| Direct amendment target | 1 |
| Insertion anchor | 5 |
| Deletion target | 3 |
| Replacement target | 2 |
| Embedded reference in amendment text | 10 |
| Prior-version reference | 1 |
| Total | 22 |

Twenty rows concern Act 53, one Act 378 and one Act 445. Ten rows match same-Act operation evidence. Sections 15, 20, 22, 24 and 25 provide five pinned operations. Section 51 deliberately refers to Act 53 section 108 prior to amendment; it is not a check of a current consolidation.

Sections 24 and 25 are especially useful as a test of an amendment engine: section 24 deletes section 110A, and section 25 inserts section 110B after section 110A. A destructive sequential implementation may lose the insertion anchor. This is a literal operation-order dependency, not proof of a defect in the Act. No legal execution order, effective date or current-law target state is inferred. Preserve positional anchors/tombstones in any future amendment replay.

## Cumulative reference ledger

The four reviewed instrument reports account for 113 uniquely matched occurrences. Source path, line, target identifier and source SHA256 form a line-level key, not a guaranteed occurrence ID. The frozen scanner can emit repeated matches at the same key. The ledger preserves the multiplicity of unreviewed keys, rejects ambiguous reviewed matches and records collision diagnostics; it does not deduplicate the baseline. The baseline summary gives 440 missing occurrences; 327 are not yet classified. None of the reviewed cases is a confirmed current legal defect.

| Review category | Occurrences |
| --- | ---: |
| Extraction artefact | 24 |
| Cross-instrument target file present | 48 |
| Target coverage gap in selected index | 19 |
| Historical context only | 22 |
| Total classified | 113 |

V8 execution checked all 22 source classifications, four chapter designations, five operation evidence rows, 12 historical-review negative controls, four operation mutations and nine ledger negative controls. The selected four baseline reports and frozen baseline summary were retrieved from GitHub; all 113 identities matched. The first home-ci-01 checkout replay (run 48499858522) passed 22 consolidated gates and exposed the line-key collision bug in this ledger. The correction pins the full baseline Git tree and adds an explicit positive regression control for repeated unreviewed keys. The corrected complete replay and Lean gates require a successful CI run. The figures are known-cluster coverage, not a random precision/recall benchmark or nationwide defect count. No source text redistributed. No new Lean claims.

## Reproduce

```bash
node scripts/validate_finance_683.mjs .cache/malaysia-law
bash scripts/validate_research_stack.sh .cache/malaysia-law /path/to/new-validation-output
```

The next highest remaining clusters are Acts 693 (19) and 851 (18). Apply the role-aware context method without reusing Act 683-specific hypotheses as general law. Separately validate original Gazette and Malay text for Act 293 s3 (#32), and run the stacked Node/Python/Lean gates on a connected machine.
