# v0.14: typed relational bindings and finite quantifier semantics

Stacked on #16, refs #4. This is a manual, review-only binding of selected statutory abstractions, not an automatic translation of the v0.13 skeletons. It adds typed finite entity domains, relational predicates, explicit universally instantiated rule variables, existential/universal condition quantifiers, typed equality and exact event identities. A model or world with undeclared variables, inconsistent types, missing source metadata or unspecified evidence scope is rejected.

## Model and evidence

The model has seven sorts, 15 predicate signatures (including one synthetic control), five event signatures, five statutory rule abstractions and one explicitly synthetic rule. Six source anchors across three pinned files were checked against the upstream connector's blob IDs and nonempty line ranges. Commencement dates and applicability assumptions are inherited from the earlier v0.9 research model; they are not fresh legal determinations. The OSHA anchor is a section inserted by an amending Act, manually located rather than inferred from the enclosing amendment heading. Source texts are not committed.

PDPA s12B: controller, breach and subject identity are preserved. PDPA s43A: subject, source controller, destination controller and request identity are preserved. OSHA s27D(1): the exception requires one certificate that relates to the same plant, is valid and has an eligible issuer. Direct operation is modeled; causing or permitting operation, certificate termination, legal representation, procedural deadlines and external applicability are not fully modeled.

## Finite semantics

The world explicitly declares a closed simulated universe (up to eight identities per sort); omission of a ground fact means unknown, not false. Each activation enumerates compatible completions of its grounded predicates up to a configurable unknown-fact bound, returning certain, possible, none or deferred. Shared unknown predicates use a single truth assignment. Empty domains have ordinary finite quantifier semantics only under the explicit closed-universe assumption. Open domains are rejected, not assumed empty. Quantified variables cannot shadow existing variables. Exact event identity and joint satisfiability, rather than separate possibility flags, determine conflict candidates.

Different sorts have disjoint simulated identifiers; cross-role identity of a real individual is not modeled. Unknown facts are otherwise unconstrained; possible completions need not describe feasible real circumstances. Grounding and conflict caps bound resource use. The implementation is a finite, conditional evaluator, not an unbounded first-order theorem prover.

## Experiments

| Mutation | Worlds | Ground instance checks | Baseline disagreements | Mutant disagreements |
| --- | ---: | ---: | ---: | ---: |
| Harm of a different breach activates notification | 16 | 32 | 0 | 4 |
| Receipt of a different portability request activates transmission | 16 | 32 | 0 | 4 |
| Split same-certificate existential into three independent existential witnesses | 64 | 64 | 0 | 12 |
| Total | 96 | 128 | 0 | 20 |

All 28 assertions passed in V8; the exhaustive subtests compare against directly computed expected statuses and preserve concrete counterexamples. The separate tests check same-plant scope, event identity, synthetic-control isolation, partial information, correlated unknown facts, joint conflict satisfiability, forall/exists, malformed types, unknown jurisdiction, date boundaries, source metadata and finite-domain assumptions. They are synthetic simulations of manually bound clauses, not findings that real actors violated legislation.

## Reproduction

```sh
node scripts/validate_relational_ir.mjs
node scripts/validate_relational_ir.mjs .cache/malaysia-law
bash scripts/validate_research_stack.sh .cache/malaysia-law /tmp/malaysia-law-research-v14
```

The first command reproduces the finite benchmark; the second independently verifies actual checkout source bytes. The third runs the accumulated formal stack (v0.9 through v0.14), checks report reproduction, and invokes the existing v0.9 Lean gate. It records individual statuses and refuses to claim full success if the compiler is missing. Requires Python 3.10+, Node 18+, Git and Lean 4 for the final kernel gate. The exact-checkout Node CLI and consolidated shell script have not been executed end-to-end here. Lean is unavailable; v0.14 has no relational Lean exporter yet. The independent v0.8 commencement evidence PR #11 is not included.

Next: source-grounded predicate extraction candidates, reviewer acceptance and relation/quantifier annotations, independent semantic reference cases, and a formal relational backend. Do not promote these manually bound research rules to a production legal decision engine.
