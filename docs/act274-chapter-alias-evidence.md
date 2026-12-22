# Act 274: the same ordinance alias in two chapters

The [frozen wider screening report](https://github.com/Whyme-Labs/malaysia-law-audit/issues/37) contains 15 Act 274 occurrences in its `deferred` queue. This source-only replay checks **four** exact frozen occurrences from two paired First Schedule amendments. It does not review the other 11.

Section 2 on physical page 7 lists the amended instruments and corresponding chapters in order. Each of the two selected chapters then gives “the Ordinance” its own explicit name. Within that bounded chapter, the amending section introduces a First Schedule change. Neither the generic alias nor a matching reference number is enough to combine the two sources.

| Printed chapter | Printed local designation | First Schedule amending section | Frozen tokens and physical pages |
| --- | --- | --- | --- |
| V, p21 | Stamp Ordinance (Sabah), s27, p21 | s30, p22 | `5A` and `20A`, both on p24 |
| VI, p28 | Stamp Ordinance (Sarawak), s34, p29 | s35, p29 | `3A` on p31 and `20A` on p32 |

The item 27 and item 43 quotes on the selected pages are bounded by their local printed headings. Both `20A` occurrences remain separate IDs attached to distinct printed chapter contexts. The receipt does not establish the content or presence of those target sections in either Ordinance, current names, operation or legal effect. No frozen queue/disposition or inactive-reference coverage is changed.

## Exact inputs and replay

- [English AGC Act 274 reprint](https://lom.agc.gov.my/ilims/upload/portal/akta/outputaktap/2258390_BI/Act%20274-reprint%202006.pdf), the exact URL named by the frozen corpus. The cover records a 1 January 2006 amendment cutoff. 40 physical pages, 643,798 bytes, SHA-256 `770f3d09d07a5da00f3b454af82ce798d318eabc57bef6c6430446f2f6d9a994`.
- Export the raw `s-002.md`, `s-027.md`, `s-030.md`, `s-034.md`, and `s-035.md` files using `git show` from the [exact corpus subtree](https://github.com/lexifina/malaysia-law/tree/e2e0370cae38ddf8a944581bbabdbce4c56377a6/acts/1982/274-finance-no-2). The checker pins each file's exact SHA-256 and Git blob.
- Extract the pinned `reference-spans.json` and `reference-context-v30.json` from the [retained metadata artifact](https://github.com/Whyme-Labs/malaysia-law-audit/actions/runs/48503067972/artifacts/16382416037). The [Act 860 guide](act860-schedule-row20-evidence.md#exact-inputs-and-replay) gives both sidecar hashes and the reproducible fallback.

Run from the audit checkout with Python 3.10+ and Poppler:

```sh
python3 scripts/replay_act274_chapter_aliases.py \
  --agc-pdf /path/to/act274-agc.pdf --corpus-slices /path/to/pinned-files \
  --spans /path/to/reference-spans.json --context /path/to/reference-context-v30.json
```

Exit 0 emits four metadata-only occurrence records under two chapter contexts. Wrong bytes, conflicting chapter declarations, or unmatched quote/role boundaries fail with exit 2 and no receipt. This is an offline opt-in check, not a workflow gate. Keep PDFs, corpus files and downloaded report archives out of Git.

## Replay all 15 frozen Act 274 occurrences

The command above intentionally checks the original four. To reproduce the complete Act 274 cluster, add `--all-frozen-occurrences`. In the same corpus-slices directory, also export these ten exact files: `s-004.md`, `s-005.md`, `s-007.md`, `s-011.md`, `s-014.md`, `s-021.md`, `s-022.md`, `s-029.md`, `s-038.md`, `s-039.md`. The same PDF and frozen sidecars are used. The original command and receipt remain unchanged.

This mode accounts for the other 11 plus the original four, preserving the 15 original IDs. The chapter opener and the chapter-local designation fix each selected printed context: Chapter II (Income Tax Act 1967), IV (Stamp Ordinance 1949), V (Stamp Ordinance (Sabah)), VI (Stamp Ordinance (Sarawak)), and VII (Sales Tax Act 1972). Chapter III is not a selected-token context. These are printed identities, not decisions about target law.

| Printed role | Distinct frozen IDs | Example of the boundary checked |
| --- | ---: | --- |
| New section label named by an insertion command | 8 | In s11 the new label is `107A`; in s34 the command names both `3A` and `3B`, while a separate printed root for each follows. |
| Positional predecessor of an insertion | 1 | The prefix of s11 names `107` as the predecessor, distinct from the new label `107A` in the same line and the frozen `107A` in another section. |
| Reference within quoted inserted words | 2 | The references in s7 and s14 are inside newly quoted paragraphs, not operands naming those new paragraphs. |
| Reference within a quoted First Schedule item | 4 | The same `20A` label appears in two distinct ordinance contexts, as verified in the original replay. |

The full metadata receipt has SHA-256 `5d3f461152a3a43c90b2a42ce484e8a2105f953593a2d99eb3e57b495b37c757`. The four-token receipt has SHA-256 `4976d9d014c15dfa847eba0f2e50063ce8c4a9875c005ba28d9d1a81ee103888`. The replay does not change any frozen queue, infer operation dates or current status, or modify coverage.
