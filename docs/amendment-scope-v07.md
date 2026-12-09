# Amendment screening v0.7: nested insertions and scoped commencement

Refs #7 and #8; independently based on the pinned v0.5 baseline. The structural reference PR #6 is separate.

## Observed coverage gap

Four upstream files at corpus revision `e2e0370cae38ddf8a944581bbabdbce4c56377a6` introduce 15 sections under a Part, Chapter, or Division heading. A separate live-source boundary check extracted the following IDs and line numbers; the Python parser passed synthetic regression tests with corresponding structures. No full-corpus Python rerun yet.

| Act / amending section | Inserted sections |
| --- | --- |
| A1648 s25 | 27A–27G |
| A1648 s32 | 31B–31F |
| A1682 s2 | 98A |
| A1727 s6 | 12A, 12B |

`scripts/validate_v07.py` records exact paths, Git blob hashes, expected section IDs and line numbers, and tests commencement boundaries directly against the checkout. The parser requires an explicit single quoted container, compatible headings, adjacent section labels and balanced quotes. Ambiguous formats are deferred in `unparsed_nested` when recognized; other heading variants may remain unrecognized. No source legal text is committed.

## Commencement evidence

- A1667: Perlis Enactment A66 of 2023 commences on 2023-04-01, adopts A1667 in s2 (state gazette, PDF p18); Kuala Lumpur, Labuan and Putrajaya commence on 2025-02-01 (AGC register P.U.(B) 57/2025). See registry links. A1667 s1 requires separate state adoption. Later state modifications and territorial base snapshots are not modeled; verified commencement does not imply an identical operative text.
- A1727: P.U.(B) 522/2024, PDF p3, gives section-specific dates on 2025-01-01, 2025-04-01 and 2025-06-01. The gazette publication date is not an operative date. Thirteen amending sections mapped; s1 remains unassigned.
- Unknown, partial, excluded and overlapping adoption cases are explicit outcomes. An unqualified principal Act snapshot is never used to classify a known territorial amendment as a missing or unapplied provision. Unregistered single-date amendments still use metadata for screening only. Registry source hashes must match the upstream commencement clause. Generic detection is heuristic, not exhaustive.
- Selangor April 2026 debate describes partial adoption, but no final gazetted enactment or commencement has been verified. It remains unknown, not excluded.

## Validation and reproducibility

53 unit tests passed locally on the v0.5 base plus these changes (42 previous + 11 new). The five code/data files committed here match those locally tested Git blob hashes. The pinned live-source boundary check is independent of the Python unit tests. The Python pin validator and complete corpus scan still need execution on a connected checkout.

```sh
python3 amendment_audit.py --self-test
python3 scripts/validate_v07.py .cache/malaysia-law --output /tmp/v07-validation.json
python3 amendment_audit.py .cache/malaysia-law --as-of 2026-12-09 --output /tmp/v07-amendments.json
python3 amendment_audit.py .cache/malaysia-law --as-of 2026-12-09 --jurisdiction perlis --output /tmp/v07-perlis.json
```

The jurisdiction option selects exact territorial registry rules; it is not a jurisdiction-wide legal applicability filter. A completed rerun must compare operation counts and skip/defer counts against baseline, and preserve existing findings as historical evidence. Do not label a missing corpus section a legislative defect.
