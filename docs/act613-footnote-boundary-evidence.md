# Act 613: five separately bounded footnote/header roles

Refs #187 and the unchanged [literal header census](act613-header-census.md).
This is a standalone, exact-source layout check. The earlier conservative
census deliberately requires an exact two-sided eight-word window. It does
not discard anything, and holds 18 of its 65 occurrences. This supplemental
check tests five specifically image-reviewed page pairs, separating their
printed page-bottom notes from the body window **only as evidence of page
layout**. No generic note filter, corpus correction, queue change, legal
classification, or IR promotion is proposed.

## Inputs and prior result

Use the exact [BNM English updated text as at 1 March 2026](https://www.bnm.gov.my/media/o0bjxemp/act_613_online_2026.pdf),
1,555,177 bytes, 184 physical pages, SHA-256
`71592c46120cc401dbc283c14b7be3c843f503380046e86cc2ed0d334f30ecda`.
The cover disclaims authentic-text status. This is a retained local source,
not a fresh network response in this pass. Corpus revision
`e2e0370cae38ddf8a944581bbabdbce4c56377a6`, Act 613 tree
`965819fbf4c2980125cb35a6597cd9382dbea055`. The existing census pins all 130
principal section files and the complete 65-occurrence roster. Its script
was verified against audit main `99720b4a233795c9481c4c0efaddfe6a455fd796`
(Git blob `6bb4e9c0a344afb64bf85202bdefbb08e4b91ee7`).

Rerunning that original script returned precisely the existing stdout SHA-256
`736925129a867940b8dc69458205835c0906688638bbb065b2987a81a619284b`:
45 unique printed header boundaries, 2 genuine printed body/title literals,
18 unresolved. The original receipt and mapping fingerprint are unchanged.

## Independently bounded note fixtures

Five page-bottom/next-page-top image pairs were inspected. The preceding
even page ends its body above a horizontal rule and a smaller-font note
block. The following odd page independently shows the repeated running
header, then the next body words. The original eight-word left window thus
lands in the notes rather than the preceding body. Use explicit page and
line anchors, the entire exact note block hash, distinct note markers and
page geometry before checking the original exact eight-word body window on
**both sides**. The right side never changes.

| Frozen file | Line | Fragment codepoint start | Physical pages (even/odd) | Number of note markers / layout lines |
| --- | ---: | ---: | --- | ---: |
| s-003.md | 163 | 20 | 16 / 17 | 1 / 1 |
| s-003.md | 217 | 87 | 18 / 19 | 2 / 4 |
| s-007.md | 5 | 136 | 24 / 25 | 1 / 2 |
| s-014.md | 7 | 367 | 32 / 33 | 2 / 5 |
| s-066-g.md | 3 | 66 | 106 / 107 | 2 / 3 |

The note block remains separately preserved by its exact SHA-256, not silently
dropped or treated as legally irrelevant. Bounding coordinates below are
measured from the PDF page top, in points (physical page 516.240 × 728.640 pt),
rounded to a millipoint. The script also checks the prior body line's height,
smaller note-line heights, strictly ordered note lines, separate note markers,
and the exact nonempty line rosters.

| Physical even page | Body-bottom y | Note-top y | Note-bottom y | Note-block layout SHA-256 |
| --- | ---: | ---: | ---: | --- |
| 16 | 637.872 | 683.916 | 692.817 | `53630a81aec11e74993fe2f75ef8326a96621104cb3b8ab4e79ac09cd1656ad2` |
| 18 | 636.072 | 655.236 | 692.817 | `d419ae46fbed553647d95f4d479ec230b64cc7b426a27f38b94425e59531a6c9` |
| 24 | 634.392 | 670.116 | 688.257 | `b9bc71da5e452ce89024e66c740bd8f4780500aae76c5e2ec3623c3d203c4064` |
| 32 | 610.252 | 647.076 | 692.817 | `212bc0e09bc4ce69f1ae516b65b5380e591c75b8acadf602754d49527900bb0e` |
| 106 | 637.872 | 664.356 | 692.817 | `0c6b29adf8e3aae2fa57313b4b783b9cf08a53bd28c7cd9d0e00543e6f908d0d` |

The layout SHA-256 hashes the footer block's nonempty stripped lines joined
with a single newline, UTF-8, no trailing separator. All original 90 printed
candidates remain in the candidate universe (88 header boundaries and two
printed literals). Add exactly five independently bounded alternatives to
that universe; a new exact window must be **unique among all 95 candidates**.
The result must preserve every previously qualified row and change only the
five specified held identities. All 13 remaining held rows stay held under
this supplementary method; no fallback fuzzy or one-sided matching is used.
The original 45/2/18 counts are not overwritten. This is not a new coverage
percentage, a global deletion rule, or a revised finding.

## Reproduce and check controls

With Python 3.12.16, Poppler 25.03.0, Git and exact local inputs:

```sh
PYTHONDONTWRITEBYTECODE=1 python3 -B scripts/replay_act613_footnote_boundaries.py \
  --pdf act613.pdf --corpus "$CORPUS" > footnote-boundaries.json
PYTHONDONTWRITEBYTECODE=1 PYTHONOPTIMIZE=2 python3 -B -OO scripts/replay_act613_footnote_boundaries.py \
  --pdf act613.pdf --corpus "$CORPUS" > footnote-boundaries-OO.json
cmp footnote-boundaries.json footnote-boundaries-OO.json
sha256sum footnote-boundaries.json
```

Fresh stdout SHA-256
`6b609fd72a4c201f0c384648801db912ba513f6632d5e01eda48dd0e9ec5d424`.
Both commands passed, byte-identical: five supplemental exact two-sided
matches, 13 remaining holds, 31 rejection controls. These include altered
note marker/content, omitted note block, wrong next header, changed note
geometry, missing/duplicated/wrong-page/reversed windows and duplication
of existing genuine body/header matches. A different Act 791 PDF supplied
in the Act 613 role was separately refused with exit 2 and no stdout under
both normal and optimized Python. The source pin and full old census are
checked before any successful supplemental output.

No raw source pages, note text, corpus content, or generated receipts are
included. Printed footer roles and adjacent body-window identity do not
establish legal effect, applicability, or which text a legal reviewer may
exclude when interpreting the source. No change to the scanner or CI gates.
