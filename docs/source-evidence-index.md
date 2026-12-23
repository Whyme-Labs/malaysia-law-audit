# Source-evidence index

Choose a guide by the question you want to reproduce. These checks verify
named local inputs, not current law or applicability. A published command
does not mean its exact inputs are currently downloadable. Match the
role-specific hashes in each guide before running it; a later edition or
a similarly named mirror is not a substitute. Each guide identifies its
source and distinguishes agency PDFs, archived copies, and corpus files.

## Inactive-reference batch

- [Inactive-target evidence register](inactive-target-review-v25.md): Which frozen cases can my local inputs replay? Use `verified_source_case_ids` for what the current run verified. A path check only checks that inputs are present; a partial batch and the historical 14/19 result are separate.

## Wider missing-target inventory: 75 source-role checks

The [frozen v0.30 screening report](https://github.com/Whyme-Labs/malaysia-law-audit/issues/37#issuecomment-7579753982) contains **440 missing-target occurrences** plus **19 inactive/empty-target occurrences**. Of the 440, it preserved 113 earlier review records; 327 remained, split into 95 new context candidates and 232 deferred queue entries. These are historical triage labels, not legal findings.

These replays check the printed context of **75 distinct missing-target occurrence IDs** from the 440. All 75 had the automatic flag `deferred` for `principal_chapter_unconfirmed`, but the two report fields differ: Act 860's 43 entries were in the `prior_review_preserved` queue; Act 720's 15, Act 851's two and Act 274's 15 were in the `deferred` queue. Thus **43** were preserved earlier records and **32** were in the 232-entry deferred queue. These checks do not change either queue, adjudicate target presence or legal effect, or affect the separate inactive-reference batch's historical 14/19 exact-source receipts.

| Replay guide | Distinct IDs | What the printed source establishes |
| --- | ---: | --- |
| [Act 860 Second Schedule](act860-schedule-row20-evidence.md#replay-the-complete-frozen-act-860-cluster) | 43 | On two physical pages, 42 section designators are in the Description column and one token is a title year in the Written Laws column. |
| [Act 720 compound references](act720-trailing-act-evidence.md#inputs) | 15 | A trailing Companies Act 2016 title follows the lists in three clauses, including after intervening subsection or schedule language. |
| [Act 851 amending ranges](act851-range-role-evidence.md#inputs-and-replay) | 2 | The frozen starts 157 and 198 belong to two literal ranges under the section 30 amendment reference; the printed endpoints were checked without enumerating the ranges. |
| [Act 274 chapter aliases and reference roles](act274-chapter-alias-evidence.md#replay-all-15-frozen-act-274-occurrences) | 15 | Separate chapter-local aliases bound inserted labels, a positional predecessor, and references inside quoted inserted text or schedule items. |

### Replay and verify the union

The first 60 IDs replay from the original [audit checkpoint](https://github.com/Whyme-Labs/malaysia-law-audit/commit/1d444763b8d91189d946ca334642ee5b23addf28). For the additional 15, use the linked full Act 274 guide at its [audit checkpoint](https://github.com/Whyme-Labs/malaysia-law-audit/commit/684ebe8f5a45c84a184b98f8f727914794606267). Match the role-specific inputs in each guide and save successful standard output as `act860.json`, `act720.json`, `act851.json`, and `act274.json`. For Acts 860 and 274 use **`--all-frozen-occurrences`**, not their original narrower modes. The expected receipt SHA-256 values, in that order, are:

- `308ed52f58ef1917268b3675b31aa04c08cd71cde4e7a80d0c4bf841aef24a49`
- `b2ff9aa14ac8546b3f614fc42bd519cf0b2a05290637b75d78e4c8f99f625962`
- `557ee40404b62787ba698a31e59a0e49837c8376323fabb8843a142fbc5add52`
- `5d3f461152a3a43c90b2a42ce484e8a2105f953593a2d99eb3e57b495b37c757`

With the same pinned `reference-context-v30.json` used by the replays, verify the exact disjoint ID sets and their frozen queue fields:

```sh
python3 - act860.json act720.json act851.json act274.json reference-context-v30.json <<'PY'
import hashlib, json, sys
from pathlib import Path

expected = (43, 15, 2, 15)
pins = (
    "308ed52f58ef1917268b3675b31aa04c08cd71cde4e7a80d0c4bf841aef24a49",
    "b2ff9aa14ac8546b3f614fc42bd519cf0b2a05290637b75d78e4c8f99f625962",
    "557ee40404b62787ba698a31e59a0e49837c8376323fabb8843a142fbc5add52",
    "5d3f461152a3a43c90b2a42ce484e8a2105f953593a2d99eb3e57b495b37c757",
    "ae22b9c89ff9023ed9d16cb5566738b1e5641ea39083cb27c60954a13c4d6a6a",
)
if len(sys.argv) != 6:
    raise SystemExit("expected four receipts and the frozen context")
raw = [Path(p).read_bytes() for p in sys.argv[1:]]
if tuple(hashlib.sha256(b).hexdigest() for b in raw) != pins:
    raise SystemExit("receipt or context byte identity mismatch")
a, b, c, d, context = map(json.loads, raw)
groups = (
    [t["occurrence_id"] for row in a["items"] for t in row["tokens"]],
    [t["occurrence_id"] for row in b["sections"] for t in row["tokens"]],
    [row["frozen_occurrence_id"] for row in c["branches"]],
    [row["occurrence_id"] for row in d["occurrences"]],
)
ids = set().union(*map(set, groups))
fingerprint = hashlib.sha256("".join(i + "\n" for i in sorted(ids)).encode()).hexdigest()
if tuple(map(len, groups)) != expected or len(ids) != sum(expected):
    raise SystemExit("missing or overlapping occurrence IDs")
if fingerprint != "a84e3e25b0c6d56081a3ba77caf048c7099449db496970576cb6040dc3134314":
    raise SystemExit("different frozen occurrence set")
index = {r["occurrence_id"]: r for r in context["results"]}
queues = ("prior_review_preserved", "deferred", "deferred", "deferred")
for group, queue, act in zip(groups, queues, (860, 720, 851, 274)):
    if any(i not in index or index[i]["kind"] != "missing_from_snapshot"
           or f"/{act}-" not in index[i]["source"]
           or index[i]["queue"] != queue or index[i]["ir_eligible"]
           or index[i]["automatic"] != {
               "status": "deferred", "reason": "principal_chapter_unconfirmed",
           } for i in group):
        raise SystemExit("unexpected frozen queue or status")
print("75 distinct frozen IDs; 43 prior-review preserved + 32 queue deferred")
PY
```

### Optional five-receipt union: 77 source-role checks

In addition to the unchanged 75-ID path above, the
[Act 638 s6(a) explicit exception replay](act638-exception-role-evidence.md#exact-inputs-and-replay)
checks two disjoint frozen missing-target occurrence IDs, both in the same
historical deferred queue as Acts 720, 851 and 274. Its exact receipt
SHA-256 is `913fd26d9ef51bd0352c2be946e34b5ddb02cd802eb97d63d9e3294c6f0e0bce`.
The Malay publication and English pinned corpus each place the numbers
16 and 17 inside an explicitly marked exception list. This compares the
numbered roles only, not translation equivalence, target presence, or
legal effect.

Save the Act 638 successful standard output as `act638.json`. With the
four receipts listed above and the same exact v0.30 context, run this
read-only verifier from the audit checkout:

```sh
python3 scripts/verify_missing_target_receipt_inventory.py \
  --act860 act860.json --act720 act720.json --act851 act851.json \
  --act274 act274.json --act638 act638.json \
  --context reference-context-v30.json
```

Expected output: `77 distinct frozen IDs; 43 prior-review preserved + 34 queue deferred`.
Omit `--act638` to reproduce the previous 75-ID output instead. The original
inline 75-ID command remains unchanged. The script requires the exact byte
pins for all supplied roles, confirms the original ID set as well as
the expanded disjoint set, and verifies the historical queue fields.
It exits 2 on a refusal and does not emit a successful receipt count.

The 77 IDs are an evidence inventory drawn from the historical missing-target
screening report, not a legal coverage percentage or a revised adjudication.
No queue, classification, IR eligibility, or separate inactive-reference
batch (historical 14/19 exact-source receipts) has changed. No raw PDF, corpus
text, or generated receipt is included here.

### Optional complete 91-ID receipt inventory

The three later standalone replays add 14 disjoint IDs: [Act 28 repeated named/said roles](act28-repeated-reference-role-evidence.md) (3), [Act 303 defined-enactment list](act303-defined-enactment-role-evidence.md) (5), and [Act 283 insertion and quote roles](act283-insertion-quote-role-evidence.md) (6). These are separate printed-source provenance checks, not legal coverage or new dispositions.

After reproducing all eight exact receipts locally, run:

```sh
python3 scripts/verify_missing_target_receipt_inventory.py \
  --act860 act860.json --act720 act720.json --act851 act851.json \
  --act274 act274.json --act638 act638.json \
  --act28 act28.json --act303 act303.json --act283 act283.json \
  --context reference-context-v30.json
```

Expected output: `91 distinct frozen IDs; 43 prior-review preserved + 48 queue deferred`.
The three additional flags require one another and Act 638; partial sets
are refused rather than counted. The original 75/77 commands and outputs
are unchanged. The checker first verifies the previous 77-ID set, then
the full disjoint set, its exact membership fingerprint
`8501a4de1967f3111ce9e174e14383e17d32ee04cb9b74d48e59d6bfabb4d884`,
and the distinct printed roles, positions, and frozen hold states of the
14 added IDs. Act 283 retains its arrangement/source-heading deferral
reason, not the principal-chapter reason used by the other groups.
The named Act 28 control and non-section Act 303 list positions are not
extra frozen IDs. No queue, classification, IR eligibility, or historical
inactive-target 14/19 exact-source batch has changed. No raw source,
corpus, or receipt bytes are published by this inventory.

## Standalone checks

These guides do not add cases to the inactive-reference batch.

### Page layout and reference boundaries

- [Act 613 ss27 and 36](act613-s27-s36-body-roles.md): Which independently bounded printed sections and reference slots match the two frozen corpus roles?

- [Act 613 literal header census](act613-header-census.md): Which frozen fragment occurrences match printed header boundaries, true page text, or remain unresolved?

- [Act 613 ss66G and 66J](act613-duplicate-clause-roles.md): Which distinct physical headings and page boundaries anchor the identical selected clauses and neighbouring blocks?

- [Act 283 s31](act283-insertion-quote-role-evidence.md): Which frozen roles belong to the outer insertion roster, and which to inner quoted references across physical pages?

- [Act 303 s2(1) and s135](act303-defined-enactment-role-evidence.md): Which defined enactment and five frozen section positions occur among the typed list, and which printed note bodies are absent from the corpus?

- [Act 28 s9(1)(b)(ii)](act28-repeated-reference-role-evidence.md): Which named first occurrence of section 205 is separate from the three repeated designators in the two-page branch?

- [Act 720 deletion-marker depths](act720-deletion-label-depth.md#exact-inputs-and-replay): Which printed placeholders are paragraphs, a numbered subsection or whole sections, and what false gap appears if deletion lines are dropped?
- [Act 415 s3](act415-s3-physical-label-evidence.md): How do the DOSM p5 and AGC p6 separate opening numerals from the wrapped reference, and does the AGC text match the corpus?
- [Act 641 s35](act641-s35-physical-label-evidence.md): Which numerals open subsections, and what spacing does the dated PDF extract?
- [Act 777 s266](act777-s266-physical-label-evidence.md): How do the first five markers differ between the enacted and updated SSM copies?
- [Act 611 s35](act611-s35-label-evidence.md): How does the opening label differ between the archived 2018 copy and the 2023 AGC reprint?
- [Act 613 running headers](act613-running-header-evidence.md): Where do two running headers interrupt provision text across physical pages?
- [Act 613 value-dependent clauses](act613-value-clause-evidence.md): Do the three selected clauses match the pinned corpus after layout whitespace normalization?
- [Act 171 s34](act171-s34-wrap-evidence.md): Which `(7)` opens a subsection, and do the full (6) and (7) match the Putrajaya copy?
- [Act 758 s226](act758-s226-marker-evidence.md): Which edition prints the opening `(1)`, and where does the later reference appear?
- [Act 777 s388](act777-s388-physical-label-evidence.md): Which `(2)` completes an earlier reference, and does the full terminal subsection (5) match the pinned corpus?
- [Act 671 s298](act671-s298-physical-label-evidence.md): Where does the dated PDF keep the reference inline while the corpus wraps it?
- [Act 758 s134](act758-s134-physical-label-evidence.md): Which numeral begins the continued reference line in each dated edition?
- [Act 759 s146](act759-s146-physical-label-evidence.md): Where does the companion provision wrap, and what date is printed on its cover?
- [Act 731 ss47 and 73](act731-actor-branches.md): How do identical paragraph (b) texts sit under different actor and neighboring branch anchors?
- [Act 731 ss31 and 37](act731-reference-wraps.md): Which line-start numerals continue references, and how are they separated from neighboring provisions?

### Title, wording, and publication dates

- [Act 720 date roles](act720-date-role-evidence.md#exact-inputs-and-replay): Where do the edition date, the split A1647 note and the separate section 1(2) date appear, and what does the corpus README label?
- [Act 446 and A1604](act446-title-gazette-evidence.md): What do the separately pinned amendment, Gazette notice, and updated text print about the title and territorial wording?
- [Act 498 and A1489](act498-a1489-title-lineage.md): Where does the enacted amendment change the title, and where does the dated SC consolidation print it?
- [Act 717 archived title](act717-archived-title-evidence.md): Does the pinned archived English copy include “Act” in the cover title and short title?
- [Act 397 and A1399](act397-exact-title-evidence.md): How do the title command, dated reprint, and MIDA copy’s cover and body differ?
- [Act 242 and A1550](act242-a1550-title-lineage.md): Do the original enacted A1550 and dated Act 242 reprint preserve separate long- and short-title source roles?
- [Act 791 and Act 851](inactive-target-review-v25.md#exact-pre-deletion-agc-act-791-and-separate-source-roles): Which exact inputs show the pre-deletion text, the separate amendment command, and the later corpus marker?
- [Act 671 and A1406](inactive-target-review-v25.md#separate-verification-of-the-sc-listed-a1406-copy): How does the regulator's annotated amendment copy distinguish the principal Act's s68 from its own s68?
- [Act 671 and A1437](act671-trustee-offence-source-replay.md): Which of the two checked publications prints the extra “of” in each of two clauses? The intermediate edition is not an input.
- [Act 611 archived identity](act611-archived-identity.md): Does the archived 2018 copy identify itself as Act 611 and name Act 90 separately?
- [Acts 568 and 571](act568-act571-edition-date-evidence.md): What do the two archived covers call their dates, and what wording appears separately in section 1?
- [Act 564](act564-date-provenance.md): Is the 2006 date an amendment cutoff or a dated appointment on the reprint's section 1 page?
- [Act 638](act638-date-provenance.md): Which date is the edition date, which appears in the qualified appointment note, and which is for A1514?
- [Act 674](act674-commencement-source-replay.md): How do the dated AGC cover, page note, and frozen corpus metadata label the date?
- [Act 731 publication dates](act731-commencement-source.md): Which date appears on the cover, and which appears in the bracketed note in the AGC and BNM copies?
- [Act 710 editions](act710-edition-source.md): How do the August updated text and November Commissioner reprint differ in cover date and role while citing the same earlier notice?

- [Act 613 and A1761](act613-a1761-title-evidence.md): What title wording is printed in the original amendment and dated BNM cover, and what differs in the corpus metadata?

## Locator only

- [Act 437 and A1589](act437-a1589-gazette-locator.md): Which Gazette notice does the AGC register cite for Part IV, and what does the later revised edition separately report?

- [Act 714 and Act 811](act714-act811-source-identity.md): What does the file advertised under Act 811 actually identify itself as? The guide records exact bytes for two located documents, but not the original enacted Act 811 or an executable replay.
