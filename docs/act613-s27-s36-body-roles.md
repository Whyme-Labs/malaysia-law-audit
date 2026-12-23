# Act 613: separate printed section and reference roles

This optional read-only evidence check compares the archived edition and
frozen corpus. It verifies physical source provenance and distinct printed
reference slots, not their operative meaning, legal effect, sanction
calculation, or any change in classification.

## Reproduction inputs

The [BNM-hosted 1 March 2026 updated reprint](https://www.bnm.gov.my/media/o0bjxemp/act_613_online_2026.pdf)
is explicitly labelled not an authentic text. Exact local input: 184
physical pages, 1,555,177 bytes, SHA-256
`71592c46120cc401dbc283c14b7be3c843f503380046e86cc2ed0d334f30ecda`.

Corpus revision `e2e0370cae38ddf8a944581bbabdbce4c56377a6`, directory
`acts/2001/613-anti-money-laundering-anti-terrorism-financing-anti-restrict/`.
The two complete files are independently bound by Git blob and SHA-256:

| File | Git blob | SHA-256 |
| --- | --- | --- |
| s-027.md | `442429a0e02b08ab705cd84953e4fec096d92bd8` | `f5193590604b5780d1bbd3d6d118a15123066c576c18cabe50dded186c5e9567` |
| s-036.md | `739ae4d3b339cdc9a3f869e8d3b1ab2fc584e840` | `171a7b3c5b1166e4893cfe743240c2b5a0585ccaa09300b39a36c0f938ce6a38` |

| Section | Arrangement page | Body page | Complete subsection blocks | Selected subsection / corpus line | Selected reference slots |
| --- | ---: | ---: | ---: | --- | ---: |
| 27 | 4 | 47 | 2 | (2) / 5 | 1 |
| 36 | 5 | 63 | 4 | (3) / 7 | 2 |

The replay requires separate arrangement entries, body headings, opening
subsection adjacency, ordered labels, the subsequent section 28 deletion
marker and the next-page section 37 heading. Complete body blocks are
compared after layout whitespace normalization only. The selected section
36 block contains two separately positioned bare subsection designators;
it must not be reduced to one reference slot or mistaken for its own
opening subsection label. The receipt retains line and span metadata, not
provision text.

## Reproduce offline

Use Python 3.10+ and Poppler `pdftotext`. Set `CORPUS` to the pinned local
checkout; supply the existing exact BNM PDF without downloading or altering
it:

```sh
dir="$CORPUS/acts/2001/613-anti-money-laundering-anti-terrorism-financing-anti-restrict"
python3 -B scripts/replay_act613_s27_s36_body_roles.py --pdf act613.pdf \
  --s27 "$dir/s-027.md" --s36 "$dir/s-036.md"
```

Expected stdout SHA-256
`c27d9c8a29fa92b93bb3e98ae4efea3ac9b2641e07c76e7c8fbafe4fbcf7de52`.
Both normal and `-OO` produced byte-identical metadata receipts; supplying
the exchanged local corpus files was refused with exit 2 and no receipt.
Retain actual results locally. This is a separate provenance check without
changes to the 14/19 historical inactive-target batch or 75/77/91
missing-target inventory and does not settle the independent review gate.
