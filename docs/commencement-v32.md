# v0.32: Typed commencement evidence

Refs #41, #39, #37, #7, #32. Base: v0.31 green run 48548660811, commit 478e1613b874b46f50c419ca231c83fff7879a3f.

The engine independently replays all 84 source operation candidates and the two literal dependency edges. It binds the amending section (not the principal-law target number) to its explicitly mapped chapter's commencement provision. Every statement block is retained with source blob and line bounds; unsupported grammar, partial selectors, overlap and unverified jurisdiction remain explicit. It never uses README reprint dates as legal commencement.

Calendar dates, assessment-year intervals, financial-year start labels and unresolved Act-commencement events have separate axes. Only single textual labels on the same axis and aligned instrument/principal can be compared as literal start labels. Such equality or order does not establish effective legal chronology. Cross-instrument pairs remain deferred. All 84 actual legal replays remain ineligible pending authoritative commencement, territorial scope, and reviewed starting state.

Source-bound controls: Act 639 sections 17 and 19 (YA 2005); Act 683 sections 24 and 25 (YA 2008). These four operations form the two positional-dependency pairs. The general literal exclusion-list check also independently reproduces Act 293 s3's excluded 22 versus unexpected 2 (see #32); this is not a fresh legal-defect claim. The source is the pinned corpus, not a newly retrieved authoritative Gazette.

Lean independently proves scope and axis separation and closed comparison examples. It does not prove the parser correct or the legal effect of the source. Unit tests cover calendar and assessment ranges, mixed and qualified scopes, overlap, relative events and an independently computed finite comparison oracle.

```bash
python3 commencement_v32.py --self-test
python3 commencement_v32.py .cache/malaysia-law --context /tmp/reference-context-v30.json --replay /tmp/amendment-replay-v31.json --output /tmp/commencement-v32.json
lean formal/CommencementEvidence.lean
```

The consolidated home-ci-01 validation stack generates the metadata-only report. Observed corpus counts and compiler success must be checked in CI.
