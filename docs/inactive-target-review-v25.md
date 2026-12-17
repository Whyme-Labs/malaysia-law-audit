# v0.25: inactive-target evidence register

Refs #29, #2, #5, #4. Based on validated v0.7 corpus result cc9c600 and pinned source revision e2e0370cae38ddf8a944581bbabdbce4c56377a6. This is a review of all 19 inactive-target occurrences, not a new full-corpus run or adjudication of 440 missing-target cases.

## Results

| Bucket | Occurrences | Treatment |
| --- | ---: | --- |
| Residual reference | 4 | Priority review of potentially obsolete operative text |
| Context review | 13 | Historical status, savings, transitional or schedule context unresolved |
| Context exclusion | 2 | Omitted schedule or wrong instrument, excluded only from the operative dangling-reference queue |
| Total | 19 | All retained in evidence register |

Four priority candidates: Act 593 s159→s157; Act 140 s81→s49; Act 791 s3(2)→s66; Act 176 s2→s24 (already tracked in #5). The first two were visually corroborated on official-hosted text pages. The tourism-tax case is corroborated by its pre-deletion text, Act 851 s108 and its specific commencement date of 1 January 2024 under s97(2); no independently verified post-2024 consolidated text is claimed. The Excise Act corroboration is carried over from #5 rather than rechecked here. All current legal effects remain unverified.

Act A1476 s3 deletes Act 197 s10, while s4 expressly preserves specified existing/pending matters. The apparent residual offence reference in s12(1)(c) therefore needs a temporal/savings assessment, not automatic promotion. Act 388 s30 also warrants review as a general savings provision. Six Article 17 references concern historic citizenship status; they are not new grants of citizenship. The Finance Act 812 insertion points to Sales Tax Act 806 s41 rather than Act 812's deleted s41.

## Reproducibility

Retrieved 88 structural instrument JSON blobs (>=400-byte retrieval filter), with no retrieval failures in those batches. Reconciled 440 missing and 19 inactive occurrences to the frozen summary. All 19 source/target pairs were inspected at the pinned upstream revision; Git blob IDs recorded. Official page-image checks and source URLs are attached per case. The register contains metadata and paraphrased review notes, not reproduced legislation.

The pure reconciliation function was executed in V8 against the retrieved reports. All 12 negative controls rejected count drift, wrong occurrence identity, changed report hashes, duplicate cases/reports, invalid pins, unknown buckets or premature legal/IR promotion. The offline validator is intended to read ALL 671 instrument reports, compare their counts and selected report blob pins, recompute source SHA-256 and Git blob IDs, verify inactive target markers, and replay the negative controls. It has not been executed against the full local checkout here.

```sh
node scripts/validate_inactive_targets.mjs .cache/malaysia-law
```

Requires Node 18+ and the pinned local corpus. No automatic classification by the validator. The manual classifications are review hypotheses, not independent legal labels; no current defect, unenforceability, legal conflict or proof is certified. Historical versions, subsequent amendments, Malay text and legal interpretation remain open. Do not treat this work as measuring scanner recall or concluding that the other 440 occurrences are defects.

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
