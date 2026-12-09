# Structural triage v0.6

Baseline audit: `results/2026-12-09-e2e0370cae38/structural/summary.json` at audit commit `28db15d398737c2eae2142827363a3aa2f21bbbe`. Corpus pin: `e2e0370cae38ddf8a944581bbabdbce4c56377a6` in `lexifina/malaysia-law`. Review on 2026-12-09.

| Source | Line | Target | Triage |
| --- | ---: | --- | --- |
| `acts/1976/176-excise/s-002.md` | 57 | 24 | Retain as inactive target; the section file is explicitly deleted. See issue #5. |
| `acts/1983/291-patents/s-090.md` | 41 | 5 | Appended note reproducing Act A1649 section 69; not a reference to the containing Patents Act section 5. |
| `acts/1983/291-patents/s-090.md` | 43 | 6 | Same appended note. |
| `acts/2004/639-finance/s-024.md` | 15 | 111 | Quoted insertion into Income Tax Act 1967. See Act 639 section 3, subsection (4). Target text not verified. |
| `acts/2023/851-finance-no-2/s-085.md` | 13 | 17A | Quoted insertion into Labuan Business Activity Tax Act 1990. See Act 851 section 79, subsection (1); target present at `acts/1990/445-labuan-business-activity-tax/s-017-a.md` in corpus. |

The five classifications were checked against live pinned source lines. An independent JavaScript reproduction of the boundary logic recognized the four embedded references and retained the Excise reference. The Python implementation passed 48 local unit tests (42 existing, six added). The full-corpus Python run has not yet been performed on v0.6.

The parser does not infer a destination instrument, does not treat an embedded reference as valid, and preserves each deferred reference's source path, line, SHA-256, target, original scope and context flag in per-instrument output. The summary separately counts deferred references and explicitly internal deferred references. This is a change in classification, not a deletion of evidence. It only recognizes explicit amendment preambles with curly-quoted blocks and appended amendment notes with an explicit introduction. Other formats remain unresolved. Closing-quote lines are conservatively deferred as a whole; appended notes remain deferred through EOF. Nested curly quotes are counted.

## Reproduce without overwriting the baseline

From the repository root, with the existing pinned checkout:

```sh
python3 -m unittest -v test_reference_context
python3 corpus_scan.py .cache/malaysia-law --output results/2026-12-09-e2e0370cae38-v06-context/structural
```

Inspect `structural/summary.json` and the `deferred_context` lists. Compare the total reference occurrences (sum across statuses), provision counts, deferred counts, and the five known candidate outcomes against the baseline. Do not infer a corpus-wide accuracy improvement until a representative labelled sample is reviewed. No raw law is committed by this change.
