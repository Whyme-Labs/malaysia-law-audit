# Act 613: literal running-header fragment census

This optional offline evidence census uses the **exact** dated BNM English
updated text and frozen corpus. It is not a text-cleaning rule, corpus edit,
legal classification, or change to the validation stack or IR.

## Inputs and frozen denominator

- [BNM publisher locator](https://www.bnm.gov.my/media/o0bjxemp/act_613_online_2026.pdf),
  1 March 2026 online updated text of reprint (cover explicitly says it is
  not an authentic text), 184 physical pages, 1,555,177 bytes, SHA-256
  `71592c46120cc401dbc283c14b7be3c843f503380046e86cc2ed0d334f30ecda`.
- Corpus checkout at `e2e0370cae38ddf8a944581bbabdbce4c56377a6`; exact
  Act 613 tree `965819fbf4c2980125cb35a6597cd9382dbea055`. The tool
  verifies the whole 130-file principal section roster and every section's
  actual bytes against the pinned Git blob, not merely its path or HEAD.

There are 65 **literal occurrences** in 55 section files, counted by match
rather than by line. The exact ordered occurrence roster fingerprint is
`6ee913622dd37dfb8cd5cf49abfb9efcac0e61d31defa3f4d9ee40bf87942812`.
Each row retains distinct file/line/codepoint and UTF-8 byte spans and the
source Git blob. README and other non-section files are outside this census.

## Conservative matching rule

The source PDF has 88 separately anchored odd-page running-header instances.
The repeated running header is recognized by its actual page number and
complete continuation; the preceding physical page's header is checked
separately (physical p174 has a page-number-only header). The candidate
window uses the last eight words before the boundary and the first eight
words after the header, preserving punctuation and case. Two other literal
appearances occur inside the printed page text (pp9 and 134); they are
candidate windows wholly within those pages, not running-header windows.
The corpus windows use the same exact word count, with whitespace tokenization
only and no edits. Require both sides to match one unique printed candidate.
A short, absent, or nonunique window remains unresolved, without a fuzzy or
one-sided fallback.

| Evidence outcome | Frozen occurrences |
| --- | ---: |
| Unique two-sided match to a printed running-header boundary | 45 |
| Unique two-sided match to a literal inside the printed page | 2 |
| No exact two-sided match by this method | 18 |
| Total | 65 |

The nonheader controls are s-001.md line 3, physical p9 (short title), and
s-093.md line 7, physical p134 (a separate title reference). A blanket
fragment deletion would affect these too. The 18 held rows are not
automatically classified; in particular, this method's hold for s-021.md
does not undo the separate [earlier exact two-case running-header
replay](act613-running-header-evidence.md), which checks different anchors.
All 65 rows remain represented. The mapping fingerprint, covering
the metadata-only matched and held rows, is
`19b6c0f28ec7f9d38e45258ed0f3eec43610f1735dfc1bec43b06b820edf35ef`.

## Reproduce locally

Requires Git, Python 3.10+ and Poppler `pdftotext`. Supply the existing local
exact PDF and corpus checkout. No source content is downloaded or modified.

```sh
python3 -B scripts/replay_act613_header_census.py \
  --pdf act613.pdf --corpus "$CORPUS"
```

Expected stdout SHA-256
`736925129a867940b8dc69458205835c0906688638bbb065b2987a81a619284b`.
Normal and `-OO` give identical output. The receipt contains metadata only;
retain it locally. All 65 literal rows appear, including the 18 held rows.
This census is separate from the 75/77/91 historical missing-target receipt
inventories and 14/19 inactive-target batch. No queue, classification, legal
effect or coverage claim changes.
