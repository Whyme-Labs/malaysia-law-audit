# Malaysia Law Audit v0.4

9 December 2026. Public-data research prototype, not legal advice or an authoritative consolidation.

## Reproduce

Python 3.10+; no external dependencies. This archive includes code, source manifests (pinned commits and Git blob SHA-1s), outputs and tests, but not complete third-party legislative source files. Use a Git checkout containing the indicated historical commits or the public raw GitHub endpoints. A shallow clone is insufficient for the historical replay unless the requisite commits are fetched separately.

```sh
python amendment_audit.py --self-test
python research_audit.py --self-test
python scoped_replay.py --self-test
python bounded_logic.py --self-test
python scoped_replay.py --output replay_report.json
# Or use a full, locally available checkout:
python scoped_replay.py --repo /path/to/malaysia-law --output replay_report.json
python scoped_replay.py --repo /path/to/malaysia-law --as-of 2025-01-01
python bounded_logic.py --output logic_report.json
```

## v0.4 experiments

- Historical replay of Act A1727 sections 4, 5, 8, 10, 11, 12 and 13 against Act 709 sections 5, 9, 21, 48, 67, 129 and 136. Retrieved the 21 public Markdown files through GitHub, transcribed into a temporary local cache, and checked each exact Git blob SHA-1 before running Python. The manifest records the source paths and historical revisions. The old principal text is taken from the parent of the 1 January 2025 amendment commit. The comparison text is taken from the later folder-rename commit. The amendment sources are pinned to the observed main commit. No full corpus clone was possible in this environment. The raw HTTPS and local-checkout reproduction paths are implemented but not exercised here; the hash-verified cache path was exercised.
- Automatic extraction of 30 operations from actual amendment prose. Uses a deliberately restricted grammar and hierarchical scope resolution, and applies the A1727 section 2 renaming rule in the sampled sections from its effective date, except section 9. Six section batches applied (28 operations); section 67 blocked on the first operation, and its second operation was not executed. Five resulting texts match the consolidated Git text after whitespace and small-cap section-label normalization. Section 48 differs only in the punctuation following an editorial deletion marker (period versus semicolon). Comparison uses the repository consolidation, not an independent full-text comparison against the official PDF for every section.
- All 21 successfully executed text-anchor operations each tested with a nonexistent anchor and duplicated anchor in the actual pre-operation scope. 42/42 mutations blocked without changing the respective input. This is not a population-level error-detection recall estimate. Temporal regression checks on 2024-12-31, 2025-01-01, 2025-03-31, 2025-04-01 and 2025-06-01 apply the curated commencement schedule; see temporal_regression.json. June amendments are not replayed in these seven cases.
- MY-SEM-0001: the definition of requestor in section 4 names portability requests and relevant persons; the residual limb of relevant person mentions authorization for access and correction requests, while section 43A grants the operative request right to a data subject. Sections 30 and 34 expressly refer to requestors. Official 2026 reprint pages 15, 34, 38 and 48 checked visually. A hand-encoded 64-world finite model compares the express actor role test with the definitional actor role test, obtaining five differing witnesses. The portability-only representative falls outside the simplified residual definition. This is a potential scope gap, not proof that representation is legally prohibited or that the legislature made an error. Agency law, other applicable provisions, regulations, guidance and legal intent require further review.
- Bounded obligation conflict checker: section 12B notification rules are a negative control. Across the four combinations of the two trigger predicates, no contradiction exists in the manually modeled obligations. An injected opposite obligation yields one witness. Timing, all exemptions and enforcement pathways are outside the model.
- 38 automated unit tests passed across v0.2 through v0.4. Prior numerical mutation experiment also preserved in report.json.

## Limits and safeguards

General amendment extraction is still restricted; special definitions, whole-Act global amendments with complex exceptions, division additions, schedule-table edits, other languages, transitional rules and complicated nested numbering require additional parsing. Scope parsing uses line layout and enumerator heuristics for the tested format, and must not be used on arbitrary PDFs without validation. Only selected principal sections are replayed. Dates are curated from the published commencement notice; automated notice extraction is not implemented. A hash proves exact corpus input identity, not that the source is legally authoritative or complete. Unknown grammar and missing/nonunique anchors block replay. The engine generates research candidates; it never silently edits upstream law. No government bulk access, paid data, GitHub write, or lawyer review took place.
