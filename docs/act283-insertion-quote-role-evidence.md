# Act 283 s31: dated insertion and quoted-reference roles

Standalone read-only replay for six deferred frozen v0.29/v0.30 occurrence IDs. This is printed source provenance, not current-law advice, a legal conclusion, a target-presence test, an amendment-effect assertion, an IR change, or an inactive-target batch result.

## Inputs

- Official AGC English online updated-text reprint, Act 283, as at 1 September 2012: [pinned publisher locator](https://lom.agc.gov.my/ilims/upload/portal/akta/LOM/EN/Act%20283%20-%20Drug%20Dependants%20(Treatment%20and%20Rehabilitation)%20Act%201983.pdf). Exact retained file: 294,658 bytes, 24 physical pages, SHA-256 `efe4c44be1cd7f974ea6f9b5d5d9b880cc8bda5ce06cf5cbd6e625fffa1b5b70`. This locator does not establish the identity of any later download; byte equality is required.
- Corpus revision `e2e0370cae38ddf8a944581bbabdbce4c56377a6`, `acts/1983/283-drug-dependants-treatment-and-rehabilitation/s-031.md`, blob `080a77f23bbcffc1c9680fdc88e706ac61fa85ea`, SHA-256 `98d740c80bb9e90e1010f1c4b323adf2e141086a7574ed3bed1d558a9b5f3d5c`.
- Frozen v0.29 spans SHA-256 `1af83981c5168687cb9db14dc2d37109cdc800cdc7e783adc51f7ae5bea435fd`; frozen v0.30 context SHA-256 `ae22b9c89ff9023ed9d16cb5566738b1e5641ea39083cb27c60954a13c4d6a6a`; research revision `bf10017a6b98b84c2708bbd3215545d15e75d59b`. Use locally retained or exactly regenerated files.

## What this replay distinguishes

The complete printed s31 body crosses physical pages 20–22. Ten logical blocks match the pinned corpus after PDF whitespace normalization and explicit separation of the final corpus page numeral 23. The following printed page 23 begins the list of amendments and is not part of the quoted body. The running header of p21 differs from p20/22 and is checked separately. The opening and closing quotation delimiters and section/subsection boundaries are checked, including the last cross-page continuation.

| Frozen line | Token | Printed role | Quote depth |
|---:|---|---|---:|
| 3 | 38 | insertion predecessor | 0 |
| 3 | 38A | inserted-label roster | 0 |
| 3 | 38B | inserted-label roster | 0 |
| 7 | 6B | inner 38A reference | 1 |
| 7 | 39B | inner 38A reference | 1 |
| 7 | 39A | inner 38A reference | 1 |

The 38A and 38B quoted body headings, section 15 heading and inner reference, and three paragraph 6(1) references are checked as neighbouring controls, not six-ID inventory extensions. All six IDs retain their exact frozen membership, distinct byte/codepoint positions, deferred queue, independent-review-pending status, and IR ineligibility. No target instrument was loaded. No source text or corpus bytes are distributed by this receipt.

## Reproduce offline

Requires Python 3 and Poppler `pdftotext`. Supply existing regular files; the script neither downloads nor modifies inputs.

```sh
python3 scripts/replay_act283_insertion_quote_roles.py \
  --agc-pdf /path/to/act283-agc.pdf \
  --corpus-s31 /path/to/corpus/acts/1983/283-drug-dependants-treatment-and-rehabilitation/s-031.md \
  --spans /path/to/reference-spans.json \
  --context /path/to/reference-context-v30.json
```

Expected stdout SHA-256 `c254919f811454483727ece0abeb62bfb7cf33b0809138ee5e0543b919b02b58`, with identical output under `python3 -OO`. Wrong bytes, changed role/boundary evidence, or frozen membership/hold drift must fail closed. The 75/77 inventory paths and historical 14/19 inactive-target batch are unchanged; this is separate reviewer evidence only.
