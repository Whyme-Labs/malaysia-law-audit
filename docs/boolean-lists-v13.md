# v0.13: nested Boolean list skeletons

Stacked on #15; refs #4. `proposition_tree_v13.mjs` is a versioned copy of the v0.12 proposition layer using the case-preserving parser. The frozen v0.12 sources and reports are unchanged. All 20 proposition and 16 hierarchy synthetic assertions pass in V8 with the integrated parser; four known PDPA s40 ancestry paths and their inherited lead-in source lines are checked in the new report. This does not assert correct parsing of all statutory layouts.

`boolean_lists.mjs` reconstructs a review-only grouping candidate from a source anchor and its labelled descendants. It requires a list lead-in, homogeneous structural child kinds and an explicit terminal AND/OR cue at the penultimate active sibling boundary. It preserves connector evidence by source line and UTF-16 offsets. The terminal connector of a nested group's last child is interpreted only at the outer boundary, not at both levels. Explicit deleted leaf slots are recorded and excluded. Mixed sibling connectives, unsupported labels, empty or multiline nodes and absent terminal connectives defer. A punctuation cue is not itself a legal interpretation.

The separate binding API requires an explicit review assumption for every nested lead-in: conjunctive qualifier or frame only. The root lead-in, negation, modal effects, applicable exemptions, legal priority, dates, jurisdiction and referenced provisions are not bound. Individual leaf lines are opaque Boolean atoms rather than extracted predicates. Unknown values are errors, not false. Every output is IR-ineligible.

## Experiments

Pin: `e2e0370cae38ddf8a944581bbabdbce4c56377a6`. The manually transcribed comparison formulas in the manifest use the same explicitly stated qualifier assumptions; these are developer-authored references, not independent legal annotations.

| Anchor | Assignments | Disagreements | Operator mutations detected |
| --- | ---: | ---: | ---: |
| PDPA s40(1) | 131072 | 0 | 7/7 |
| PDPA s129(2) | 4 | 0 | 1/1 |
| PDPA s129(3) | 4096 | 0 | 5/5 |
| Constitution Art49A(1) | 16 | 0 | 3/3 |
| Constitution Art49A(2) | 8 | 0 | 1/1 |
| Total | 135196 | 0 | 17/17 |

All six initial grouping cases match, including a structural-only Companies Act s9 example where a conditional requirement prevents unconditional semantic binding. The operator mutations required a further 938044 assignment comparisons and each has a concrete counterexample. The model makes no claim about the feasibility of any assignment in the real world. The 18 new synthetic assertions passed.

After freezing the grouping implementation, 11 convenience-selected anchors were annotated before evaluation. Seven reconstructed skeletons and four deferrals matched their expected outputs. This is a structural benchmark (some documents were seen previously), not independent semantic extraction accuracy or an estimate of national coverage. In particular, Article 10 lists lack explicit terminal connectors and are deferred. PDPA ss6–8 include negative and modal contexts that must not be collapsed into an affirmative permission formula.

## Reproduction

With Node 18+ and an existing checkout of the pinned corpus:

```sh
node scripts/validate_boolean_lists.mjs .cache/malaysia-law
```

The validator verifies exact implementation and source Git blobs, reruns all three synthetic suites, checks the full results including mutation witnesses, and reproduces the structural challenge and hierarchy integration. Source connector hashes were checked during the V8 experiments; the offline Node validator has not yet been run on the full checkout. No raw legal text is committed. Lean kernel validation remains pending, as does independently reviewed predicate extraction and application of exceptions, priority and temporal scope.

Next: typed predicate and actor bindings with source spans and explicit identity/quantifier scope; represent negative qualification and conditional requirements without flattening list punctuation into normative conjunctions. Do not automatically promote reconstructed formulas.
