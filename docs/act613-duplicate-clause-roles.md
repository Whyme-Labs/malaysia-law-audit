# Act 613: separate roles of identical s66G(5) and s66J(5)

Read-only source-role replay for the exact dated BNM English updated text.
This does not calculate sanctions, establish an operative legal rule, change
any classification or IR, or promote a source-review status.

## Exact inputs

- [BNM-hosted Act 613](https://www.bnm.gov.my/media/o0bjxemp/act_613_online_2026.pdf),
  online version of updated text of reprint as at 1 March 2026, 184 physical
  pages, 1,555,177 bytes, SHA-256
  `71592c46120cc401dbc283c14b7be3c843f503380046e86cc2ed0d334f30ecda`.
  The cover explicitly limits authenticity; this is not an authentic text.
- Corpus revision `e2e0370cae38ddf8a944581bbabdbce4c56377a6`,
  under `acts/2001/613-anti-money-laundering-anti-terrorism-financing-anti-restrict/`.

| Corpus input | Git blob | File SHA-256 |
| --- | --- | --- |
| s-066-g.md | `e34667b4b5a95a3afee440fba3571a0d83060713` | `420cf92299a0aaa687e8688b622eba76b0dec00057382badd17f3685cf28beb2` |
| s-066-j.md | `25c8cbda8b7b3d029bce3bc85d0ae6c361afc6be` | `91b939992e3ab986f1be86b937c1229792449aad2806a69995868e6f80b99f05` |

## Distinguish the printed roles

Both entries occur separately on physical arrangement page 7, not as body
provisions. The body heading for 66G opens on p106 (Part VIA), follows across
p107 and p108, and is followed by Part VIB on p108. Subsection (4) itself
crosses p107–108. The two earlier footnotes on p106 are excluded from that
section-opening continuation. The body heading for 66J opens on p110
(Part VIB), with subsections (4)–(6) on p111, followed by Part VII.

| Role | Section opening page | Selected (5) page | Pinned corpus line |
| --- | ---: | ---: | ---: |
| 66G | 106 | 108 | 31 |
| 66J | 110 | 111 | 29 |

The selected complete (5) clauses are identical (411 codepoints, SHA-256
`c0faa9d5612ebdf8b949ae7df34b09d6420ed1d53d53201992d8c4630da6c0c8`).
The adjacent complete (4), (4)(a), (4)(b), and (6) blocks are also identical
and match their respective pinned corpus lines after PDF layout whitespace
normalization. The heading, section-opening adjacency, ordered subsection
markers, running headers, cross-page continuation, and following Part boundary
therefore matter: a text-only match cannot distinguish the two roles.
No other subsection body is claimed equivalent and no provision text is
included in the receipt.

## Reproduce offline

With Python 3.10+ and Poppler `pdftotext`, use the locally retained exact PDF
and corpus files; the replay does not retrieve or modify them:

```sh
dir="$CORPUS/acts/2001/613-anti-money-laundering-anti-terrorism-financing-anti-restrict"
python3 -B scripts/replay_act613_duplicate_clause_roles.py --pdf act613.pdf \
  --s66g "$dir/s-066-g.md" --s66j "$dir/s-066-j.md"
```

Expected stdout SHA-256
`328fb46eb5359fcd087981a249b379bda8c04ebc7c36b6d2f258f069a410f02f`.
Normal Python and `-OO` reproduce the same result; switched or changed
input bytes, wrong anchors or boundary mutations must refuse. This
standalone evidence does not change the historical 14/19 inactive batch
or the 75/77/91 missing-target inventory.
