# v0.17-v0.19: partial information, override hypotheses and minimum conflict certificates

Refs #21 and #4. Stacks on #20; preserves all earlier frozen modules. Three integrated milestones share one event-level completion space.

## Semantics

For fixed finite typed domains, date, region and known facts, omitted and null-valued facts are unknown, not false. Each unknown ground atom has one shared Boolean value in a completion. Raw activation is the original rule condition AND NOT its exception. For an explicit acyclic higher-to-lower policy, effective activation is raw activation AND NOT (any effective direct blocker of the same grounded event). This is a chosen, review-only priority hypothesis, not an inferred legal hierarchy. A suppressed intermediate blocker does not suppress another rule. No transitive edge is inferred. Policies require same event signature, opposing modes, date/region scope and a rationale; synthetic edges require a synthetic endpoint and cannot claim legislative sources. Source-linked hypotheses require existing pinned source IDs, which are necessary but not sufficient evidence. Cycles (even across disjoint scopes), duplicate pairs, and ambiguous multiple rule instances for one event are rejected. Synthetic rules are opt-in.

Hard conflicts are simultaneous effective must/must_not for the same grounded event. May/must_not is a distinct permission overlap. Status is certain if all completions satisfy the formula, possible if some but not all, none if zero. The event-wide cap is eight unknowns; exceeding it defers the event. Additional ground instance, expression, pair and evaluation-work budgets reject oversized problems rather than report incomplete search as success.

For each effective conflict, both sufficient truth and sufficient falsity certificates are computed. A cube fixes a subset of unknown facts and requires the target result in every remaining completion. Search all subsets in ascending cardinality and every compatible projection until no counterexample projection exists. Thus the first cube has minimum cardinality among all sufficient cubes within this fixed unknown set. Null means no sufficient cube exists; a zero-fact cube means the target is already certain. This is not the minimum set of all original statutory facts, a proof of causality, or an unrestricted-domain certificate.

## Experiments

```json
{
  "certificate_partial_states": 729,
  "certificate_completion_checks": 4096,
  "legacy_status_checks": 729,
  "minimum_cardinality_checks": 2618,
  "cube_completions_checked": 5567,
  "override_partial_states": 81,
  "override_completion_checks": 256,
  "override_rule_checks": 972,
  "override_conflict_checks": 648,
  "all_boolean_functions": 256,
  "boolean_minimum_checks": 512,
  "mutation_disagreements": {
    "missing_override": 64,
    "raw_blocker": 32,
    "unknown_false": 315,
    "permission_as_obligation": 80
  }
}
```

23 assertion groups passed in V8. For the pinned OSHA certificate abstraction plus synthetic mandatory-operation rule, all 729 ternary input states were checked, totaling 4096 completion evaluations. An independently written closed-form minimum-cardinality oracle checks both force-true and force-false certificates. The all-unknown case needs two facts to force the conflict (one failed requirement per certificate) or three to rule it out (one complete certificate witness). These are conditional model findings, not legal advice. 729 legacy status comparisons matched.

The four-rule synthetic precedence experiment covers every one of 81 partial input states and 256 completions, checking raw/effective/suppressed rules and raw/effective conflict statuses against an independent reference formula. Another independent ternary-refinement oracle verifies the certificate sizes and sufficiency. All 256 possible Boolean functions on three variables are also tested for globally minimum true and false certificates. The mutation counts measure disagreement with explicit reference formulas, not independently adjudicated legislative errors; repeated complete assignments appear across partial states.

## Reproduction

```sh
node scripts/validate_partial_precedence.mjs
bash scripts/validate_research_stack.sh .cache/malaysia-law /tmp/law-stack-v19
```

The new Node validator reproduces the committed report and pins the base model and engine blobs. The consolidated gate is added before the existing Lean gates. Module functions executed in V8; standalone Node CLI, exact-checkout validation and Lean kernel compilation remain pending. This milestone does not export new Lean proofs or claim kernel verification of the override or minimization algorithm. No real statutory priority policy has been approved.
