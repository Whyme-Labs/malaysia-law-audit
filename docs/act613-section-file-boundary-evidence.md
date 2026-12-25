# Act 613: ten exact section-file end / successor roles

Refs #187, the unchanged [literal header census](act613-header-census.md)
and [five-footnote supplemental replay](act613-footnote-boundary-evidence.md).
The five-footnote supplement leaves 13 occurrences held. Each remaining
fragment is at the end of its frozen corpus section file, with no right-side
words available in that file. For ten specifically image-reviewed ordinary
section boundaries, the separately pinned successor file carries the next
printed heading and opening body. This identifies printed layout, not an
instruction to concatenate corpus files, delete text, or change classifications.

## Exact inputs and prior results

- [BNM English updated text dated 1 March 2026](https://www.bnm.gov.my/media/o0bjxemp/act_613_online_2026.pdf),
  1,555,177 bytes, 184 physical pages, SHA-256
  `71592c46120cc401dbc283c14b7be3c843f503380046e86cc2ed0d334f30ecda`;
  retained exact local copy, not a new network retrieval. Cover disclaims authentic-text status.
- Corpus `e2e0370cae38ddf8a944581bbabdbce4c56377a6`, Act 613 tree
  `965819fbf4c2980125cb35a6597cd9382dbea055`.
- Audit baseline `8ce18ba029eee88abc209711880399ec3eb0dfcd`.
  Existing footnote verifier Git blob `515412349f8894e06220042b126bc64fdb93bccb`;
  original census blob `6bb4e9c0a344afb64bf85202bdefbb08e4b91ee7`.

The new local verifier reruns the prior supplement and requires its exact
metadata-only stdout SHA-256
`6b609fd72a4c201f0c384648801db912ba513f6632d5e01eda48dd0e9ec5d424`.
Thus the original 65-occurrence roster, 45 printed header matches, 2 genuine
body/title literals and 18 holds remain unchanged, with five independently
bounded footnote roles in their own receipt. No legal/adjudication count changes.

## Ten separately pinned source roles

Each even-page bottom and following odd-page top was visually inspected.
The fragment occurs at exact source-file EOF; the printed even page ends
its body, followed on the odd page by a numbered running header, the
separate ordinary next-section heading and the next-section opening. The
check verifies the full pinned 130-section tree/actual blobs, the typed
numeric/suffix ordering, exact following file identity, its own Markdown
heading label and its separately printed body label. Strip **only the
explicit Markdown heading prefix** from the ten successor fixtures to
compare printed layout; no broad normalization, no note removal, no
rewriting or arbitrary joins.

Require the original exact eight words on both sides, uniquely among all
95 original/footnote candidate windows. Additionally require the last
16 body words (the entire 12-word body for s90) and the first 32 successor
heading/body words to match the printed boundary exactly after whitespace
layout normalization. Independently locate the actual successor opening
on the following page immediately after its one- or two-line heading. No
page/role can be shared by two frozen header occurrences. The old census
and five-footnote outcomes must stay byte-for-byte equivalent at row level.

| Source file line / codepoint | Physical pages (even/odd) | Successor file | Successor Git blob |
| --- | --- | --- | --- |
| s-005.md 21 / 234 | 22 / 23 | s-006.md | `6002874876b2785c1bf4202de90829127439a1cd` |
| s-014-a.md 17 / 152 | 34 / 35 | s-015.md | `ac80a0e2fdc949cd810e257c4d5a14086d8b1a2f` |
| s-016.md 59 / 351 | 38 / 39 | s-017.md | `56ef8df49f263cb9bfd0536c0d5144578d2b7130` |
| s-038.md 3 / 396 | 64 / 65 | s-039.md | `bb12e796cdaa06c1a729b24e2ca33e9d55347f24` |
| s-055.md 37 / 75 | 88 / 89 | s-056.md | `e84c833e79af4217b3957a3020c1411431d0c50c` |
| s-056-a.md 3 / 166 | 90 / 91 | s-057.md | `f352f855aa7d75a548fa37fd864591d8e6fc8dfc` |
| s-066-d.md 25 / 193 | 104 / 105 | s-066-e.md | `5897dd9f2249180e719435bc78791421e465c728` |
| s-066-h.md 9 / 299 | 108 / 109 | s-066-i.md | `e15dca84125fe86c6f2d83f87824215553825a17` |
| s-083-d.md 35 / 127 | 128 / 129 | s-083-e.md | `eafd4f939a855c64ecaa63e08009110b618d50ee` |
| s-090.md 3 / 73 | 132 / 133 | s-091.md | `87cc88b490e6657cc664c125b3484098c64077ed` |

Two important controls: s5 and s21 share their final eight left-side words,
so a left-only comparison sees p23 and p45. The separately bound successor
and right-side window identify p23 only for s5. Sections 66E and 66I have
the same heading wording but separate typed section labels and body openings;
swapping their successor roles is refused. A matching heading or left-side
text alone cannot qualify a row.

## Reproduce

With Python 3.12.16, Poppler 25.03.0, Git, all three existing scripts and
exact local inputs:

```sh
PYTHONDONTWRITEBYTECODE=1 python3 -B scripts/replay_act613_section_file_boundaries.py \
  --pdf act613.pdf --corpus "$CORPUS" > section-boundaries.json
PYTHONDONTWRITEBYTECODE=1 PYTHONOPTIMIZE=2 python3 -B -OO scripts/replay_act613_section_file_boundaries.py \
  --pdf act613.pdf --corpus "$CORPUS" > section-boundaries-OO.json
cmp section-boundaries.json section-boundaries-OO.json
sha256sum section-boundaries.json
```

Fresh stdout SHA-256
`1e3a1a2d7fc97367a95df4ffef2fd5c3dcbed1917e3cca46a5da1373baacd491`.
Normal and optimized Python were byte-identical: ten new exact ordinary
section-file boundary roles and **three remaining held identities**. All
66 new semantic rejection controls passed (missing/swapped/duplicated file
roles, non-EOF fragment, modified heading, same-title swap, same-left-tail
wrong printed page, missing/duplicate candidates); the earlier footnote
and original census checks also ran. Wrong Act 791 PDF in the Act 613
role refused with exit 2 and no stdout in both modes. No new CI gate.

The three remaining rows are deliberately not forced: s12A line 3 and s66
line 3 are associated with intervening printed Part headings on pp31/99;
s21 line 21 precedes two short separate deletion markers on p45. A distinct
reviewed boundary model is necessary before these can be checked; the
ordinary successor rule does not cover those roles. These are held source
layout observations, not legal findings or authorization to restore/alter
any printed material. All raw source images, corpus text and result
receipts remain local.
