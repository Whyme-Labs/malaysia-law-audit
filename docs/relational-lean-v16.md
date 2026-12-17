# v0.16: finite relational Lean proof export

Refs #19 and #4. Stacks on PR #18. The exporter independently lowers the pinned v0.14 relational rule AST to symbolic Boolean expressions over explicit finite domains, rather than embedding precomputed truth values. Existential and universal quantifiers become finite disjunctions and conjunctions; equality compares the bound typed objects; exceptions negate their actual translated expression. The fixtures have complete facts by construction; unlisted facts are false only inside these synthetic worlds. Rule date and regional scope are checked before translation. All five statutory rule abstractions are covered, together with synthetic hard-conflict and nested quantifier controls.

## Measured

    {
      "scenarios": 4,
      "worlds": 100,
      "claim_formulas": 27,
      "claim_comparisons": 408,
      "evaluator_disagreements": 0,
      "reference_disagreements": 0,
      "mutation_formulas": 5,
      "mutation_comparisons": 128,
      "mutation_disagreements": 20,
      "mutation_witnesses": 5
    }

There are 27 universally quantified-over-Boolean-input theorem declarations, proved by explicit cases and reflexivity if accepted by Lean, and five closed mutation witness theorems using decide. The latter represent three mutation families (wrong breach, wrong request, split existential certificate). Two breach events and two portability events produce separate witnesses. The three families induce 20 wrong ground outcomes, matching v0.14. No native_decide, sorry, or added axioms are used. The four fixture families include 100 complete worlds; the 408 baseline comparisons include all sender/receiver pairs for portability and both plants for joint hard-conflict and forall-exists controls. Every translated result is checked against an independently written fixture reference formula and the existing evaluator.

These proofs are conditional mathematical claims over tiny, fixed domains, not a proof that the rule extraction or statutory interpretation is correct. The generator verifies neither an unbounded domain nor the full three-valued unknown-fact engine. The source corpus remains pinned by the inherited validators. Lean source is generated and reproduced by the V8 experiment in this session; the Lean kernel has not been run here. Exact-checkout and Node CLI runs are still required before merging.

## Reproduction

    node scripts/validate_relational_lean.mjs
    node scripts/validate_relational_lean.mjs --kernel /tmp/law-relational-kernel-v16
    bash scripts/validate_research_stack.sh .cache/malaysia-law /tmp/law-stack-v16

Use an existing Lean 4 toolchain. No installation, network, or merging is performed. The kernel output directory must not already exist. The consolidated script includes both the prior v0.9 Lean check and the new relational check. A missing compiler or failed compilation is not reported as success.
