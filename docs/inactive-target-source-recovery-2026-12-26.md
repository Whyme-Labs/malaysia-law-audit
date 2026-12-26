# Inactive-target source recovery and isolated replay — 26 December 2026

This is a new **single-route source-evidence replay**, not a new legal disposition or full-batch count. It follows the [25 December broad batch](inactive-target-broad-batch-2026-12-25.md) and uses its unchanged registry, runner and verifier at main checkpoint `88318c8a85315b844c69018e51c3aca2c8ba3b7f`.

## Exact original documents recovered

All three PDF files previously held after HTTP 403 were downloaded by ordinary public-browser export on 26 December. The original bytes, PDF signature and page count matched the registered expectations; no printed or transformed preview was substituted.

| Route / role | Publisher source | Bytes | Pages | SHA-256 |
|---|---|---:|---:|---|
| inactive-08 / mida-reprint | [MIDA Act 176, reprint 1 July 2021](https://www.investmalaysia.gov.my/media/1iuhkt1u/excise-act-1976.pdf) | 1,345,073 | 156 | `ec324a61357297e1b010eea3fb1722b3cb684704be8849e6f476e3eb94207862` |
| inactive-10 / original | [SC Act 671, 28 September 2007](https://www.sc.com.my/api/documentms/download.ashx?id=d15d8121-57ce-44f9-a3e1-36da0191b965) | 955,442 | 346 | `f65b7ac0c5bb7f6350dd0312756b8dbe2731054ab31c2c588b98157c2c199452` |
| inactive-10 / notice | [SC P.U.(B) 518/2011](https://www.sc.com.my/api/documentms/download.ashx?id=e4f2621a-2042-4356-aaab-57807995b8e3) | 142,462 | 1 | `a69c16f518726e6fb279cf00d81b7d8c514583ebfe9dcfa1d9bd63378d0044a5` |
| inactive-10 / updated | [AGC Act 671, updated text as at 5 February 2024](https://lom.agc.gov.my/ilims/upload/portal/akta/outputaktap/3252998_BI/Act%20671%20%28Online%202026%29.pdf) | 3,387,784 | 607 | `a37182b2a1532511561bbd269e7058dce658c56086c58087271d810bdb4c3fb9` |

The remaining [Customs P.U.(A) 408/2019](https://www.customs.gov.my/images/06-prosedur/eksais/peraturan/P.U.A408-peraturan-eksais-membotol-dan-memindah-liquor-yang-memabukkanpindaan2019.pdf) companion was available in the previous batch but not in the reset workspace. A fresh ordinary GET and browser navigation each received HTTP 502; exact bytes remain unavailable. Its expected digest remains `f390cd32bcb8ec84b2e2e187dc32764e9cd8d4cd1a6a21887879ec3169241cbb`. Route inactive-08 stays held; no web-index text or alternate edition passed as original.

## Reproducible single-route evidence check

- Frozen corpus `lexifina/malaysia-law@e2e0370cae38ddf8a944581bbabdbce4c56377a6`, exact required files at original paths: `acts/2007/671-capital-markets-and-services/s-384.md`, Git blob `888f9fecebf222f0613cb0fde1efe31c0491822d`; `s-068.md` blob `11262df27af417e9f1cf232d7fb93b334b3dd46a`. Both byte-checked before replay; the unused Act 176 pair was also recovered and matched but not replayed.
- Registry `formal/inactive-target-review.json` blob `433be1f2608f8ce24358bdad3dfa2209de0fa294`; runner `scripts/inactive_evidence.py` blob `89fb07707725e6558f9ce78ab7664c59a2883640`; actual route `scripts/replay_act671_transition_evidence.py` blob `826873e6bebfbb6232e9d3c73a73b73554ebf196`. All 12 declared route scripts were materialized from the exact checkpoint and Git-blob verified for registry validation. No other route was executed.
- Manifest contains the frozen corpus revision and one replay, `inactive-10`, with `corpus`, `original`, `updated` and `notice` inputs. Run with `python3 -B scripts/inactive_evidence.py --batch-manifest <manifest>` and again with `PYTHONOPTIMIZE=2 python3 -B -OO scripts/inactive_evidence.py --batch-manifest <manifest>` using the exact checkout and independently retained inputs.
- The two JSON receipts were byte-identical, SHA-256 `04799da13bb3975621d971102535a80b17accde22427b4815bfe14ad289b413a`. Result: `verified_this_run=1`, `failed=0`, `not_run=17`, `replay_unavailable=1`, verified IDs exactly `["inactive-10"]`.
- Route result: dated textual transition evidence and corpus pins verified; updated clause matched the pinned corpus. Original pages 86, 311, 313; AGC updated pages 136, 547, 550; notice page 1. The updated text disclaims authenticity, and the receipt expressly does not determine legal effect, review the original A1406 gazette, or verify later SC consolidated bytes.

The immutable earlier 14/19 result and the separate earlier 16-case run are **unchanged**, not added to this single-route run to manufacture a broad-batch figure. The registry remains independent-review-pending and IR-ineligible. Inactive-11 remains outside the registered executable routes. Raw PDFs and receipts are retained privately for reproducibility, not redistributed in Git. No legal classification, current-law determination or legal signoff is implied.
