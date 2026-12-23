# v0.25: inactive-target evidence register

Refs #29, #2, #5, #4. Based on validated v0.7 corpus result cc9c600 and pinned source revision e2e0370cae38ddf8a944581bbabdbce4c56377a6. This is a review of all 19 inactive-target occurrences, not a new full-corpus run or adjudication of 440 missing-target cases.

## Results

| Bucket | Occurrences | Treatment |
| --- | ---: | --- |
| Residual reference | 4 | Priority review of potentially obsolete operative text |
| Context review | 13 | Historical status, savings, transitional or schedule context unresolved |
| Context exclusion | 2 | Omitted schedule or wrong instrument, excluded only from the operative dangling-reference queue |
| Total | 19 | All retained in evidence register |

Four priority candidates: Act 593 s159→s157; Act 140 s81→s49; Act 791 s3(2)→s66; Act 176 s2→s24 (already tracked in #5). The first two were visually corroborated on official-hosted text pages. The tourism-tax case is corroborated by its pre-deletion text, Act 851 s108 and its specific commencement date of 1 January 2024 under s97(2); no independently verified post-2024 consolidated text is claimed. The frozen Excise Act row carries over corroboration from #5; the scoped replay below independently checks two named documents. All current legal effects remain unverified.

Act A1476 s3 deletes Act 197 s10, while s4 expressly preserves specified existing/pending matters. The apparent residual offence reference in s12(1)(c) therefore needs a temporal/savings assessment, not automatic promotion. Act 388 s30 also warrants review as a general savings provision. Six Article 17 references concern historic citizenship status; they are not new grants of citizenship. The Finance Act 812 insertion points to Sales Tax Act 806 s41 rather than Act 812's deleted s41.

## Reproducibility

Retrieved 88 structural instrument JSON blobs (>=400-byte retrieval filter), with no retrieval failures in those batches. Reconciled 440 missing and 19 inactive occurrences to the frozen summary. All 19 source/target pairs were inspected at the pinned upstream revision; Git blob IDs recorded. Official page-image checks and source URLs are attached per case. The register contains metadata and paraphrased review notes, not reproduced legislation.

The pure reconciliation function was executed in V8 against the retrieved reports. All 12 negative controls rejected count drift, wrong occurrence identity, changed report hashes, duplicate cases/reports, invalid pins, unknown buckets or premature legal/IR promotion. The offline validator is intended to read ALL 671 instrument reports, compare their counts and selected report blob pins, recompute source SHA-256 and Git blob IDs, verify inactive target markers, and replay the negative controls. It has not been executed against the full local checkout here.

```sh
node scripts/validate_inactive_targets.mjs .cache/malaysia-law
```

Requires Node 18+ and the pinned local corpus. No automatic classification by the validator. The manual classifications are review hypotheses, not independent legal labels; no current defect, unenforceability, legal conflict or proof is certified. Historical versions, subsequent amendments, Malay text and legal interpretation remain open. Do not treat this work as measuring scanner recall or concluding that the other 440 occurrences are defects.

## Find a source replay by review ID

`python3 scripts/inactive_evidence.py` lists the 19 frozen records, their
historical review state and any source locators already in the register.
Add `--case inactive-05` to show one record and its declared verifier inputs.
`replay_available` is not a verification result. `documented_only` and
`register_locators_only` do not claim verified file bytes in this invocation;
`no_source_locator_listed` does not imply that a primary source is absent.

To run an existing check using local inputs, add `--replay` and pass exactly
its listed `ROLE=PATH` bindings. For example, use the Act 530 inputs linked
below:

    python3 scripts/inactive_evidence.py --case inactive-05 --replay \
      --input corpus=/path/to/corpus --input reprint=/path/to/act530.pdf \
      --input amendment=/path/to/a1176.pdf

A successful replay includes the existing verifier's metadata and names
the case IDs it actually checked. The top-level `corpus_revision` identifies
the frozen register, not what was replayed. On success,
`corpus_pins_checked_this_run` is true only for a verifier that took corpus
input and explicitly reported the same pinned revision, and false for a
PDF-only check. Choosing inactive-05 or inactive-06 runs
the same paired check. The CLI fails closed with a nonzero exit and no
JSON if a required input or source pin is wrong. Single and batch replay
require corpus directories and regular document files before starting the
verifier; the verifier still checks the content and exact byte pins.
No command downloads
sources, changes classifications, or decides legal applicability.

### Batch source-evidence replay

A batch runs named local verifiers rather than importing earlier receipts.
Use a JSON manifest with the exact frozen `corpus_revision`. Each item
selects a case and binds exactly its input roles. Paths may be absolute
or relative to the manifest's directory:

    {
      "corpus_revision": "e2e0370cae38ddf8a944581bbabdbce4c56377a6",
      "replays": [
        {"case": "inactive-13", "inputs": {"corpus": "./corpus", "reprint": "./constitution-2020.pdf"}},
        {"case": "inactive-10", "inputs": {"corpus": "./corpus", "original": "./act671-original.pdf",
                                         "updated": "./act671-agc.pdf", "notice": "./pub518-2011.pdf"}}
      ]
    }

    python3 scripts/inactive_evidence.py --batch-manifest manifest.json

A grouped route needs just one selector. For example, selecting inactive-13
checks thirteen through eighteen; listing inactive-18 too is rejected as
duplicate coverage. `--require-all-runnable` rejects a manifest that omits
any registered runnable route before making any checks. It does not create
a route for inactive-11 or guarantee that the declared files will pass.

To avoid hand-writing role bindings, emit a complete placeholder manifest
from the current route registry:

    python3 scripts/inactive_evidence.py --emit-batch-template > manifest.json

This read-only mode selects each canonical runnable route once (including one
selector for inactive-05/06 and one for inactive-13–18). It sets the shared
corpus placeholder to `./PLACEHOLDER_CORPUS` and distinct PDF placeholders to
`./PLACEHOLDER_INPUTS/<canonical-case>/<role>.pdf`. Paths remain relative to the saved
manifest. Edit the placeholders to match local inputs; the command does not
create directories, download documents, read their bytes, or claim they pass
any evidence check. It intentionally does not select inactive-11 because no
runnable route is registered. The template's only output is the accepted
manifest structure, not a verification receipt.

To require a path report for every runnable route before replay:

    python3 scripts/inactive_evidence.py --batch-manifest manifest.json \
      --require-all-runnable --check-input-paths

Even when every path exists this remains a path check, not a source replay,
and reports zero verified cases. The historical 14/19 exact-source result
is unchanged. Use a different manifest filename if you already have one
you want to retain.

Every frozen case appears exactly once. A case is
`verified_this_run` only after its local verifier succeeds and the receipt
matches the declared case identity, historical review state and corpus
claim. `failed` means a selected route was attempted and did not pass.
`not_run` means an available route was not selected. `replay_unavailable`
means no runnable route is registered, not that a source was checked or
could never be recovered. Verified PDF-only routes explicitly say they did
not check corpus pins. An earlier receipt cannot mark a case verified.

A batch manifest must be a regular file and select at least one route,
including in path-check mode. A replay with a missing or wrong-kind input
fails that route without starting its verifier; later selected routes still
run.
Use the inventory command without a batch manifest to list cases without checks.
The batch exits 0 if all selected runs pass (which need not be all cases),
1 if a selected run fails (JSON still reports all outcomes), or 2 without
JSON if manifest preflight fails. No command reclassifies a case or
determines legal effect.

To prepare a batch, check all selected input paths at once:

    python3 scripts/inactive_evidence.py --batch-manifest manifest.json --check-input-paths

This checks filesystem metadata only: the corpus role must point to a directory
and document roles to regular files. It lists all absent, inaccessible, or
wrong-kind paths together. A present file need not be a PDF, a matching edition
or a valid corpus input. It never runs a verifier and always reports zero
verified cases. Exit 0 means all selected paths have the expected kind, exit 1
reports path gaps in JSON, and an invalid manifest still exits 2 without JSON.

Run the local path-handling tests with
`python3 -B scripts/test_inactive_evidence_paths.py`. These tests use scratch
paths and deliberately unpinned bytes; they are not a source replay.

## Optional Act 197 source replay (inactive-04)

These three public SSM documents distinguish a literal reference from
an express saving. The [updated text dated 1 June 2017](https://www.ssm.com.my/Pages/Legal_Framework/Document/ROBA%201956_Act%20197_as%20at%201%20June%202017.pdf#page=14)
marks s10 deleted on p14; s12(1)(c) still refers to s10 on p15.
[Act A1476](https://www.ssm.com.my/Pages/Legal_Framework/Document/A1476_BI_Act%20A1476-ROBA.pdf#page=4),
gazetted on 5 January 2015, deletes s10 in s3 and saves specified matters
pending or existing immediately before commencement in s4.
[The original P.U. (B) 54/2017 notice](https://www.ssm.com.my/Pages/Legal_Framework/Document/pub_20170126_P.U.%20%28B%29%2054_ROBA%28A%292015%20enforcemt%20dt_.pdf#page=2),
gazetted on 26 January 2017, appoints 31 January 2017 for A1476.

With Python 3.10+, pdftotext and local copies of those exact PDFs:

    python3 scripts/replay_act197_saving_evidence.py \
      --reprint /path/to/Act197.pdf --amendment /path/to/A1476.pdf \
      --notice /path/to/PUB54.pdf

The optional command verifies all three PDF byte hashes, dated locators, and
the retained historical review state. It prints only metadata, not excerpts.
It does not modify the v0.25 register or its classifications. The saving has
a temporal condition; neither the retained reference nor the saving determines
whether a particular matter is covered. No present-day applicability,
prosecution outcome, or defect is inferred.

## Act 671: separate principal and amending Act section numbers (inactive-10)

The Securities Commission's [original Act 671](https://www.sc.com.my/api/documentms/download.ashx?id=d15d8121-57ce-44f9-a3e1-36da0191b965#page=86)
has the original licence-duration rule at s68 (PDF p86, printed p69).
Its [consolidated text](https://www.sc.com.my/api/documentms/download.ashx?id=ff8ed6d5-2071-4eda-a636-95a8efcabef9#page=116)
marks Act 671 s68 deleted by A1406 on PDF p116 but retains the reference
in s384(6)(a) on [PDF p566](https://www.sc.com.my/api/documentms/download.ashx?id=ff8ed6d5-2071-4eda-a636-95a8efcabef9#page=566).
Sections 68 and 70 on [PDF pp624–625](https://www.sc.com.my/api/documentms/download.ashx?id=ff8ed6d5-2071-4eda-a636-95a8efcabef9#page=624)
appear under the separate A1406 amendment notes and concern futures
contracts. They are not replacement text for the deleted Act 671 s68.

The [SC-hosted text of P.U. (B) 518/2011](https://www.sc.com.my/api/documentms/download.ashx?id=e4f2621a-2042-4356-aaab-57807995b8e3#page=1)
records 3 October 2011 for A1406 except paragraph 25(a). This is
corroboration from identified editions, not a fresh verification of the
original A1406 Gazette. The optional replay below separately byte-checks
the AGC edition cited by the corpus. Keep this occurrence
in contextual review with no IR eligibility. The continued reference alone
does not determine the effect of any particular historical licence or notice.

### Separate verification of the SC-listed A1406 copy

The Securities Commission's [amendment list](https://www.sc.com.my/regulation/acts/capital-markets-and-services-act-2007)
links this [English A1406 copy](https://www.sc.com.my/api/documentms/download.ashx?id=c7ad7456-64a3-4666-9426-e66c8943518a) independently of the
principal Act and the appointment notice. The exact copy is 579,822
bytes and 91 pages (SHA-256
`da3eb0a0c5bfb6631a3d7328d44fc93d87b057ab042cfe789a731e519e17f869`).
Its PDF metadata title is `A BILL`, while the first page prints Act A1406,
an editorial C.I.F. annotation and a separate empty date bracket. This
pins the regulator-hosted copy only, not the authentic enacted Gazette.

- Physical [p2](https://www.sc.com.my/api/documentms/download.ashx?id=c7ad7456-64a3-4666-9426-e66c8943518a#page=2) designates **Act 671** as the principal Act.
- Physical [p15](https://www.sc.com.my/api/documentms/download.ashx?id=c7ad7456-64a3-4666-9426-e66c8943518a#page=15) prints **A1406 s14** deleting principal s68, separately from A1406 s15.
- Physical [pp86–87](https://www.sc.com.my/api/documentms/download.ashx?id=c7ad7456-64a3-4666-9426-e66c8943518a#page=86) place the amending Act's own
  **s68** under its futures-contract savings heading, and its **s70**
  separately refers to s68. These are not principal-Act section labels.

Run with Python 3.10+ and Poppler (`pdfinfo`, `pdftotext`):

```sh
python3 scripts/replay_a1406_sc_copy.py --sc-copy A1406-SC.pdf
```

This standalone check does not run the inactive-10 verifier, alter the
14/19 coverage, supply a new Gazette appointment notice, or interpret
the scope or current application of any section.

### Optional Act 671 source replay

The [original SC-hosted Act 671](https://www.sc.com.my/api/documentms/download.ashx?id=d15d8121-57ce-44f9-a3e1-36da0191b965#page=86)
is dated 28 September 2007. It contains the former licence-duration
section 68 (PDF p86) and the transitional section 384(1), (6)(a)
(pp311, 313). The [AGC updated version cited by the frozen corpus](https://lom.agc.gov.my/ilims/upload/portal/akta/outputaktap/3252998_BI/Act%20671%20%28Online%202026%29.pdf#page=136)
is dated 5 February 2024 on its cover despite the URL's 2026 filename.
It disclaims authentic-text status, records the section 68 deletion on
PDF p136, and retains section 384(1), (6)(a) at pp547, 550. The clause at
p550 matches the frozen corpus line after normalizing PDF line wrapping
and letter case. Its reference concerns specifying an expiry date by
written notice to a holder of a licence deemed held under subsection (1),
not a new licence grant. The [SC-hosted appointment notice](https://www.sc.com.my/api/documentms/download.ashx?id=e4f2621a-2042-4356-aaab-57807995b8e3#page=1)
is checked separately and retains its express paragraph 25(a) exception.

With Python 3.10+, Poppler, the exact frozen corpus files and three PDFs:

    python3 scripts/inactive_evidence.py --case inactive-10 --replay \
      --input corpus=/path/to/frozen/corpus \
      --input original=/path/to/sc-act671-2007.pdf \
      --input updated=/path/to/agc-act671-2024.pdf \
      --input notice=/path/to/pub-518-2011.pdf

This replay verifies byte pins for the named editions, not the latest law. It does not byte-check the later SC consolidation
described above or independently inspect the original A1406 Gazette.
No frozen classification, licence status, or the legal effect of any
individual notice is decided by this replay.

## Optional Act 502 scoped vesting replay (inactive-09)

The SKM-hosted [Act 502 text dated 1 October 2021](https://beta.skm.gov.my/images/01-utama/perundangan/akta-peraturan/act-502-final-1.10.2021.pdf#page=17)
shows deletion of s3 by A1297 (PDF p17), the retained historical
repeal/saving reference in s95(2) (pp94–95), and the amendment table (p99).
This corroborates the pinned corpus occurrence; it is a different edition
from the corpus's [AGC text dated 1 April 2015](https://lom.agc.gov.my/ilims/upload/portal/akta/LOM/EN/Act%20502%20-%20Co-Operative%20Societies%20Act%201993.pdf),
whose PDF bytes were unavailable for independent retrieval.

[Act 665 dated 1 October 2023](https://beta.skm.gov.my/images/01-utama/perundangan/akta-peraturan/act-665-as-at-1-october-2023-reprint-online-version.pdf#page=11)
establishes the Commission in its **own** s3 (p11). Its s5(1) concerns
transfers specified in a vesting order, distinct from the transferor's
powers, functions and duties in s5(2) (pp12–13). Do not retarget the
unqualified Act 502 s3 reference to Act 665 s3.

[The Federal Gazette, P.U. (A) 345/2017](https://gerbang.ppj.gov.my/storage/akta133/97/97.pdf#page=4)
(published 14 November 2017, PDF pp4–5, printed pp6302–6303) specifies
1 January 2008 but limits this order to government property, rights and
liabilities in the land schedule. It is not evidence of a blanket transfer
or the legal succession of the body named in Act 502 s95(2).

With Python 3.10+, pdftotext, and local copies of the three linked PDFs:

    python3 scripts/replay_act502_vesting_evidence.py \
      --act502 /path/to/act502.pdf --act665 /path/to/act665.pdf \
      --vesting-order /path/to/pu-a-345-2017.pdf

This verifies exact PDF bytes and clause locators and emits metadata only.
A1297's enacted Gazette and the original commencement notice are not
verified by this replay. The frozen row stays `context_review`,
`independent_review_pending`, and ineligible for IR; no universal succession
or case-specific legal effect is inferred.

## Optional Act 530 paired-reference replay (inactive-05 and inactive-06)

These two hits share a deleted target but not a source provision. The exact
[1 November 2018 AGC reprint cited by the corpus](https://lom.agc.gov.my/ilims/upload/portal/akta/LOM/EN/Act%20530%20-%20Nov%202018%20Reprint.pdf#page=14)
marks s16 deleted (PDF p14) and attributes the change to A1176 in its table
(p38, which records 27 December 2002). The [published A1176 text](https://lom.agc.gov.my/ilims/upload/portal/akta/outputaktap/3440116_BI/007%20-%20ACT%20A1176.pdf#page=4)
records Gazette publication on 26 December 2002 (p2), identifies Act 530 as
the principal Act (p3), and deletes s16 in s6 (p4). The date in the reprint's
amendment table is not a separately verified commencement instrument.

- **inactive-05:** [Act 530 s46(6)(c)](https://lom.agc.gov.my/ilims/upload/portal/akta/LOM/EN/Act%20530%20-%20Nov%202018%20Reprint.pdf#page=30)
  continues a reference for a holding, within s46(6)'s condition about
  outstanding determinations under National Land Code s79(2).
- **inactive-06:** [Second Schedule para 4(1)](https://lom.agc.gov.my/ilims/upload/portal/akta/LOM/EN/Act%20530%20-%20Nov%202018%20Reprint.pdf#page=36),
  linked to s38(2), excepts ss16 and 18 from an officer-reference substitution.
  The corpus groups this material in `s-048.md`; the Act's s48 itself
  references **s18**, not s16 (p31). A file name is not the source provision.

With Python 3.10+, pdftotext, the two exact PDFs above and the pinned local
corpus (or its three byte-identical Act 530 provision files at the same paths):

    python3 scripts/replay_act530_reference_evidence.py \
      --corpus /path/to/corpus --reprint /path/to/act530.pdf \
      --amendment /path/to/a1176.pdf

The check emits only metadata. Both historical rows remain
`context_review`, `independent_review_pending`, and IR-ineligible.
The replay does not resolve the effect of a continuation clause after
deletion, identify rights of a particular holder, or change the scanner.

## Optional Finance Act 812 cross-instrument replay (inactive-12)

In the [1 June 2023 Act 812 reprint](https://lom.agc.gov.my/ilims/upload/portal/akta/outputaktap/3839494_BI/Act%20812%20-%20Reprint%20Online%202023.pdf#page=52),
Chapter VIII s92 names the Sales Tax Act 2018 as that chapter's principal
Act (PDF p52). Section 95 therefore inserts s41A **after Act 806 s41**
(pp53–54), not after Act 812's deleted s41 (p34). The
[1 January 2025 Act 806 updated text](https://lom.agc.gov.my/ilims/upload/portal/akta/outputaktap/3439682_BI/Act%20806%20%28Online%202026%29.pdf#page=56)
shows s41 on p56 and s41A on p57. This is a cross-instrument insertion
locator, not a missing provision or an operative duty created by s41.

The inserted text in Act 812 used an **amount** in paragraph 41A(1)(a);
the later Act 806 edition uses a **percentage** (p57). Its table (p120)
records both Act 812 and A1596 against s41A. The
[Customs-published A1596 text, s7(b), PDF p6](https://mysst.customs.gov.my/wp-content/uploads/2025/03/Sales-Tax-Amendment-Act-2019.pdf#page=6)
corroborates that substitution; this replay pins only the two AGC PDFs,
not the A1596 PDF or an independent commencement notice. Matching the
provision identity does not require the later wording to equal the original.

For the Sales Tax Act PDF, the [archived Act 806 copy](https://mylegal2u.com/law/act-806/2026-10-26-6431b678.pdf)
matches the pinned AGC bytes: 121 PDF pages, SHA-256
`6431b678a30025dc4a5f8777d42e91f8409df63e0592c2e63446bec004e19233`.
This is a fallback download for **Act 806 only**. The replay also requires
the exact pinned English Act 812 PDF. A same-edition copy with a different
hash does not qualify. Recovering Act 806 alone does not complete the replay.

With Python 3.10+, pdftotext, those two AGC PDFs and the pinned local
corpus (or its five byte-identical provision files at the same paths):

    python3 scripts/replay_act812_insertion_evidence.py \
      --corpus /path/to/corpus --finance /path/to/act812.pdf \
      --sales-tax /path/to/act806.pdf

The optional check verifies the scopes, exact bytes and edition change;
it emits metadata without source text. It does not change the scanner
or the frozen row (`context_exclusion`, `independent_review_pending`,
IR-ineligible), assess current law, or interpret any deduction.

## Act 791: dated updated-text locators (inactive-11)

The [1 January 2024 English Act 791 copy](https://mylegal2u.com/law/act-791/2026-10-26-6316ef37.pdf) is 543,534 bytes and 66 PDF pages, SHA-256 `6316ef373ddc5491f2e16d39c90e3b6183c6158bf723e4d5bad91e513ae2ac45`. Its cover identifies it as the Attorney General’s Chambers’ updated text; the bytes were obtained from the mirror, not compared with the [AGC-hosted file](https://lom.agc.gov.my/ilims/upload/portal/akta/outputaktap/2039295_BI/ACT%20791%20as%20at%201%20January%202024%20%20%28Final%29.pdf).

On PDF page 11, s3(2) names both sections 21 and 66. The body on PDF page 60 marks s66 deleted by Act 851; the contents entry on page 7 is not the body locator. With a local copy `act791.pdf`, check the hash and use `pdftotext -layout -f 11 -l 11 act791.pdf -` and `pdftotext -layout -f 60 -l 60 act791.pdf -` to inspect the two lines.

This is separately dated source-location evidence. It does not replay the original Act 851 PDF, establish current text or legal effect, change the frozen review row, or add an inactive-target batch replay route.

### Separate Customs Act 851 source replay

The [Royal Malaysian Customs MyTTx catalogue](https://www.myttx.customs.gov.my/legislation-guidance/)
links the [English Act 851 PDF](https://www.myttx.customs.gov.my/wp-content/uploads/2024/02/WJW23%EF%80%A21341-BI.pdf). The pinned copy
is 905,417 bytes and 209 physical pages, SHA-256
`46521e728fd9b8ef3954cb5a04815939f749d9494ed5e5c60409a0131640b414`.

- [p2](https://www.myttx.customs.gov.my/wp-content/uploads/2024/02/WJW23%EF%80%A21341-BI.pdf#page=2) separately prints assent and Gazette publication dates.
- [p199](https://www.myttx.customs.gov.my/wp-content/uploads/2024/02/WJW23%EF%80%A21341-BI.pdf#page=199) identifies the Tourism Tax Act as Chapter XII's
  principal Act. Section 97(2) prints the 1 January 2024 date against a
  list including s108.
- [p202](https://www.myttx.customs.gov.my/wp-content/uploads/2024/02/WJW23%EF%80%A21341-BI.pdf#page=202) contains the actual s108 deletion command
  for principal s66. Section 109 and the opening of Chapter XIII
  delimit it; the p7 contents entry is not the body locator.

The catalogue also links [an Act 791 pre-deletion publication](https://www.myttx.customs.gov.my/wp-content/uploads/2022/05/APPENDIX-1-Tourism-Tax-Act-2017.pdf).
Its searchable [p9](https://www.myttx.customs.gov.my/wp-content/uploads/2022/05/APPENDIX-1-Tourism-Tax-Act-2017.pdf#page=9) and [p44](https://www.myttx.customs.gov.my/wp-content/uploads/2022/05/APPENDIX-1-Tourism-Tax-Act-2017.pdf#page=44)
offer separate locators for the reference and the body of s66, respectively.
No PDF byte pin was established for that copy in this check; neither it
nor the separately dated post-deletion mirror is a substitute for the
pre-deletion input required for the full row.

With Python 3.10+ and Poppler, run the standalone Act 851 verification:

```sh
python3 scripts/replay_act851_customs_source.py --customs-pdf Act851-Customs.pdf
```

The receipt checks only the specified Customs-hosted English Act 851
copy and printed page roles. It does not assert byte identity to another
host, determine applicability or current text, replay inactive-11, or
change the 14/19 batch coverage.

### Exact pre-deletion AGC Act 791 and separate source roles

The [AGC English reprint as at 1 January 2023](https://lom.agc.gov.my/ilims/upload/portal/akta/outputaktap/1760933_BI/Act%20791%20Final.pdf)
is the pre-deletion edition named in the frozen register. It is 631,534
bytes and 66 physical pages (SHA-256
`99828b5df581a25d20f7c3ada1c78a19bffd03beec77f7049face645c6072da2`).
Its cover says it is an updated text, not an authentic text.
On [p11](https://lom.agc.gov.my/ilims/upload/portal/akta/outputaktap/1760933_BI/Act%20791%20Final.pdf#page=11), all of s3(2), including the references to
21 and 66, matches the pinned corpus after layout whitespace normalization.
[p60](https://lom.agc.gov.my/ilims/upload/portal/akta/outputaktap/1760933_BI/Act%20791%20Final.pdf#page=60) prints the text of s66(1) and (2) before
s67; the mark naming A1673 on that page is for s66(3) only.

This exact AGC reprint can be checked alongside the already pinned Customs
Act 851 PDF and four frozen corpus files:

| Frozen role at `e2e0370cae38ddf8a944581bbabdbce4c56377a6` | Git blob |
| --- | --- |
| Act 791 s3, actual source reference | `7b9dead2684d86f296bc138648fc7667be435e2a` |
| Act 791 s66, later corpus deletion marker (not pre-deletion text) | `6cb83447a2cae54b374e2f73c0e9dbf306ef4ed6` |
| Act 851 s97, printed date list | `a8a951be7812f4c9478a87102abdd6c2c9dfa3c4` |
| Act 851 s108, printed deletion command | `75b09e62c46c26b0d5a4d54451f3746a67609abf` |

With Python 3.10+ and Poppler:

```sh
python3 scripts/replay_act791_act851_source_chain.py \
  --agc-pre-deletion Act791-AGC-2023.pdf \
  --customs-amendment Act851-Customs.pdf --corpus /path/to/corpus
```

The separately hosted 2017 Customs Act 791 PDF above is not a byte-pinned
input. The 2024 corpus marker and mirror are not evidence of byte identity
to the AGC's post-deletion file. This source check reuses the Act 851
verifier without changing the batch, frozen classification or 14/19
coverage; inactive-11 still has no registered batch route. It does not
decide the legal effect of any clause.

## Optional Act 593 alternative-trigger replay (inactive-01)

The exact [4 July 2023 AGC updated text used by the corpus](https://lom.agc.gov.my/ilims/upload/portal/akta/outputaktap/1841142_BI/Act%20593%20-%20Muktamad%20as%20at%204.7.23%20%281.12.23%29%20%282%29.pdf#page=106)
shows deleted s157 alongside the distinct s158 alteration/addition
provision (PDF p106). Section 159 names both alternatives (p107). The
retained s157 reference does not make the s158 branch disappear.

The [AGC's Malay A1132 publication](https://lom.agc.gov.my/ilims/upload/portal/akta/outputaktap/996_BM/Akta%20A1132.pdf#page=4)
records publication on 27 September 2001 (PDF p2), provides for separate
commencement dates (s1(2)–(3), p3), and deletes Act 593 s157 in s5 (p4).
The Act 593 reprint assigns A1132 s5 to the 1 August 2002 group, not the
15 September 2012 group (p350), and dates the s157 entry independently
(p357). These are dates recorded in the reprint tables; this replay does
not independently verify either appointment notice.

With Python 3.10+, Poppler (`pdftotext`, `pdftoppm`), Tesseract with
English trained data (tested with 5.x), the two PDFs and the pinned
local corpus (or its three byte-identical provision files at the same paths):

    python3 scripts/replay_act593_alternative_evidence.py \
      --corpus /path/to/corpus --code /path/to/act593.pdf \
      --amendment /path/to/a1132.pdf

The scanned amendment is byte-verified before three page locators are
read through OCR. The command emits metadata only. The historical
`residual_reference` remains `independent_review_pending` and ineligible
for IR. No determination of the effect on any proceedings is made.

## Act 350: omitted schedule attachment marker (inactive-07)

The exact [1 October 2019 AGC reprint cited by the corpus](https://lom.agc.gov.my/ilims/upload/portal/akta/LOM/EN/Act%20350-Reprint%202019.pdf#page=15)
marks s17 omitted and prints s18's saving without an s17 citation (PDF p15).
On [PDF p16](https://lom.agc.gov.my/ilims/upload/portal/akta/LOM/EN/Act%20350-Reprint%202019.pdf#page=16)
the standalone bracketed s17 marker belongs to the omitted Second Schedule,
between its heading and omission label. The corpus places it on
`s-018.md:13`, but it is not an operative dependency of s18. As a contrast,
s15(3) refers to the Third Schedule in the Act's body (p15), and the Third
Schedule contains regulations (p16); this check does not drop all schedule
references.

With Python 3.10+, pdftotext, that exact PDF, and the pinned local corpus
(or its two byte-identical provision files in the same relative paths):

    python3 scripts/inactive_evidence.py --case inactive-07 --replay \
      --input corpus=/path/to/corpus --input reprint=/path/to/act350.pdf

Focused boundary tests (no source document required):

    python3 -m unittest test_act350_schedule_evidence

The replay and tests leave the historical `context_exclusion` row pending
and IR-ineligible. No scanner, aggregate count or legal conclusion changes.

## Federal Constitution: retained Article 17 references (inactive-13–18)

The [30 November 2025 AGC reprint](https://lom.agc.gov.my/ilims/upload/portal/akta/outputaktap/2630992_BI/REPRINT%202025%20-%20BI%20WJW25%EF%80%A20908%20Teks%20B5.pdf#page=42)
marks Article 17 repealed (PDF p41). Its editorial note (PDF p42) explains
why the text still names that Article. The note identifies the six article
references below as well as two Eighth Schedule references. The schedule
references are outside this six-row replay, not classified by it.

| Frozen records | Referencing text | PDF page(s) |
| --- | --- | --- |
| inactive-13, inactive-14, inactive-15 | Article 25(1), (1A), (2), referring to registration status | 50, 52 |
| inactive-16 | Article 28(1)(a), a pre-Merdeka status clause scoped to the preceding chapter provisions | 57 |
| inactive-17 | Article 28A(4), a separate pre-Malaysia-Day deeming clause explicitly scoped to Article 25 | 61 |
| inactive-18 | Article 43(7), which refers to how citizenship was acquired | 85 |

The 2025 pages were inspected in the AGC PDF's web rendering, but those
PDF bytes are not replay-verified. The 2020 edition below is separate.
To check the exact pinned corpus files, clause positions, and textual
qualifiers without supplying any PDF:

    python3 scripts/verify_art17_retained_references.py --corpus /path/to/corpus
    python3 -m unittest test_art17_retained_references

The corpus-only check neither authenticates a source PDF nor infers a
new route, any person's citizenship status, or the effect of a provision.
All six rows remain `context_review`, `independent_review_pending`,
and IR-ineligible. The frozen counts are unchanged.

## Act 140: two section 81 phrases and a separate section 82 note (inactive-03)

Use the cover, not a catalogue label or a running heading, to identify the
[MOT-hosted 1 January 2006 reprint](https://www.mot.gov.my/en/Documents/Penang%20Port%20Commission%20Act%201955%20%28act%20140%29.pdf#page=1).
Its cover says Act 140 / 1955; the [MOT catalogue](https://www.mot.gov.my/en/maritime/acts-and-policy)
lists it as Act 138, and the section amendment table's heading has 1967
(PDF p88). The body marks s49 deleted by A855 (p38); the table's s49 row
records 30 September 1993 (p88). This does not independently verify the
enacted amendment or a commencement instrument.

[PDF p68](https://www.mot.gov.my/en/Documents/Penang%20Port%20Commission%20Act%201955%20%28act%20140%29.pdf#page=68)
retains s49 in s81's auditor-demand language. It separately mentions
production of a book of account to a Commission member or authorized
person. The asterisk referring to an A855 penalty note attaches to the
amount in s82, not to s81. Neither the deleted reference nor the
neighbouring footnote establishes the effect of the rest of s81.

With Python 3.10+, pdftotext, the linked MOT PDF and the pinned corpus
(or the two byte-identical provision files at the same relative paths):

    python3 scripts/inactive_evidence.py --case inactive-03 --replay \
      --input corpus=/path/to/corpus --input reprint=/path/to/mot-act140.pdf
    python3 -m unittest test_act140_branch_evidence

The replay pins the MOT bytes, not the separately hosted AGC PDF cited by
the corpus. It leaves the historical `residual_reference` pending and
IR-ineligible. No operative effect, prosecution outcome or defect is inferred.

## Act 176: retained definition and separate bottling regulations (inactive-08)

This is the existing #5 occurrence, not a new finding. In the
[MIDA-hosted text dated 1 July 2021](https://www.investmalaysia.gov.my/media/1iuhkt1u/excise-act-1976.pdf#page=18),
Act 176 s2's licensed-premises definition keeps its internal references to
ss20, 24, 25 and 35 separate from Customs Act 1967 ss65 and 65A. The Act
marks s24 deleted by A1594 on [PDF p50](https://www.investmalaysia.gov.my/media/1iuhkt1u/excise-act-1976.pdf#page=50)
and assigns the deletion to 1 January 2020 in its
[amendment table, PDF p147](https://www.investmalaysia.gov.my/media/1iuhkt1u/excise-act-1976.pdf#page=147).

[Customs' copy of P.U. (A) 408/2019](https://www.customs.gov.my/images/06-prosedur/eksais/peraturan/P.U.A408-peraturan-eksais-membotol-dan-memindah-liquor-yang-memabukkanpindaan2019.pdf#page=6)
amends the 1977 bottling regulations (P.U. (A) 158/1977). It removes the
phrase from their regulation 2 definitions and inserts a definition for
regulation 5 alone, referring to Act 176 ss20 or 25 (PDF p7).
The regulation does not amend the text of Act 176 s2. The two instruments
record the same operative date, but P.U. (A) 408 is not the separate A1594
appointment notice, P.U. (B) 665/2019, named by the
[AGC amendment index](https://lom.agc.gov.my/principal-act.php?type=amendment).

Separate corroboration only: the [Customs web rendering of A1594](https://www.customs.gov.my/en/pg/Excise%20Act/EXCISE%20%28AMENDMENT%29%20ACT%202019.pdf#page=19)
shows that **A1594 s25** deletes **Act 176 s24** (PDF p19). A1594 s24
instead amends Act 176 s23B (pp18–19). The specific saving in A1594 s80
addresses pending compounding under s69 (p49); it is not a saving
specifically for s24. The [30 December 2023 AGC text cited by the corpus](https://lom.agc.gov.my/ilims/upload/portal/akta/outputaktap/2010390_BI/ACT%20176%20AS%20AT%2030.12.2023%20%28FINAL%29.pdf#page=18)
also displays the retained s2 reference (p18) and s24 deletion (p49).
Neither rendered PDF's bytes nor the separate appointment notice
are verified by this replay.

With Python 3.10+, pdftotext, the local pinned corpus (or the two byte-identical
provision files at the same paths), and exact MIDA and Customs regulation PDFs:

    python3 scripts/inactive_evidence.py --case inactive-08 --replay \
      --input corpus=/path/to/corpus --input mida-reprint=/path/to/2021-act176.pdf \
      --input bottling-regulations=/path/to/pu-a-408-2019.pdf
    python3 -m unittest test_act176_definition_evidence

The replay leaves the frozen `residual_reference` pending and IR-ineligible.
It does not verify later amendments, the effect on existing licences, or
whether any general savings apply.

## Federal Constitution: retained Article 163 and separate Article 162(4) saving (inactive-19)

The [AGC English reprint as at 15 October 2020](https://lom.agc.gov.my/ilims/upload/portal/akta/LOM/EN/Federal%20Constitution%20%28Reprint%202020%29.pdf#page=310)
has the Article 163 cross-reference in Article 162(1) at PDF p310, the
Article 163 repeal marker at p312, and an editorial note explaining why
the reference was retained at p314. The note is not a new enactment.

In the [original Constitution (Amendment) Act 1963](https://lom.agc.gov.my/ilims/upload/portal/akta/outputaktap/No.25%20of%201964%20BI.pdf#page=3),
the document itself identifies Act No. 25 of 1963 despite the `1964` URL
filename. Section 8 at PDF p3 (printed p241) invokes a Schedule. Its separate
rows on PDF p4 (printed p242) repeal Articles 163–165 in full, but for
Article 162 reach only clause (4) and preserve orders made under that
clause. The Act's cover gives 29 August 1963 for provisions not subject
to its separate dates. The saving in the Article 162(4) row is not attached
to Article 163 and the Schedule does not name Article 162(1) for repeal.

With Python 3.10+, Poppler, Tesseract's English model and exact copies
of those two public PDFs:

    python3 scripts/inactive_evidence.py --case inactive-19 --replay \
      --input corpus=/path/to/frozen/corpus \
      --input reprint=/path/to/federal-constitution-2020.pdf \
      --input amendment=/path/to/act-25-of-1963.pdf

The verifier binds both PDFs by SHA-256 before extraction and checks the
two pinned corpus files. It prints page locators and leaves the frozen
`context_review`, `independent_review_pending`, and IR ineligibility
unchanged. It does not determine present constitutional effect or the
status of a specific order or of any historical regulation.

## Act 593: irregular statements and the separate section 256 reference (inactive-02)

Two *Laws of Malaysia* reprints published by the Commissioner of Law Revision,
Malaysia, identify Act 593 and are reproduced as PDFs by independent archives.
The [January 2006 reprint](https://www.vertic.org/media/National%20Legislation/Malaysia/MY_Criminal_Procedure_Code.pdf#page=175)
includes the section 115 recording provision at PDF p72, section 256 at p108 and
both alternatives in section 420 at p175. The [October 2018 reprint](https://cyrilla.org/api/files/1568727997327dm3cpb84eaw.pdf#page=216)
marks section 115 deleted at PDF p81, still has a separate section 256 at p129,
and still names both in section 420 at p216. The deletion does not erase the
textual section 256 alternative.

The 2018 reprint's editorial note attributes the section 115 deletion to s16
of Act A1274 and gives 7 September 2007. The [AGC locator for A1274 s16](https://lom.agc.gov.my/ilims/upload/portal/akta/outputaktap/3031032_BM/Akta%20A1274.pdf#page=12)
is provided for follow-up. The replay checks the reprint note, **not** the
original amendment or its appointment notice. It does not establish a saving
rule, what happened to a particular statement, or its admissibility.

With Python 3.10+, Poppler and both exact PDF copies described above:

    python3 scripts/inactive_evidence.py --case inactive-02 --replay \
      --input corpus=/path/to/frozen/corpus \
      --input older-reprint=/path/to/cpc-january-2006.pdf \
      --input later-reprint=/path/to/cpc-october-2018.pdf

The command checks the three frozen corpus provisions against their recorded
pins and verifies PDF byte hashes before checking the dated page locators.
The frozen `context_review`, `independent_review_pending`, and IR
ineligibility remain unchanged.

### Optional source replay using the 15 October 2020 English reprint

The [AGC English 2020 reprint](https://lom.agc.gov.my/ilims/upload/portal/akta/LOM/EN/Federal%20Constitution%20%28Reprint%202020%29.pdf#page=40)
is separately byte-pinned. It marks Article 17 repealed at PDF p40 and its
editorial retention note identifies the same six clauses at p41. Each
reference is checked in its own body, not just in the note. The physical page
numbers differ from the 2025 rendering above:

| Frozen records | Clause(s) | 2020 PDF page |
| --- | --- | --- |
| inactive-13 | 25(1) | 48 |
| inactive-14, inactive-15 | 25(1A), 25(2), checked separately | 50 |
| inactive-16 | 28(1)(a), with its chapter-scope parent | 54 |
| inactive-17 | 28A(4), the separate Malaysia-Day clause | 58 |
| inactive-18 | 43(7) | 82 |

With Python 3.10+, Poppler, the exact 2020 PDF and pinned corpus:

    python3 scripts/inactive_evidence.py --case inactive-13 --replay \
      --input corpus=/path/to/frozen/corpus \
      --input reprint=/path/to/federal-constitution-2020.pdf

Selecting any of inactive-13 through inactive-18 runs the same six-case
replay. It does not verify 2025 PDF bytes or the Eighth Schedule provisions.
The earlier standalone corpus verifier still checks only corpus pins and
2025 locator metadata. Neither replay determines anyone's citizenship
status, legal effect, or IR eligibility.
