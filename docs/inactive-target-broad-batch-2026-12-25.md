# Inactive-target broad fresh batch: 16 recorded occurrences

Following the [seven-source AGC recovery](inactive-target-agc-recovery-2026-12-25.md), this independent local invocation at audit revision `b7a30ed823ce4ea424dcd2608f1feacb54cc0d63` and pinned corpus `e2e0370cae38ddf8a944581bbabdbce4c56377a6` selected all complete existing routes on 25 December 2026. The 12 registered routes represent 18 runnable frozen occurrences, plus one standalone-only case (inactive-11). The metadata-only full path check found three missing source roles across two routes, and verified zero cases. No alternate-edition or relaxed pin was used.

## Fresh replay result

| Batch state | Occurrences | IDs |
| --- | ---: | --- |
| Verified this run | 16 | 01–07, 09, 12–19 |
| Failed | 0 | — |
| Not run | 2 | 08, 10 |
| Replay unavailable in existing batch | 1 | 11 |

Stdout SHA-256 `5cf2989d466ace1051a9c5ad97892e073e8c8e4795037e2a1ab5e42aacea6fe6`. Normal and optimized Python output were byte-identical; `PYTHONOPTIMIZE=2` was inherited by verifier subprocesses. Fourteen rows had their exact corpus pins checked during this run; **04 and 09 are PDF-only** routes and correctly report `corpus_pins_checked_this_run=false`. Neither the historical 14/19 result nor the earlier 4-row run is added to this fresh numerator. The separate dated Act 791 check is not counted as a registered batch replay. All existing frozen buckets, review states, and IR eligibility remain unchanged.

## Additional source identities (exact existing pins)

Each named URL was requested once without following redirects. Fourteen returned a PDF matching the previously pinned SHA-256 and were retained locally. The VERTIC/CYRILLA roles are already documented independent archive copies, not AGC-hosted byte-equivalence claims. Three exact official URLs returned HTTP 403; no retry, bypass, or alternate source was used for the denied roles. The following table is metadata only, with no PDF or corpus bytes.

