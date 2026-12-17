# v0.24: conservative cross-Act discovery

Refs #27 and #25. Stacks on #26. Discovers named Act references within a leading notwithstanding/subject-to clause up to its first comma; exact README title and unique section filename resolution. References outside that clause are not attached. Missing or ambiguous titles/files, mismatched Act numbers, generic overrides and missing boundaries defer. Subsection identity, legislative context, dates, binding and applicability are unresolved; the output is never a confirmed conflict. Quantities extracted on the same line are explicitly unbound associations. Does not cover inline qualifiers, references without a named Act, multiple-section lists, other legislative contexts, page-only files, subordinate legislation or bilingual texts.

The selected six-file experiment used five principal Acts and a deliberately partial metadata index. It found 1 manually annotated supported candidate and 7 deferred rows. 14 synthetic tests pass, including duplicate file, unknown title, scope boundary and source span controls. The Act 753 s8(6) to Act 177 s20(1A) candidate is discovered without a manually supplied link. This is not a representative benchmark or nationwide recall estimate. The full offline scan is implemented but has not been executed here.

    node scripts/scan_cross_act.mjs .cache/malaysia-law --benchmark
    node scripts/scan_cross_act.mjs .cache/malaysia-law --scan /tmp/law-cross-act-v24

The offline scanner derives exact titles and section file inventories from the pinned clean local corpus. Writes only metadata to a new output directory outside the corpus. Source read failures produce nonzero exit status; unsupported syntax is not a proven absence of dependencies. Node exact-checkout gate and Lean kernel checks remain pending; V8 function tests and source blob checks ran here.
