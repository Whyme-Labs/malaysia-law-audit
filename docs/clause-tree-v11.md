# v0.11: structural clause trees and context-aware rule cues

Stacked on #13, refs #4. A provision is represented as a tree of subsections, paragraphs, subparagraphs and separate adjunct/proviso nodes, with physical source-line spans and ancestor links. This is a structural evidence layer, not a formal semantic translation. Exceptions and provisos have unconfirmed legal attachment even when assigned a structural parent. The parser flags duplicate or ambiguous labels; no rule is automatically promoted into verified IR. The input text is not included in outputs.

## Measured results

| Sample | v0.10 exact | v0.11 exact | Interpretation |
| --- | ---: | ---: | --- |
| Initial sample | 91/91 | 91/91 | Regression |
| Former challenge | 31/37 | 37/37 | Regression, failures informed changes |
| New six-file challenge | 35/42 | 35/42 | No improvement on this sample |

Fourteen synthetic regression assertions pass. Ten manually selected source-hierarchy checks (PDPA ss45/129, Companies Act s68, Contracts Act s19, Constitution Art49A) pass. They test ancestry, not legal interpretation. The prior 128 labelled lines remain regression tests; the six previous classification failures have been corrected. The frozen v0.11 parser evaluated a further six files, 42 nonblank body lines: TP 11, FP 0, FN 2; precision 11/11, recall 11/13, exact classification 35/42. The old classifier has the same counts on that sample. All 22 files are at the pinned corpus revision; source blob identifiers were checked against the GitHub responses. Single-reviewer convenience annotations, not a representative or independently validated sample. No nationwide accuracy claim.

## Failure analysis

The new challenge preserves seven classification errors. Evidence Act s101(2): a definition without an explicit means cue. Evidence Act s114: an instruction inside the illustrations block, currently incorrectly classified as illustration; do not assume illustrative blocks have no operative significance. Contracts Act s65: multiple effects on one line. Companies Act s213(2)(a): embedded modal in an inherited list. Interpretation Acts s19(1)-(3): commencement and applicability statements misclassified as actor duties. The next layer must split mixed statements into separate propositions, preserve possible operative cues in illustrative context, and distinguish constitutive effects from deontic rules. The challenge must remain frozen when doing so.

## Reproduce locally

Requires Node 18+, existing clean pinned corpus checkout. The validator reads source bytes, independently calculates Git blob hashes, recomputes all three reports and ten hierarchy checks, and executes synthetic tests. No source files are written.

```sh
node test_clause_tree.mjs
node scripts/validate_clause_tree.mjs .cache/malaysia-law
```

Implementation functions and tests were executed in V8 using the serialized committed module functions against pinned source files. The Node full-checkout replay has not yet been run. The clause parser only handles line-leading labels and supported provision headings, with conservative heuristic parent selection. It is not an exhaustive parse of Malaysian statutory layouts, and the new challenge shows its current limits. Lean kernel compilation remains a separate pending validation gate from #13.
