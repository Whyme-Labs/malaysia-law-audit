# v0.21–v0.23: source-bound temporal audit and evidence packets

Refs #25 and #4. Stacks on #24. Integrates frozen quantitative extraction, a separate developer-authored interpretation plan, numeric fixtures and the typed v0.19 engine. Source pins: 17 anchors across six source files, nine quantities, four reference links. The initial integration run failed because v0.19 raw activation already accounts for exceptions. The corrected adapter preserves the unqualified trigger separately; a regression witness verifies the distinction.

The Act 177 s20(1A) ordinary limitation concerns the Director General entertaining a representation. Act 753 s8(6) concerns filing by the employee. These are distinct actions; the comparison is a named review bridge, not a hard conflict. Under the explicit notwithstanding hypothesis, a timely special filing displaces the ordinary time limit. Witness: day zero dismissal/notice expiry, complaint dismissal communicated on day 75, filing on day 76; ordinary limit 60, special limit 105. Other admissibility questions remain open. Filing before dismissal and missing facts are deferred. Outside the timely special window no overall legal conclusion is drawn. No current commencement or calendar interpretation claim.

The remaining three packets show conditional PDPA extension (21 + 14 days), OSHA staffing threshold and deemed satisfaction, and distinct company/LLP filing events. Due flags mean threshold reached, not violation. LLP first-declaration months and extension scenarios defer. All rule models are synthetic review-only interpretations even when pinned to statutory source text.

## Experiment
```json
{
  "retirement_worlds": 2432,
  "raw_window_tensions": 246,
  "residual_window_tensions": 0,
  "hard_conflicts": 0,
  "pdpa_worlds": 92,
  "osha_worlds": 44,
  "entity_worlds": 98,
  "deferred_controls": 9,
  "mutation_disagreements": {
    "ignore_override": 246,
    "wrong_special_anchor": 308,
    "ignore_pending": 1074,
    "extension_anchor": 21,
    "exclusive_threshold": 1,
    "ignore_deeming": 6,
    "conflate_entity_deadlines": 42
  }
}
```

12 assertion groups passed. Independent fixed-value reference formulas match every scenario. The raw window tensions are repeated synthetic situations, not defects or distinct actual cases. Mutation counts measure alternative formula disagreements only. Source pin, amount and reference-target corruptions are rejected. No hard conflict was promoted.

## Reproduction
    node scripts/validate_temporal_audit.mjs .cache/malaysia-law
    bash scripts/validate_research_stack.sh .cache/malaysia-law /tmp/law-stack-v23

V8 module execution and connector source pin checks passed. Node exact-checkout validation, Lean kernel compilation, independent interpretation and authoritative current-text review remain pending. No new Lean proof of temporal logic. The pilot is not a general automatic cross-Act search and does not redistribute raw law.