| Existing role and direct source | Bytes / status | SHA-256 (qualified or expected) |
| --- | ---: | --- |
| [inactive-02 older reprint (VERTIC archive)](https://www.vertic.org/media/National%20Legislation/Malaysia/MY_Criminal_Procedure_Code.pdf) | 539,320 (200) | `61bc15c41d3de04ee43ab4257aa997eaac92243c37ac9ed8a7cb676c2a7fd8b6` |
| [inactive-02 later reprint (CYRILLA archive)](https://cyrilla.org/api/files/1568727997327dm3cpb84eaw.pdf) | 1,507,662 (200) | `49af93b5e9310109bdd09a9aaa908a5a86319a0bd7a3c78734f69419074b11dd` |
| [inactive-03 MOT reprint](https://www.mot.gov.my/en/Documents/Penang%20Port%20Commission%20Act%201955%20%28act%20140%29.pdf) | 166,989 (200) | `73856b53beb6bd129f3c2621d62c7a26b54f132d8e8abae4e632ec34354b2afb` |
| [inactive-04 SSM reprint](https://www.ssm.com.my/Pages/Legal_Framework/Document/ROBA%201956_Act%20197_as%20at%201%20June%202017.pdf) | 435,111 (200) | `e89014870637b393b1ba27e27815139ed9f232ba54714ea8cf028c4a9c50f9d4` |
| [inactive-04 SSM amendment](https://www.ssm.com.my/Pages/Legal_Framework/Document/A1476_BI_Act%20A1476-ROBA.pdf) | 257,881 (200) | `61408dc258ef4afd4dee97cb3be689d700ac4e785691bd97f1fb3394be8591a0` |
| [inactive-04 SSM notice](https://www.ssm.com.my/Pages/Legal_Framework/Document/pub_20170126_P.U.%20%28B%29%2054_ROBA%28A%292015%20enforcemt%20dt_.pdf) | 369,342 (200) | `695c903c4e0282063565b566b934f0bf643e2733697c289113416baa63bf8782` |
| [inactive-07 AGC reprint](https://lom.agc.gov.my/ilims/upload/portal/akta/LOM/EN/Act%20350-Reprint%202019.pdf) | 357,420 (200) | `f0a607d1ef4452ee46288cb603acefa7bf4c469e59d2260a6858e687ba090ba9` |
| [inactive-08 MIDA reprint](https://www.investmalaysia.gov.my/media/1iuhkt1u/excise-act-1976.pdf) | 403; not acquired | `ec324a61357297e1b010eea3fb1722b3cb684704be8849e6f476e3eb94207862` |
| [inactive-08 Customs regulations](https://www.customs.gov.my/images/06-prosedur/eksais/peraturan/P.U.A408-peraturan-eksais-membotol-dan-memindah-liquor-yang-memabukkanpindaan2019.pdf) | 640,099 (200) | `f390cd32bcb8ec84b2e2e187dc32764e9cd8d4cd1a6a21887879ec3169241cbb` |
| [inactive-09 SKM Act 502](https://beta.skm.gov.my/images/01-utama/perundangan/akta-peraturan/act-502-final-1.10.2021.pdf) | 917,215 (200) | `d6c7f6cf58cd7c69f9bab75f5add08e2756792e39a901b40172ce6088de472c9` |
| [inactive-09 SKM Act 665](https://beta.skm.gov.my/images/01-utama/perundangan/akta-peraturan/act-665-as-at-1-october-2023-reprint-online-version.pdf) | 854,122 (200) | `370c1c24dd3629d2ff9ce408df1cac46a6bec8f113c0749890d9d442d3defbb3` |
| [inactive-09 PPJ vesting order](https://gerbang.ppj.gov.my/storage/akta133/97/97.pdf) | 413,216 (200) | `47770d0d3b58b532cc8ba46f0cd1b34e1ff84947c0aba2387f8fb432ce8db7f7` |
| [inactive-10 SC original](https://www.sc.com.my/api/documentms/download.ashx?id=d15d8121-57ce-44f9-a3e1-36da0191b965) | 403; not acquired | `f65b7ac0c5bb7f6350dd0312756b8dbe2731054ab31c2c588b98157c2c199452` |
| [inactive-10 AGC updated](https://lom.agc.gov.my/ilims/upload/portal/akta/outputaktap/3252998_BI/Act%20671%20%28Online%202026%29.pdf) | 3,387,784 (200) | `a37182b2a1532511561bbd269e7058dce658c56086c58087271d810bdb4c3fb9` |
| [inactive-10 SC notice](https://www.sc.com.my/api/documentms/download.ashx?id=e4f2621a-2042-4356-aaab-57807995b8e3) | 403; not acquired | `a69c16f518726e6fb279cf00d81b7d8c514583ebfe9dcfa1d9bd63378d0044a5` |
| [inactive-13–18 and 19 AGC 2020 reprint](https://lom.agc.gov.my/ilims/upload/portal/akta/LOM/EN/Federal%20Constitution%20%28Reprint%202020%29.pdf) | 1,449,791 (200) | `b5b3af38c6fef1a5b7a95ed0232588baece9b26beaf810643411f63be949bd9d` |
| [inactive-19 AGC amendment](https://lom.agc.gov.my/ilims/upload/portal/akta/outputaktap/No.25%20of%201964%20BI.pdf) | 177,962 (200) | `8fcf749e5b3ee64ce2c7310e3bc2c4e4e29d6c589133989e463c98d0302dab9e` |

All six earlier source PDFs for 01, 05/06, 12 are the exact local copies documented in the linked AGC recovery supplement. The new Act 806 and Act 791 roles were not substituted for any missing input.

## Selected scope and remaining gates

- 02: historical Act 593 reprints distinguish s115 from separate s256 and s420; the original A1274 and appointment notice were not checked.
- 03: MOT Act 140 pp38/68/88; s49 deletion, s81 source and s82 penalty note remain separate; no enacted A855 or commencement instrument assertion.
- 04: SSM Act 197 pp14–15, A1476 p4 and notice p2 distinguish deletion, saving and printed appointment date; PDF-only check.
- 07: Act 350 pp15–16 distinguish omitted Second Schedule attachment label from s18 and Third Schedule comparator.
- 09: Act 502 pp17/94/95/99, Act 665 pp11–13, PU(A)345 pp4–5 establish distinct printed source roles only; PDF-only check.
- 13–18: one 2020 Constitution PDF, repeal p40, editorial note p41 and separately bound body clauses pp48/50/54/58/82; no 2025 PDF/Eighth Schedule claim.
- 19: same exact 2020 reprint pp310/312/314, plus separate 1963 amendment pp1/3/4; no inference of present legal effect.

**Missing exact inputs:** inactive-08 requires its MIDA reprint (Customs regulations qualified); inactive-10 requires its SC original and SC appointment notice (AGC updated copy qualified). All three missing files are individually pinned in the table. Existing exact local copies obtained legitimately would allow a fresh full 12-route replay; no weaker criterion is accepted. Inactive-11 remains standalone, without a registered batch route. Independent legal/practitioner review and authentic/current legal effect remain outside this textual-source pass.

## Reproduce the ready batch

Retrieve previously pinned copies legitimately and put the six prior PDFs and qualified additional PDFs into a local `inputs/` directory, using the filenames shown in the manifest. Keep the corpus checkout at the frozen revision in `./corpus`. Do not use these paths as an instruction to retrieve denied sources. Use the original existing scripts, not modified verifiers. Example `manifest.json` (relative paths are interpreted from the manifest):

```json
{
  "corpus_revision":"e2e0370cae38ddf8a944581bbabdbce4c56377a6",
  "replays":[
    {
      "case":"inactive-01",
      "inputs":{
        "corpus":"./corpus",
        "code":"./inputs/Act593.pdf",
        "amendment":"./inputs/A1132.pdf"
      }
    },
    {
      "case":"inactive-02",
      "inputs":{
        "corpus":"./corpus",
        "older-reprint":"./inputs/cpc2006.pdf",
        "later-reprint":"./inputs/cpc2018.pdf"
      }
    },
    {
      "case":"inactive-03",
      "inputs":{
        "corpus":"./corpus",
        "reprint":"./inputs/act140.pdf"
      }
    },
    {
      "case":"inactive-04",
      "inputs":{
        "reprint":"./inputs/act197.pdf",
        "amendment":"./inputs/a1476.pdf",
        "notice":"./inputs/pub54.pdf"
      }
    },
    {
      "case":"inactive-05",
      "inputs":{
        "corpus":"./corpus",
        "reprint":"./inputs/Act530.pdf",
        "amendment":"./inputs/A1176.pdf"
      }
    },
    {
      "case":"inactive-07",
      "inputs":{
        "corpus":"./corpus",
        "reprint":"./inputs/act350.pdf"
      }
    },
    {
      "case":"inactive-09",
      "inputs":{
        "act502":"./inputs/act502.pdf",
        "act665":"./inputs/act665.pdf",
        "vesting-order":"./inputs/puA345.pdf"
      }
    },
    {
      "case":"inactive-12",
      "inputs":{
        "corpus":"./corpus",
        "finance":"./inputs/Act812.pdf",
        "sales-tax":"./inputs/Act806.pdf"
      }
    },
    {
      "case":"inactive-13",
      "inputs":{
        "corpus":"./corpus",
        "reprint":"./inputs/constitution2020.pdf"
      }
    },
    {
      "case":"inactive-19",
      "inputs":{
        "corpus":"./corpus",
        "reprint":"./inputs/constitution2020.pdf",
        "amendment":"./inputs/constitution1963.pdf"
      }
    }
  ]
}
```

```sh
PYTHONDONTWRITEBYTECODE=1 python3 -B scripts/inactive_evidence.py --batch-manifest manifest.json > fresh.json
PYTHONDONTWRITEBYTECODE=1 PYTHONOPTIMIZE=2 python3 -B -OO scripts/inactive_evidence.py --batch-manifest manifest.json > fresh-OO.json
cmp fresh.json fresh-OO.json
sha256sum fresh.json
```

This uses Python 3.12.16, Poppler 25.03.0 and Tesseract 5.5.0, as in the earlier pass. The exact Article 17 dependency `scripts/verify_art17_retained_references.py` is present in current main (Git blob `4d4104d08374fa44f46ebf6dd56871a5715418d9`). A first local incomplete-snapshot attempt omitted it and correctly failed its six-row route; the full exact snapshot was used for both successful parity runs above. No repository changes were needed to repair the local snapshot.
