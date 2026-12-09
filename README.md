# Malaysia Law Audit v0.5

Research prototype, not legal advice or authoritative consolidation. See `README-v04.md` for the previous release and evidence.

## Run the full-checkout screening locally

Requirements: Git, Bash, Python 3.10+, outbound HTTPS access to public GitHub. No paid data, API key, LLM, government portal scrape, or additional repository is required. Allow disk space for a large repository. The bootstrap script performs a partial Git clone retaining history, then checks out the pinned snapshot; required blobs are fetched on demand.

```bash
bash scripts/bootstrap.sh
```

The default snapshot is `e2e0370cae38ddf8a944581bbabdbce4c56377a6` of `lexifina/malaysia-law`; the audit date is 2026-12-09. The clone is stored under `.cache/malaysia-law` (ignored by Git). The script verifies historical commits required for the pinned replay, tests all five modules, runs historical PDPA replay, screens principal Acts and the Constitution, runs whole-section amendment screening and reproduces the previous curated numerical and logic experiments. Results are written under `results/<date>-<short-commit>/`. The script does not modify upstream law or upload anything. On interrupted runs, retain or move the partial results directory aside before retrying. If you already have a clean local checkout at the desired commit with the requisite history, use `CORPUS_DIR=/absolute/path/to/malaysia-law bash scripts/bootstrap.sh`. Override `CORPUS_REF` and `AUDIT_AS_OF` only deliberately; a different snapshot does not itself guarantee current legal accuracy.

## Store our work in a private GitHub repository

Create an empty private repo, e.g. `Whyme-Labs/malaysia-law-audit`, with no initial README/license. Ensure the GitHub connector has access. From this extracted directory, after reviewing the contents:

```bash
git init -b main
git add .
git status --short
git commit -m "Initialize Malaysia Law Audit v0.5"
git remote add origin https://github.com/Whyme-Labs/malaysia-law-audit.git
git push -u origin main
```

If you initialize before the audit, commit the results separately afterwards. Existing Git credentials with push access are needed. Never add the source checkout or private credentials to the repository. The upstream license notes that redistribution permission is not stated. The scanner emits references to sources rather than full legislative texts; previous curated evidence contains short quoted extracts. Review before sharing or publishing. No raw corpus is included in this archive.

## Outputs and limits

- `summary.json`: compact starting point for review; separate structural and amendment counts, skip counts, and replay status.
- `structural/summary.json`: first 100 explicit internal reference candidates, plus counts; per-instrument results in `structural/instruments/` (source paths, line numbers, hashes and candidate IDs). The reference grammar is heuristic; does not resolve clause-level references, all external references, ranges, page-only instruments or subsidiary legislation. Explicit internal references are prioritized, not confirmed defects.
- `amendments.json`: potential unapplied whole-section amendment operations and inventories. Repository commencement dates may be incomplete or wrong; validate against official notices. Does not apply all amendments automatically.
- `replay.json`: historical pinned sample, with exact blob SHA checks. `research.json`, `logic.json`: previous curated experiments.

42 unit tests pass in the local sandbox; an additional synthetic Git-checkout integration smoke test passed. Shell syntax validated. Direct clone remains blocked by DNS in this environment, so the actual full-corpus bootstrap has **not** been executed or benchmarked here. The package includes no remote GitHub mutations and the full-corpus results must be generated on a connected machine.
