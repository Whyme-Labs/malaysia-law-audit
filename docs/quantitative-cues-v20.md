# v0.20: quantitative legislative cue extraction

Refs #23 and #4. Stacks on #22. Separate versioned review-only extractor; v0.15 binding grammar and earlier reports remain frozen. Extracts explicit upper-bound temporal surface cues (within/not later than/no later than), relative anchor markers (from/of/after/before), literal numbers (0–9999), unit and explicit working/business/clear/calendar qualifiers, and supported employee-count inequality cues. Preserves exact UTF-16 source spans, unresolved binding, and pending list attachment. It never converts months to days or computes a legal deadline. Applicability, start-event identity, period counting, exclusions, extensions, deeming and interpretation must still be reviewed. It does not emit executable relational IR.

## Results

| Set | Anchors | Exact signature matches | Candidate lines |
|---|---:|---:|---:|
| Visible development | 17 | 17 | 7 |
| Post-freeze challenge | 19 | 18 | 8 |

22 synthetic checks passed. The extractor was frozen at `16fa7ef06b2f256a85b77f4a494ad84054f050b4` before retrieving challenge provisions. The challenge adds the Limited Liability Partnerships Act 2012 and Minimum Retirement Age Act 2012 to the PDPA, Companies Act and OSHA amendment development sources. Across both sets this is four principal Acts plus the OSHA amending Act (five statutory domains). Challenge candidate detection TP/FP/FN: 8/0/1; zero wrong detected signatures. The challenge is a convenience sample, not a representative estimate; the only count-threshold statutory development example is OSHA, and the holdout does not independently test employee-count extraction. The PDPA correction-refusal line is structurally parallel to a development line.

The miss is Act 753 section 8(1), where the pinned corpus reads an apparent misspelling of the deadline cue. The intended 60-day quantity was annotated but the frozen extractor deferred. This is a corpus observation only, not a verified drafting error in the official Act. Do not repair the test after seeing it. Other out-of-scope constructions include age thresholds, implicit periods and statutory references to periods; they are deferred for this restricted task, not treated as absent obligations. Extensions remain unresolved even where an ordinary bound is extracted.

## Reproduction

    node scripts/validate_quantitative_cues.mjs .cache/malaysia-law
    bash scripts/validate_research_stack.sh .cache/malaysia-law /tmp/law-stack-v20

The validator checks pinned revision and exact bytes, realpath containment, spans, signatures, reports and frozen parser blob. V8 executed all module functions and connector blob checks; offline Node checkout replay and Lean kernel compilation pending. No raw law is added to this public repository. Only source anchors, derived metadata and synthetic fixtures are stored.
