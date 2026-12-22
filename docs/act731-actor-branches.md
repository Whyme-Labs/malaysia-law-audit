# Act 731: separate actor and branch anchors in sections 47 and 73

The two selected paragraphs (b) have the same wording after layout whitespace
normalization. The surrounding sections do not: both attributes and the
neighboring paragraph (a) are pinned separately in this replay for
[#175](https://github.com/Whyme-Labs/malaysia-law-audit/issues/175).

| Selected text | Physical pages in the [AGC reprint](https://lom.agc.gov.my/ilims/upload/portal/akta/LOM/EN/9.%20Act%20731%20-%2022.10.2015.pdf) | Printed differences |
| --- | --- | --- |
| Section 47(13) | [p48 opens section 47](https://lom.agc.gov.my/ilims/upload/portal/akta/LOM/EN/9.%20Act%20731%20-%2022.10.2015.pdf#page=48); [p50 contains (13), (14), and the next section](https://lom.agc.gov.my/ilims/upload/portal/akta/LOM/EN/9.%20Act%20731%20-%2022.10.2015.pdf#page=50) | The introduction names a licensee; paragraph (a) refers to subsection (7). |
| Section 73(14) | [p71 opens section 73](https://lom.agc.gov.my/ilims/upload/portal/akta/LOM/EN/9.%20Act%20731%20-%2022.10.2015.pdf#page=71); [p75 contains (14) and the next section](https://lom.agc.gov.my/ilims/upload/portal/akta/LOM/EN/9.%20Act%20731%20-%2022.10.2015.pdf#page=75) | The introduction says any person; paragraph (a) refers to subsection (9). |

In each selected subsection, the conviction wording is printed in paragraph
(b), which refers to subsection (10); it is not printed in paragraph (a).
Do not attach the shared paragraph (b) to paragraph (a), merge their
actor scopes, or infer an outcome from the textual comparison. This
provenance check is not an amendment, classification, or current-law
determination.

Use the 97-page AGC reprint dated 1 October 2015 (878,923 bytes, SHA-256
`c74520b2971a1ff19d88eda8c260dce32c766fa848d77e8f01faa9d33188943f`)
and these files from [the frozen corpus](https://github.com/lexifina/malaysia-law/tree/e2e0370cae38ddf8a944581bbabdbce4c56377a6/acts/2011/731-money-services-business):

- `s-047.md`, Git blob `b7bb6b140faf87d57a3921ef684fff88bef552e9`
- `s-073.md`, Git blob `2e0d39cfd535a94259cf0d9207ea732ea626b93a`

With Python 3.10+ and Poppler installed:

```sh
python3 scripts/replay_act731_actor_branches.py \
  --agc agc731.pdf --s47 s-047.md --s73 s-073.md
```

A mismatched source, role, or section boundary exits 2 with no receipt.
Success describes the checked pages and two exact blobs; it does not
check an entire checkout or add any case to the inactive-reference batch.
