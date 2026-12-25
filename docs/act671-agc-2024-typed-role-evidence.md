# Act 671: exact 2024 AGC mixed reference and dated wording roles

Refs #149 and the earlier [two-edition trustee wording check](act671-trustee-offence-source-replay.md).
This standalone check uses a distinct exact dated source previously qualified
for the separate inactive-10 updated-edition role. It verifies specific
printed section/paragraph identities and frozen corpus counterparts, not
legal effect, applicability, correction authority, commencement, current
law or the complete inactive-10 source chain. No corpus, scanner,
classification, IR or validation-stack changes.

## Exact inputs

- [AGC Act 671](https://lom.agc.gov.my/ilims/upload/portal/akta/outputaktap/3252998_BI/Act%20671%20%28Online%202026%29.pdf),
  3,387,784 bytes, 607 physical pages, SHA-256
  `a37182b2a1532511561bbd269e7058dce658c56086c58087271d810bdb4c3fb9`.
  Its cover says as at **5 February 2024**, despite the filename's 2026 label,
  and disclaims authentic-text status. This is the retained exact PDF
  recovered in the December 25 source pass, not a fresh network retrieval.
- Corpus revision `e2e0370cae38ddf8a944581bbabdbce4c56377a6`; four exact
  blobs under `acts/2007/671-capital-markets-and-services/`.
- Audit starting revision `0eae1529c72dff4e0189e46382735f4fbf57b569`.

| Corpus file | Git blob |
| --- | --- |
| s-214.md | `834b0dfb6bcb24e5d7ea22e5b78a658d970cfd93` |
| s-214-a.md | `261b807bbe779b2be7cb447bb880063aee0634d8` |
| s-256-p.md | `de593da313b3c46a24fe11bcce8dc2e52556e6a5` |
| s-256-q.md | `6f998ca53386af5d1876cbee38f9c4f56d722f2c` |

Eight physical page images (pp311–314, 390–393) were visually reviewed.
Actual principal roots and subsection/paragraph boundaries are checked,
not the arrangement or an unscoped keyword match.

## Distinct printed targets

| Printed role | Physical page | Textual source role only |
| --- | ---: | --- |
| 214(3) | 311 | Explicit prohibition wording with conditional branches |
| 214A(4)(b) | 313 | Commission power to direct an applicant, not proof of an actual direction or instantiated duty |
| 214A(6) | 314 | One source with two differently typed references and literal `or` connector |

The s214A root begins on p312; its (4) is bounded after (3) and before the
next page's (5), and paragraph (b) separated from (a). Section 214A(6)
is bounded before the next principal s215. The other target is independently
bounded under s214 on p311. Complete bounded clauses/parent text match the
pinned corpus after layout-whitespace normalization, with one explicit
exception: Poppler extracts the p314 reference as `214 A(4)(b)` versus
`214A(4)(b)` in corpus. Verify that exact split and both typed reference
roles first, then normalize this one token only. This is not a general
spacing correction, and does not establish actual direction, duty or liability.

## Dated trustee wording

| Clause | Root / clause physical page | 2024 AGC extra `of` |
| --- | --- | --- |
| 256P(3) | 390 / 391 | Present |
| 256Q(5) | 391 / 393 | Present |

The two full bounded clauses match frozen corpus under whitespace
normalization. The s256P (3)/(4) boundaries are before the next s256Q root;
s256Q(4) begins on p392, (5) is on p393 before (6) and the next s256R root.
This adds one exact dated source to the earlier observations in #149.
The 2012/2021/2026 editions were **not replayed** here; no newly identified
amendment, authority, cause/timing of wording change or present effect is inferred.

## Reproduce

Python 3.12.16, Poppler 25.03.0, Git, exact local PDF and corpus:

```sh
PYTHONDONTWRITEBYTECODE=1 python3 -B scripts/replay_act671_2024_typed_roles.py \
  --pdf act671-2024.pdf --corpus "$CORPUS" > act671-2024.json
PYTHONDONTWRITEBYTECODE=1 PYTHONOPTIMIZE=2 python3 -B -OO scripts/replay_act671_2024_typed_roles.py \
  --pdf act671-2024.pdf --corpus "$CORPUS" > act671-2024-OO.json
cmp act671-2024.json act671-2024-OO.json
sha256sum act671-2024.json
```

Observed metadata-only stdout SHA-256
`43202e2f2cce8d1dfdf1eb5368fc0e091a4ec0590dd12dc6bafae0c4f6f0b4bf`.
Normal and optimized Python produced identical output; 21 rejection controls
passed, including changed principal owners, actor/paragraph roles,
wrong depth/target, connector, layout split and wording, page-role swaps
and substituted corpus roles. A wrong Act 791 PDF failed with exit 2 and
no stdout in both modes. No full source clauses, corpus files, page images
or generated receipts are included. No legal independence gate changes.
