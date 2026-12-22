# Act 720: trailing named Act in three compound references

The [frozen v0.30 screening inventory](https://github.com/Whyme-Labs/malaysia-law-audit/issues/37) retained 15 Act 720 tokens as deferred. This check accounts for the printed context of all 15: 3 in section 129, 5 in section 137(a), and 7 in section 144(1)(a). It is a standalone source check, separate from the inactive-reference batch and separate from the Act 860 two-column layout case.

Each selected clause puts a list of section numbers first and prints **Companies Act 2016** after additional reference types. Section 129's list is followed by subsection references before the title; its later local paragraph reference is outside that group. Section 137 opens on physical page 150 and its clause (a) continues on page 151, before clause (b) and section 138. Section 144(1)(a) on page 155 introduces subsections and paragraphs of the Tenth Schedule before the trailing title; these are not additional tokens in the selected leading section list. Clauses (b) and (c) provide separate neighboring anchors.

The entire selected clause in each case matches the matching corpus line after layout whitespace normalization. The receipt links the 15 original token IDs to their precise line and printed context. It does not check sections of the named Act, assign a review disposition, resolve applicability, or change a count.

## Inputs

- [PIDM-hosted English Act 720 PDF](https://www.pidm.gov.my/getContentAsset/6fe86dde-eade-41b9-a046-63290c7d8d27/188ea75b-0100-4438-8f97-d79a01d9e0cd/Malaysia-Deposit-Insurance-Corporation-Act-2011-%28PIDM-Act%29-%28updated-as-at-21-July-2023%29.pdf?language=en): 245 pages, 1,543,054 bytes, SHA-256 `41722f3539486ac1b780f779a3353219ef721e402509d0c178c8a0675629a4c2`. The cover identifies an AGC updated text dated 21 July 2023 and explicitly says it is not an authentic text. This verifies the exact PIDM-hosted bytes; it does not establish byte equivalence to the separate AGC URL cited by the corpus.
- Export `s-129.md`, `s-137.md`, and `s-144.md` from the [exact corpus subtree](https://github.com/lexifina/malaysia-law/tree/e2e0370cae38ddf8a944581bbabdbce4c56377a6/acts/2011/720-malaysia-deposit-insurance-corporation) using `git show` without re-saving as edited text. Their Git blobs are `c9a616aed13a8c0f08def52ac803ff6c7a6ecfc6`, `b440984865fce4ec045662c6543ac5da213e4b2b` and `538b241d523ff1ee2c2852d7995709bfc8786e55`, respectively.
- Extract the exact `reference-spans.json` and `reference-context-v30.json` from the [retained metadata artifact](https://github.com/Whyme-Labs/malaysia-law-audit/actions/runs/48503067972/artifacts/16382416037), or follow the [Act 860 guide](act860-schedule-row20-evidence.md#exact-inputs-and-replay) to recreate the same inputs if it expires.

From the audit checkout with Python 3.10+ and Poppler:

```sh
python3 scripts/replay_act720_trailing_act.py \
  --pidm-pdf /path/to/act720-pidm.pdf --corpus-slices /path/to/pinned-files \
  --spans /path/to/reference-spans.json --context /path/to/reference-context-v30.json
```

A verified replay returns 15 frozen occurrence IDs in three groups. Wrong bytes, swapped roles, or mismatched textual boundaries return exit 2 without a receipt. The checker is offline and opt-in. Keep PDFs, corpus files and metadata archives out of Git.
