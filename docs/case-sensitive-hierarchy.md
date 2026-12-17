# Case-sensitive hierarchy correction

Follow-up to the frozen v0.12 experiment in PR #15. Uppercase sub-subparagraphs must not be lowercased into ordinary paragraphs. The separate `clause_tree_case.mjs` parser preserves uppercase labels under a roman-numbered subparagraph, recognizes a return to the roman level, and defers orphan uppercase labels or unexpected sequences. Existing frozen v0.11/v0.12 modules and reports are untouched.

The 16 synthetic assertions passed in V8. All four originally failing ancestry checks in pinned PDPA s40 now pass, with zero structural issues on that file. This is a targeted regression, not a new accuracy estimate or proof of correct interpretation. The parser is not yet substituted into the frozen proposition pipeline; integration and broader structural evaluation remain pending. No raw legislation is included.

```sh
node scripts/validate_case_hierarchy.mjs
node scripts/validate_case_hierarchy.mjs .cache/malaysia-law
```

The full local-checkout Node validator and Lean compiler have not been executed here. All candidates remain review-only.
