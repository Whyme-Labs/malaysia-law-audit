# Act 613: three separately retained hierarchy / marker source roles

Refs #187, unchanged [literal header census](act613-header-census.md),
[five footnote roles](act613-footnote-boundary-evidence.md), and
[ten ordinary section-file boundaries](act613-section-file-boundary-evidence.md).
The last three held corpus fragments are at exact file end and correspond to
printed transitions with either an intervening Part heading or two separate,
short deletion markers. These require their own explicit source roles, not a
fallback to a shorter or one-sided window. Nothing in this checker deletes,
repairs, concatenates or alters the corpus, changes its scanner, determines
a legal effect, or promotes any queue, classification or IR status.

## Exact inputs and preserved prior receipts

- [BNM English text dated 1 March 2026](https://www.bnm.gov.my/media/o0bjxemp/act_613_online_2026.pdf),
  1,555,177 bytes, 184 physical pages, SHA-256
  `71592c46120cc401dbc283c14b7be3c843f503380046e86cc2ed0d334f30ecda`.
  Retained exact local copy; not a fresh network retrieval. Cover disclaims authentic-text status.
- Frozen corpus `e2e0370cae38ddf8a944581bbabdbce4c56377a6`, Act 613 tree
  `965819fbf4c2980125cb35a6597cd9382dbea055`; all 130 principal-section blobs checked by the unchanged census.
- Audit starting revision `303595391b059205235094be2619a25415edd598`,
  existing ordinary-boundary script blob `bbfa0bbeb68049886dd23cdff19d79072defb531`.

The check reruns all prior exact verifiers, requiring the ordinary-boundary
receipt SHA-256 `1e3a1a2d7fc97367a95df4ffef2fd5c3dcbed1917e3cca46a5da1373baacd491`,
which in turn verifies the footnote receipt and original roster/mapping.
It reconstructs the ordinary windows and preserves every previously matched
row. The original 45 printed header matches, two genuine body/title literals,
and 18 holds remain unchanged; five footnote and ten ordinary successor
roles remain separate supplemental evidence, not a revised original census.

## Two independently retained Part headings

The body page pairs (physical pp30/31 and 98/99) and arrangement pages
(4, 6 and 7) were visually inspected. Each printed Part heading repeats
its complete title in the separately printed arrangement of sections.
The preceding and next section titles and typed labels also agree exactly
with their pinned corpus file headings; the successor section body is
independently present. The Part title is **not** in either successor corpus
section file; no words from the PDF are represented as corpus words.

| Frozen file and span | Body page pair / Part role | Arrangement page and role | Exact successor Git blob |
| --- | --- | --- | --- |
| s-012-a.md line 3, cp481 | 30/31, Part IV | p4: after s12A, before s13 | s-013.md `96f329b7c204d1fb11e56cc387f9c776ac5daed6` |
| s-066.md line 3, cp353 | 98/99, Part VIA | p6 final s66, p7 Part and s66A entry | s-066-a.md `4fc6b502a993ad2587c1c44a81d33f89833f91ed` |

The entire separately retained Part title block is identified by its
whitespace-normalized UTF-8 SHA-256 (nonempty stripped lines joined by a
single space, with internal whitespace normalized):

| Part | Body nonempty lines (1-based) | Arrangement nonempty lines (1-based) | Word count | SHA-256 |
| --- | --- | --- | ---: | --- |
| IV, p31 | 4–5 | p4, 6–7 | 4 | `1d0ca20d82687e7c8156cc73396222c1a0bf2ea053cba03b39ad5f6eda1230c1` |
| VIA, p99 | 4–7 | p7, 4–6 | 15 | `cc9451cf3f94f1d4d8370011d99ee2e05dd44a3523936ad037f3438faf43c37f` |

The printed stream after the odd-page header must contain the **entire**
pinned hierarchy block in its original order, then the first 32 successor
heading/body words from the exact corpus file. The preceding body contributes
16 independently matched words. Only after proving the full prefix and
hierarchy role, compare an exact eight-word window on each side for the
specific body-boundary candidate. Keep the original printed window too; add
two separately typed candidates to the existing 95, rather than silently
stripping hierarchy text. No generic Part filter or fuzzy matching.

## Two whole deletion markers in one boundary

The separate printed body on physical pp44/45 and the arrangement on p4
were visually inspected. The s21 file (line 21, cp236) ends its body on
p44; p45 follows the running header with two complete, separately labelled
five-word deletion markers, before the distinct starred opening of s24.
The arrangement p4 places numbered s21, 22, 23 and 24 in the same order.
Both full marker-body strings and the next ordinary heading/body prefix
are preserved; their amendment identifiers differ and are not interchangeable.

| Separately pinned successor | Git blob | Printed role |
| --- | --- | --- |
| s-022.md | `e27920a568311fd34b49fe0879f7b6384d10f01a` | p45 first deletion marker, A1761 |
| s-023.md | `684f81a6babab1ddbd313688c204e67f14a9bb1b` | p45 second deletion marker, A1467 |
| s-024.md | `c68626c388ef5b338321c03a2924ee5d8bf561d8` | distinct following starred section |

The full printed prefix is checked as 10 exact marker words (both separate
five-word bodies), followed by the next 32 heading/body words. A 16-word
preceding body window and the original eight-word window on each side are
also checked. The shared s5/s21 eight-word left tail has two printed
candidates (p23, p45); only p45 has the two independently bound marker
roles. This is not a general cross-file join. Part-title and marker-role
words remain retained as distinct evidence, neither edited nor skipped.

## Reproduce

With Python 3.12.16, Poppler 25.03.0, Git, exact inputs and the three
unchanged companion scripts:

```sh
PYTHONDONTWRITEBYTECODE=1 python3 -B scripts/replay_act613_structural_boundaries.py \
  --pdf act613.pdf --corpus "$CORPUS" > structural-boundaries.json
PYTHONDONTWRITEBYTECODE=1 PYTHONOPTIMIZE=2 python3 -B -OO scripts/replay_act613_structural_boundaries.py \
  --pdf act613.pdf --corpus "$CORPUS" > structural-boundaries-OO.json
cmp structural-boundaries.json structural-boundaries-OO.json
sha256sum structural-boundaries.json
```

Fresh stdout SHA-256
`a4cf1117ed71f6726380b8cb4af4471b5884033f844149b27f5f1187de2d32ab`.
Both runs produced byte-identical output: two explicit hierarchy roles, one
complete two-marker role, 31 newly rejected controls. Prior exact verifiers
and controls are re-executed. New controls include erased/changed/reordered
Part blocks, changed arrangement/body headings, incorrect or absent
successor, reordered or substituted marker roles, erased marker, changed
star, same-left wrong page and missing/duplicate supplemental candidates.
Wrong Act 791 PDF in Act 613 role refused with exit 2, no stdout in both modes.

The three explicit supplements provide separately bounded layout evidence
for all originally held 18 rows, leaving zero additional holds under these
exact fixture-specific checks only. The **original conservative census
remains 45 header / 2 genuine body-title / 18 held**. This result is not a
new corpus coverage figure, an automatic deletion/correction rule, a legal
finding, or independent legal approval. No source image, raw corpus text,
full note/title bodies or generated receipt are included. No CI gate changed.
