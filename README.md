# Malaysia Law Audit v0.156

Research prototype for screening a pinned corpus. This is not a statement of current law, an authoritative consolidation, or legal advice.

## Pinned validation

- Research source: `519f27493e446cf554c298d6fa10e12169488f91` (the validated code promoted here).
- Corpus: `lexifina/malaysia-law@e2e0370cae38ddf8a944581bbabdbce4c56377a6` (2026-12-09 snapshot).
- [Exact research validation run](https://github.com/Whyme-Labs/malaysia-law-audit/actions/runs/48970761700): the full pinned stack passed, including 74 Lean gates. This run is evidence for the research SHA, not for a future merge SHA. After promotion, check the workflow run for the actual `main` commit.

From a clean checkout, use Git, Bash, Python 3.10+, Node.js 18+, and Lean 4.24.0. Use an existing clean corpus checkout at the exact SHA above, or fetch only that snapshot into a new scratch directory:

```bash
work="$(mktemp -d)"
git init -q "$work/corpus"
git -C "$work/corpus" fetch --depth=1 --no-tags \
  https://github.com/lexifina/malaysia-law.git e2e0370cae38ddf8a944581bbabdbce4c56377a6
git -C "$work/corpus" checkout --detach FETCH_HEAD
git rev-parse HEAD
git -C "$work/corpus" rev-parse HEAD
node scripts/validate_finance_683.mjs "$work/corpus" &&
  bash scripts/validate_research_stack.sh "$work/corpus" "$work/validation"
```

Check the command exit status and `$work/validation/status.tsv`. The full stack must exit zero; a missing Lean compiler exits 3. For an exact replay of the recorded research run, check out the research SHA above; for promotion validation, run from the actual candidate or merged commit and record that SHA instead. The GitHub workflow runs only on trusted refs and reports the audit and corpus SHAs separately.

### Optional Act 265 locator sidecar

From the current main checkout, reuse the clean pinned corpus above
(or replace `"$work/corpus"` with its path):

```bash
python3 scripts/act265_coverage_marker.py --self-test &&
  python3 scripts/act265_coverage_marker.py "$work/corpus"
```

This separate, read-only command prints a JSON sidecar. It is not a
validation-stack or CI gate. The [coverage marker](docs/act265-source-binding.md#coverage-marker)
records source locators only for s60E(1)(a)–(c); the structural result
remains page-only and unparsed.

See the [source-evidence index](docs/source-evidence-index.md) to choose a batch replay, a standalone check, or a source locator.

The [25 December AGC source-recovery supplement](docs/inactive-target-agc-recovery-2026-12-25.md) records seven exact recovered source files, a fresh four-occurrence batch, and the separate Act 791 official post-deletion source role. It does not promote the historical 14/19 batch result, legal classifications or independent review.

The [broader fresh batch supplement](docs/inactive-target-broad-batch-2026-12-25.md) documents 16 verified occurrences across 10 existing routes, no failures, and byte-identical normal and optimized replay receipts. Two routes remain blocked by three unavailable exact source roles; historical counts and independent-review status remain unchanged.

**26 December research hardening checkpoint (local reproducibility, not legal sign-off).**

- Act 613: separate [footnote](docs/act613-footnote-boundary-evidence.md), [successor](docs/act613-section-file-boundary-evidence.md) and [hierarchy/marker](docs/act613-structural-boundary-evidence.md) supplements establish exact source-layout evidence for all 18 previously held identities. Original census unchanged; 128 new rejection controls.
- Act 671: [dated AGC mixed-reference roles](docs/act671-agc-2024-typed-role-evidence.md) bind four exact corpus files; 21 negative controls. No conclusion about current legal effect.
- Scoped replay: [fixed-pattern locality certificate](docs/scoped-content-locality-certificate.md) and fail-closed corrections for [overlapping anchors](docs/scoped-replay-overlapping-anchor.md), [paragraph-end qualifiers](docs/scoped-replay-paragraph-end-qualifier.md) and [conflicting Roman/lettered roles](docs/scoped-replay-roman-role-guard.md). The 31-test engine preserves the [exact historical PDPA replay](docs/pdpa-overlap-historical-replay.md); the mathematical locality certificate is separate from the subsequent Lean proof below.
- v0.44: [coordinate/capture-role hardening](docs/discrepancy-v44-coordinate-role-check.md) preserves all 3,438 screening rows and [reproduces the archived full report](docs/discrepancy-v44-archived-full-replay.md) exactly in baseline and corrected runs. Independent legal review remains outstanding.

**26 December formal-model and evidence-integrity checkpoint (morning).**

The exact Lean 4.24.0 compiler was restored and five independently checked changes added 66 model theorems and one lexical metadata-verifier correction:

| Verified commit | Research guide | Bounded or formal result |
| --- | --- | --- |
| [`f0ad91a`](https://github.com/Whyme-Labs/malaysia-law-audit/commit/f0ad91a843a80fe137f10ce8d72796abde644154) | [Fixed-pattern count projection](docs/scoped-content-lean-locality-2026-12-26.md) | 11 theorems; arbitrary finite token rows and target indices. |
| [`fba9fe6`](https://github.com/Whyme-Labs/malaysia-law-audit/commit/fba9fe658ea70fdf3eeece0d17852e14dc86a683) | [Exact scoped output and refusal](docs/scoped-content-lean-exact-rows-2026-12-26.md) | 9 theorems; exact output, sibling preservation; 50,083 synthetic Python target cases. |
| [`7aab3bf`](https://github.com/Whyme-Labs/malaysia-law-audit/commit/7aab3bfcff23a19f2e64503ee74fd47ddbb78bad) | [Structural amendment ordering](docs/amendment-replay-lean-chain-2026-12-26.md) | 17 theorems; guarded commutation/identity; 70,896 synthetic strict-replay calls. |
| [`d269707`](https://github.com/Whyme-Labs/malaysia-law-audit/commit/d269707881ee0c9079ff505e949155133383b02d) | [Typed literal-start chains](docs/commencement-lean-literal-chains-2026-12-26.md) | 16 theorems; scope/axis-preserving ordering; 5,184 pairs and 373,248 triples. |
| [`fea32c5`](https://github.com/Whyme-Labs/malaysia-law-audit/commit/fea32c549a4fda4b438171b599160129f9fabda2) | [Discrepancy status and capture integrity](docs/discrepancy-v44-status-role-check-2026-12-26.md) | 13 theorems; forged status/body suppression now refused, eight actual pinned-row controls; archived full reports unchanged. |

All new Lean modules passed their existing kernel entry points. An additional offline sweep compiled eight exact tracked modules and 66 generated modules from the retained historical run, **not** a fresh regeneration of those historical files or a full current-main stack run. Python checks remain separately bounded; these model proofs do not prove Python or statutory equivalence, source authenticity, operative dates, or legal effect. The archived v44 report and all established coverage/review states remain unchanged.

**Remaining research release gates:** recover the three exact missing source roles in [inactive-08 and inactive-10](docs/inactive-target-broad-batch-2026-12-25.md) (MIDA reprint, SC original and SC appointment notice), then run the full registered 12-route source replay without relaxing its existing pins. Inactive-11 remains a separate unregistered route. Complete the [independent reviewer exercises and dated acceptance record](docs/research-release-v156-083d604.md); validate the exact intended release head. The historical 14/19 and separate fresh 16-occurrence results are unchanged and not cumulative. No corpus-completeness or current-law verdict is implied.

The [Scope Lab interactive research showcase and film-generation source](demo/scope-lab/README.md) demonstrate the exact scoped amendment model, counterexamples and proof limits. They are pinned to the recorded source revision, not an authoritative current-law determination.

For the reviewer entry point, use the [frozen research release candidate and supplemental checkpoint](docs/research-release-v156-083d604.md), including the exact revisions, reproducible exercises and outstanding acceptance gates.

### Optional checks for subsection labels in source PDFs

These read-only checks use Python and Poppler's `pdftotext`:

- [Act 415, section 3](docs/act415-s3-physical-label-evidence.md): distinguish opening labels from inline references on PDF page 5.
- [Act 641, section 35](docs/act641-s35-physical-label-evidence.md): check opening labels and extracted spacing on PDF page 27.

Each guide gives the pinned PDF, its hash and the replay command. These checks are not validation-stack or CI gates and do not establish corpus equivalence or legal effect.

## What a pass means

Python and JavaScript verify selected evidence and extract and replay findings against the pinned snapshot. Lean checks encoded model claims, including finite fixtures and specified unbounded theorems over formal abstractions. These checks are not a proof of exhaustive agreement with the input rows or statute. Unreadable or unparsed sources, unresolved references, and unresolved commencement are not clean findings. This is not a proof of corpus completeness, legal interpretation, or operative law.

Do not commit the corpus checkout, credentials, or generated report bundles. Upstream redistribution permission is not stated; curated evidence may include short quotations. Review output before redistributing it.

## Earlier baseline: v0.5 bootstrap

Requirements: Git, Bash, Python 3.10+, outbound HTTPS access to public GitHub. No paid data, API key, LLM, government portal scrape, or additional repository is required. Allow disk space for a large repository. The bootstrap script performs a partial Git clone retaining history, then checks out the pinned snapshot; required blobs are fetched on demand.

```bash
bash scripts/bootstrap.sh
```

The default snapshot is `e2e0370cae38ddf8a944581bbabdbce4c56377a6` of `lexifina/malaysia-law`; the audit date is 2026-12-09. The clone is stored under `.cache/malaysia-law` (ignored by Git). The script verifies historical commits required for the pinned replay, tests all five modules, runs historical PDPA replay, screens principal Acts and the Constitution, runs whole-section amendment screening and reproduces the previous curated numerical and logic experiments. Results are written under `results/<date>-<short-commit>/`. The script does not modify upstream law or upload anything. On interrupted runs, retain or move the partial results directory aside before retrying. If you already have a clean local checkout at the desired commit with the requisite history, use `CORPUS_DIR=/absolute/path/to/malaysia-law bash scripts/bootstrap.sh`. Override `CORPUS_REF` and `AUDIT_AS_OF` only deliberately; a different snapshot does not itself guarantee current legal accuracy.

## Outputs and limits

- `summary.json`: compact starting point for review; separate structural and amendment counts, skip counts, and replay status.
- `structural/summary.json`: first 100 explicit internal reference candidates, plus counts; per-instrument results in `structural/instruments/` (source paths, line numbers, hashes and candidate IDs). The reference grammar is heuristic; does not resolve clause-level references, all external references, ranges, page-only instruments or subsidiary legislation. Explicit internal references are prioritized, not confirmed defects.
- `amendments.json`: potential unapplied whole-section amendment operations and inventories. Repository commencement dates may be incomplete or wrong; validate against official notices. Does not apply all amendments automatically.
- `replay.json`: historical pinned sample, with exact blob SHA checks. `research.json`, `logic.json`: previous curated experiments.
