# Act 638 s6(a): frozen references inside an explicit exception

This opt-in check covers **two** historical deferred IDs in the [wider screening inventory](https://github.com/Whyme-Labs/malaysia-law-audit/issues/37). It is distinct from the [Act 638 date provenance guide](act638-date-provenance.md): that guide checks the historical note and edition/amendment dates; this one checks the typed reference list printed within a specific clause.

Physical page 8 of the exact Malay publication names **Akta Dadah Berbahaya 1952** before the exception marker **`kecuali`**. The two frozen literals, **16** and **17**, are the final section designators inside that exception. In the Malay layout the last number wraps before the clause ends; the following clauses are outside that exception's physical bounds. The exact English corpus line names **Dangerous Drugs Act 1952** and uses **`except for`**, with the same section, paragraph, and subsection designators in the same order. The replay compares the literal roles and typed numbers; it does not claim byte equivalence or full translation fidelity.

This does not determine exceptions applicable to any person or case, verify the named Act's target sections, alter the frozen dispositions, or change the separate inactive-reference batch.

## Exact inputs and replay

- [MOHA-hosted Malay Act 638 updated text](https://moha.gov.my/utama/images/akta-pekeliling-garispanduan/bhg-kepenjaraan-antidadah-rela/akta/Akta_638_-_Akta_Agensi_Antidadah_Kebangsaan_2004.pdf), the same pinned 17-page, 355,590-byte publication used by the date guide; SHA-256 `cdf5707318cb5aec8833ad0168b10c2cbaa02c013ac1c1a5b181e33a798f7d34`.
- Export the [exact corpus English s6 file](https://github.com/lexifina/malaysia-law/blob/e2e0370cae38ddf8a944581bbabdbce4c56377a6/acts/2004/638-national-anti-drugs-agency/s-006.md) from the pinned revision using `git show`. Git blob `cf4df82cb0beee51eac0d479a677088dce46b2f6`, SHA-256 `ee9c79e1f95851b623a0f6c15a2b47216f0386e71e68d555a5c8986315bf685d`.
- Extract the frozen `reference-spans.json` and `reference-context-v30.json` from the [retained metadata artifact](https://github.com/Whyme-Labs/malaysia-law-audit/actions/runs/48503067972/artifacts/16382416037). The [Act 860 guide](act860-schedule-row20-evidence.md#exact-inputs-and-replay) records their exact byte hashes and the reproducible fallback.

From the audit checkout, with Python 3.10+ and Poppler:

```sh
python3 scripts/replay_act638_exception_roles.py \
  --moha-pdf /path/to/act638-my.pdf --corpus-s6 /path/to/s-006.md \
  --spans /path/to/reference-spans.json --context /path/to/reference-context-v30.json
```

Exit 0 emits only typed numbers, role metadata, and the two exact frozen IDs. Mismatched bytes, the wrong exception marker, or an unmatched branch or role exits 2 without a receipt. This is not a workflow gate. Keep PDFs and raw corpus files out of Git.
