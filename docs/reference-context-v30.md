# v0.30: Automated context triage and literal amendment dependencies

Refs #37, #36, #29. Base: verified v0.29 commit 266adde1b4ac30e74fda5a97c0740d1f018efc6b.

The automatic classifier consumes the exact 459-token span index. It uniquely binds and preserves 132 earlier review rows (113 missing and 19 inactive) and evaluates the remaining 327 missing candidates. No previous review is overwritten. New results are hypotheses, not completed legal reviews.

Three narrow evidence mechanisms: exact terminal next-heading matches with corroborating arrangement and following-file heading; explicit Finance Act section-2 principal-Act/chapter mapping with a corroborating chapter commencement heading and principal designation; literal whole-section operation agreement between heading, amendment instruction and inserted/replacement section label. Embedded amendment references retain a possible principal only, not an inferred binding. Direct anchors include a snapshot target-file state, which is not a historical or current-law verification.

Whole-section insertion anchors can interact with earlier/later deletion or insertion operations in the same amending instrument and principal Act. The graph records literal anchor relationships, not chronological/legal ordering. The known Act 683 sections 24–25 dependency is a hard regression gate. The 22 Act 683 role/Act classifications and 23 prior finance next-heading cases are development comparisons, not independent accuracy estimates; disagreements are recorded rather than suppressed.

```bash
python3 reference_context_v30.py --self-test
python3 reference_context_v30.py .cache/malaysia-law --spans /tmp/reference-spans.json --output /tmp/reference-context-v30.json
```

No source provision text is included in the report. No automatic IR eligibility or confirmed defect. The consolidated home-ci-01 job produces both metadata indexes; observed corpus results require a completed runner execution.
