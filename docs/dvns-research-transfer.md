# DVNS Law research transfer (v0.45–v0.47)

Reference: [dg996/dvns-law](https://github.com/dg996/dvns-law), especially [METODO.md](https://github.com/dg996/dvns-law/blob/main/METODO.md), [RIPRODURRE.md](https://github.com/dg996/dvns-law/blob/main/RIPRODURRE.md), [Model.lean](https://github.com/dg996/dvns-law/blob/main/DvnsLean/Model.lean), [Testo.lean](https://github.com/dg996/dvns-law/blob/main/DvnsLean/Testo.lean), and [Storico.lean](https://github.com/dg996/dvns-law/blob/main/DvnsLean/Storico.lean). Reviewed 2026-12-11 Malaysia time. Independent implementation, not a port of their code/data.

## Decisions

DVNS reports 245,190 acts processed and 1,658 published findings (1,054 certain, 604 probable); 96.9% is their own coverage estimate, not a measure of semantic formalization. Their reference-status checks account for the bulk of results. They also test calendar validity, adjacent repeated words/pairs, elapsed publication-relative deadlines, historical reference status and scheduled repeals. Each published case has a kernel-checked theorem. Their source verification and corpus acquisition are not fully reproducible from the public repository. Their 400-subsection sample estimates undetected faults, but is small, and the two reads were performed by the same agent.

We adopt a broad, inexpensive lexical pass alongside, not instead of, our scoped amendment replay. We keep extracted claims, kernel results and source review separate. Malaysia's pinned Markdown corpus does not supply a complete dated inventory of current/historical federal and state law, Gazette publication dates, or authoritative repeal and savings history. Thus the new scanner reports occurrences, never national coverage or actual legal invalidity.

## Acceptance and scope

- v0.45: all supported singular/list named section references throughout body lines, rather than leading qualifiers alone. Exact normalized title or consistent Act number with unique folder. Preserve unresolved titles, absent/unparsed inventories, same-instrument and deferred contexts. A deleted whole-section marker and absent indexed label are source observations, not proof of a broken legal reference.
- v0.46: English/Malay full Gregorian date tuples, conservative adjacent repeated function words and whitelisted pairs. Compare the date predicate against Python's standard-library calendar implementation across a full 400-year Gregorian cycle. No deadline chronology without verified publication dates; explicit deadline cues remain deferred.
- v0.47: generate an independent closed Lean witness per selected lexical or target-state observation, with ID-to-theorem index and exact codepoint/byte spans anchored to the pinned Git blob. Lean checks the encoded predicate, not the parser or original PDF. No `sorry`, no native evaluation workaround. Freeze a reproducible 300-file blind-review sample (200 reference-cue, 100 other), excluding Finance/amendment-designated files from the sample frame. Report both population denominators; the sample is file-level, not directly comparable to Italian subsection statistics.

The full pinned validation stack runs on home-ci-01. Reports and sample contain only metadata, limited lexical tokens/numeric tuples, not full statutory texts. The new branch is based on the v0.44 discrepancy suite; v0.43 target reconciliation remains in its separately validated PR.

## Review protocol

Review each sample file in two independent passes, ideally by different reviewers unaware of scanner outputs and each other's labels. Record issue type, exact location, official source/version, context or saving exception, evidence strength, and whether the file is suitable for review. Adjudicate disagreements independently. Report weighted within-frame estimates and uncertainty only after review, keeping nonresponse/unverifiable units explicit. Do not extrapolate Italian error rates or label every scanner match a defect. The sample output has null review/adjudication slots; none are fabricated.

## Subsequent work

1. Acquire dated primary source and repeal/commencement Gazette evidence, including state and subsidiary legislation. Measure coverage using official inventories.
2. Implement temporal intervals for reference source and target, plus dated substitution/savings links. Distinguish already invalid, subsequently invalid, saved and future-risk references.
3. Validate candidate precision by class and missed errors in the independent sample. Promote only source-reviewed findings. Generate a public evidence ledger with theorem and page-level provenance.
